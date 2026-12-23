/* EmpressRadar V2.0 - FrontEnd sem bibliotecas externas. */

const API = "";
const STATUS_OPTIONS = ["NOVO", "CONTATO_PENDENTE", "CONTATADO", "RESPONDEU", "INTERESSADO", "DESCARTADO"];
let cachedLeads = [];
let cachedTemplates = [];
let currentSearchResults = [];
let editingTemplateId = null;
let toastTimer = null;

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined && text !== null) element.textContent = String(text);
  return element;
}

function toast(message, isError = false) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.toggle("error", isError);
  element.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove("show"), 3400);
}

async function api(path, options = {}) {
  const config = { ...options, headers: { ...(options.headers || {}) } };
  if (config.body && typeof config.body !== "string") {
    config.headers["Content-Type"] = "application/json";
    config.body = JSON.stringify(config.body);
  }
  let response;
  try {
    response = await fetch(`${API}${path}`, config);
  } catch (error) {
    throw new Error("Não foi possível conectar ao servidor local. Verifique se o EmpressRadar está rodando.");
  }
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;
  if (!response.ok) throw new Error(data?.error || `Erro HTTP ${response.status}`);
  return data;
}

function setLoading(button, loading, label = "Processando…") {
  if (!button) return;
  if (loading) {
    button.dataset.originalText = button.textContent;
    button.textContent = label;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
    button.disabled = false;
  }
}

function navigate(viewName) {
  $$(".view").forEach(view => view.classList.toggle("active", view.id === `view-${viewName}`));
  $$(".nav-item").forEach(button => button.classList.toggle("active", button.dataset.view === viewName));
  const titles = { dashboard: "Visão geral", search: "Localizador expandido", leads: "CRM / Leads", messages: "Mensagens personalizadas", contracts: "Gerador de contratos", exports: "Exportação" };
  $("#pageTitle").textContent = titles[viewName] || "EmpressRadar";
  if (viewName === "leads") refreshLeads();
  if (viewName === "messages") refreshMessages();
  if (viewName === "contracts") refreshContracts();
  if (viewName === "dashboard") refreshDashboard();
}

function safeHttpsUrl(value) {
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" ? parsed.href : null;
  } catch (_error) { return null; }
}

function addField(parent, label, value) {
  const wrapper = node("div", "detail-row");
  wrapper.append(node("small", "", label), node("b", "", value || "Não informado"));
  parent.append(wrapper);
}

async function checkHealth() {
  try {
    const result = await api("/api/health");
    $("#connectionDot").classList.toggle("online", result.status === "ok" && result.database);
    $("#connectionText").textContent = result.database ? "Servidor e banco conectados" : "Banco indisponível";
  } catch (_error) {
    $("#connectionDot").classList.remove("online");
    $("#connectionText").textContent = "Servidor desconectado";
  }
}

async function refreshDashboard() {
  try {
    const [leads, templates] = await Promise.all([api("/api/leads?limite=500"), api("/api/message-templates")]);
    const registros = leads.leads || [];
    $("#statTotal").textContent = leads.total ?? registros.length;
    $("#statNew").textContent = registros.filter(item => item.status_prospeccao === "NOVO").length;
    $("#statInterested").textContent = registros.filter(item => item.status_prospeccao === "INTERESSADO").length;
    $("#statTemplates").textContent = templates.templates?.length ?? 0;
  } catch (error) {
    toast(error.message, true);
  }
}

function renderSearchResults(results) {
  const container = $("#searchResults");
  container.replaceChildren();
  if (!results.length) {
    container.className = "empty-state";
    container.textContent = "Nenhum resultado corresponde aos filtros atuais.";
    return;
  }
  container.className = "result-list";
  results.forEach((item, index) => {
    const card = node("article", "result-card");
    const top = node("div", "result-top");
    const text = node("div");
    text.append(node("h4", "", item.nome || `Estabelecimento ${index + 1}`));
    text.append(node("div", "result-meta", item.endereco || "Endereço não informado"));
    top.append(text);
    const meta = node("div", "result-meta");
    meta.append(node("span", "", `Nota: ${item.estrelas ?? "N/A"}`));
    meta.append(node("span", "", `Avaliações: ${item.num_avaliacoes ?? "N/A"}`));
    meta.append(node("span", "", `Telefone: ${item.telefone || "Não informado"}`));
    meta.append(node("span", "", `Site informado na resposta: ${item.site || "campo não retornado"}`));
    const actions = node("div", "result-actions");
    const save = node("button", "btn btn-primary", "＋ Salvar Place ID");
    save.type = "button";
    save.addEventListener("click", async () => {
      setLoading(save, true, "Salvando…");
      try {
        const response = await api("/api/leads", { method: "POST", body: { place_id: item.place_id } });
        toast(response.message || "Lead salvo.");
        save.textContent = "✓ Salvo no CRM";
        save.disabled = true;
        // Atualiza a lista local para que o lead apareça também
        // no seletor de empresas da área de mensagens.
        await refreshLeads();
        await refreshDashboard();
      } catch (error) { toast(error.message, true); setLoading(save, false); }
    });
    actions.append(save);
    const safeMapsUrl = safeHttpsUrl(item.link_maps);
    if (safeMapsUrl) {
      const maps = node("a", "btn btn-secondary", "Abrir no Google Maps ↗");
      maps.href = safeMapsUrl;
      maps.target = "_blank";
      maps.rel = "noopener noreferrer";
      actions.append(maps);
    }
    card.append(top, meta, actions);
    container.append(card);
  });
}

$("#searchForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const formData = new FormData(form);
  const button = $("#searchButton");
  const nichos = String(formData.get("nichos") || "").split(",").map(item => item.trim()).filter(Boolean);
  setLoading(button, true, "Consultando Google Places…");
  $("#searchNotice").classList.add("hidden");
  $("#searchResultsTitle").textContent = "Pesquisa em andamento…";
  try {
    const result = await api("/api/search", { method: "POST", body: {
      cidade: formData.get("cidade"), estado: formData.get("estado"), nichos,
      limite_por_pagina: Number(formData.get("limite_por_pagina")),
      paginas_por_termo: Number(formData.get("paginas_por_termo")),
    } });
    currentSearchResults = result.resultados || [];
    $("#searchResultsTitle").textContent = `${result.total_resultados_unicos} estabelecimentos retornados`;
    $("#searchCount").textContent = `${result.total_bruto} resultados únicos`;
    renderSearchResults(currentSearchResults);
    const notice = $("#searchNotice");
    notice.textContent = `${result.aviso} Requisições usadas nesta execução: ${result.requisicoes}.` + (result.limite_atingido ? " O teto por execução foi atingido." : "");
    notice.className = "notice notice-info";
  } catch (error) {
    $("#searchResultsTitle").textContent = "Falha na pesquisa";
    $("#searchResults").className = "empty-state";
    $("#searchResults").textContent = error.message;
    $("#searchCount").textContent = "Erro";
    toast(error.message, true);
  } finally { setLoading(button, false); }
});

function openProfile(lead) {
  const dialog = $("#profileDialog");
  const form = $("#profileForm");
  form.reset();
  const values = {
    place_id: lead.place_id,
    empresa: lead.empresa || "", contato: lead.contato || "",
    telefone: lead.telefone || "", whatsapp: lead.whatsapp || "",
    email: lead.email || "", website: lead.website || "",
    presenca_digital: lead.presenca_digital || "NAO_VERIFICADO",
    endereco: lead.endereco || "", cidade: lead.cidade || "",
    estado: lead.estado || "", servico: lead.servico || "",
    remetente: lead.remetente || "", fonte_informacao: lead.fonte_informacao || "",
  };
  Object.entries(values).forEach(([key, value]) => { if (form.elements[key]) form.elements[key].value = value; });
  form.elements.confirmado_independentemente.checked = Boolean(lead.confirmado_independentemente);
  form.elements.autorizado_para_contato.checked = Boolean(lead.autorizado_para_contato);
  dialog.showModal();
}

$("#profileForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form).entries());
  data.confirmado_independentemente = form.elements.confirmado_independentemente.checked;
  data.autorizado_para_contato = form.elements.autorizado_para_contato.checked;
  const placeId = data.place_id;
  delete data.place_id;
  try {
    await api(`/api/leads/${encodeURIComponent(placeId)}/profile`, { method: "PUT", body: data });
    $("#profileDialog").close();
    toast("Perfil próprio salvo.");
    await refreshLeads();
    refreshDashboard();
  } catch (error) { toast(error.message, true); }
});

async function showGoogleDetails(placeId) {
  const dialog = $("#detailsDialog");
  const target = $("#placeDetails");
  target.replaceChildren(node("p", "muted", "Consultando detalhes atuais…"));
  dialog.showModal();
  try {
    const response = await api(`/api/places/${encodeURIComponent(placeId)}`);
    const place = response.place || {};
    target.replaceChildren();
    addField(target, "Nome", place.nome);
    addField(target, "Endereço", place.endereco);
    addField(target, "Nota e avaliações", `${place.estrelas ?? "N/A"} · ${place.num_avaliacoes ?? "N/A"}`);
    addField(target, "Telefone público", place.telefone);
    addField(target, "Site informado", place.site);
    const safeMapsUrl = safeHttpsUrl(place.link_maps);
    if (safeMapsUrl) {
      const link = node("a", "btn btn-secondary", "Abrir no Google Maps ↗");
      link.href = safeMapsUrl; link.target = "_blank"; link.rel = "noopener noreferrer"; target.append(link);
    }
    const attribution = node("p", "google-attribution", "Detalhes consultados agora na Google Places API. Não foram salvos no banco.");
    target.append(attribution);
  } catch (error) {
    target.replaceChildren(node("p", "muted", error.message));
  }
}

function renderLeads(leads) {
  const container = $("#leadsList");
  container.replaceChildren();
  if (!leads.length) { container.className = "panel"; container.append(node("div", "empty-state", "Nenhum lead salvo. Faça uma pesquisa no Localizador.")); return; }
  container.className = "lead-list";
  leads.forEach(lead => {
    const card = node("article", "lead-card");
    const top = node("div", "lead-top");
    const heading = node("div");
    heading.append(node("h4", "", lead.empresa || `Lead #${lead.id}`));
    heading.append(node("div", "result-meta", `Place ID: ${lead.place_id}`));
    const status = document.createElement("select");
    status.setAttribute("aria-label", "Status de prospecção");
    STATUS_OPTIONS.forEach(item => { const option = node("option", "", item); option.value = item; status.append(option); });
    status.value = lead.status_prospeccao;
    status.addEventListener("change", async () => {
      try { await api(`/api/leads/${encodeURIComponent(lead.place_id)}`, { method: "PATCH", body: { status_prospeccao: status.value } }); toast("Status atualizado."); refreshDashboard(); }
      catch (error) { toast(error.message, true); status.value = lead.status_prospeccao; }
    });
    top.append(heading, status);
    const meta = node("div", "lead-subgrid");
    const info = [
      ["Contato", lead.contato], ["Telefone próprio", lead.telefone],
      ["E-mail próprio", lead.email], ["Presença digital verificada", lead.presenca_digital], ["Cidade", [lead.cidade, lead.estado].filter(Boolean).join(" / ")],
    ];
    info.forEach(([label, value]) => { const span = node("span"); span.append(node("small", "", label), node("b", "", value || "Não cadastrado")); meta.append(span); });
    const notes = document.createElement("textarea"); notes.rows = 2; notes.maxLength = 5000; notes.placeholder = "Anotações próprias do CRM…"; notes.value = lead.anotacoes || "";
    const actions = node("div", "lead-actions");
    const saveNotes = node("button", "btn btn-secondary", "Salvar anotações");
    saveNotes.addEventListener("click", async () => { try { await api(`/api/leads/${encodeURIComponent(lead.place_id)}`, { method: "PATCH", body: { anotacoes: notes.value } }); toast("Anotações salvas."); } catch (error) { toast(error.message, true); } });
    const edit = node("button", "btn btn-secondary", lead.profile_id ? "Editar perfil próprio" : "Cadastrar perfil próprio");
    edit.addEventListener("click", () => openProfile(lead));
    const details = node("button", "btn btn-secondary", "Consultar Google Maps");
    details.addEventListener("click", () => showGoogleDetails(lead.place_id));
    const remove = node("button", "btn btn-danger", "Remover");
    remove.addEventListener("click", async () => { if (!confirm("Remover este lead e os dados próprios vinculados?")) return; try { await api(`/api/leads/${encodeURIComponent(lead.place_id)}`, { method: "DELETE" }); toast("Lead removido."); refreshLeads(); refreshDashboard(); } catch (error) { toast(error.message, true); } });
    actions.append(saveNotes, edit, details, remove);
    card.append(top, meta, notes, actions);
    container.append(card);
  });
}

async function refreshLeads() {
  try {
    const result = await api("/api/leads?limite=500");
    cachedLeads = result.leads || [];
    renderLeads(cachedLeads);
    refreshMessageLeadOptions();
  } catch (error) { $("#leadsList").textContent = error.message; toast(error.message, true); }
}

$("#refreshLeads").addEventListener("click", refreshLeads);

function leadCanGenerateMessage(lead) {
  return Boolean(
    lead &&
    lead.profile_id &&
    lead.confirmado_independentemente &&
    lead.autorizado_para_contato
  );
}

function updateMessageLeadState() {
  const leadId = $("#messageLead").value;
  const lead = cachedLeads.find(item => String(item.id) === String(leadId));
  const info = $("#messageLeadInfo");
  const editButton = $("#openMessageLeadProfile");
  const renderButton = $("#renderMessage");

  // Trocar a empresa invalida a prévia anterior.
  $("#messagePreview").value = "";
  $("#copyMessage").disabled = true;

  if (!lead) {
    info.textContent = cachedLeads.length
      ? "Selecione uma empresa. Todos os leads salvos aparecem na lista; complete o perfil próprio para gerar uma mensagem."
      : "Nenhum lead salvo encontrado. Salve um Place ID no Localizador e atualize a lista.";
    editButton.classList.add("hidden");
    renderButton.disabled = true;
    return;
  }

  editButton.classList.remove("hidden");
  editButton.textContent = lead.profile_id
    ? "Revisar perfil no CRM"
    : "Cadastrar perfil no CRM";

  if (!lead.profile_id) {
    info.textContent = "Este lead está salvo, mas ainda não possui perfil comercial próprio. Cadastre os dados fornecidos diretamente pela empresa ou confirmados por uma fonte independente. Não copie dados do Google Places para este perfil.";
    renderButton.disabled = true;
    return;
  }

  if (!lead.confirmado_independentemente) {
    info.textContent = "O perfil existe, mas ainda falta confirmar que os dados foram obtidos diretamente ou de fonte independente.";
    renderButton.disabled = true;
    return;
  }

  if (!lead.autorizado_para_contato) {
    info.textContent = "O perfil está cadastrado, mas ainda não foi confirmada autorização ou outra base apropriada para contato. Revise essa condição antes de gerar a mensagem.";
    renderButton.disabled = true;
    return;
  }

  info.textContent = `Perfil próprio de ${lead.empresa || `Lead #${lead.id}`} confirmado e liberado para preparar um rascunho. Revise a mensagem antes de qualquer uso.`;
  editButton.classList.add("hidden");
  renderButton.disabled = false;
}

async function refreshMessageLeadOptions() {
  const select = $("#messageLead");
  const current = select.value;
  select.replaceChildren(node("option", "", "Selecione uma empresa salva"));

  // Mostrar todos os leads. Os que ainda não têm perfil completo
  // continuam selecionáveis para facilitar o cadastro pelo CRM.
  cachedLeads.forEach(lead => {
    let status = "perfil pendente";
    if (lead.profile_id && !lead.confirmado_independentemente) {
      status = "confirmação pendente";
    } else if (lead.profile_id && !lead.autorizado_para_contato) {
      status = "contato não liberado";
    } else if (leadCanGenerateMessage(lead)) {
      status = "pronto para rascunho";
    }

    const nome = lead.profile_id && lead.empresa
      ? lead.empresa
      : `Lead #${lead.id}`;
    const contato = lead.profile_id && lead.contato
      ? ` · ${lead.contato}`
      : "";
    const option = node("option", "", `${nome}${contato} — ${status}`);
    option.value = String(lead.id);
    select.append(option);
  });

  if ([...select.options].some(option => option.value === current)) {
    select.value = current;
  }
  updateMessageLeadState();
}

$("#messageLead").addEventListener("change", updateMessageLeadState);

$("#openMessageLeadProfile").addEventListener("click", () => {
  const lead = cachedLeads.find(
    item => String(item.id) === String($("#messageLead").value)
  );
  if (!lead) {
    toast("Selecione uma empresa salva primeiro.", true);
    return;
  }
  openProfile(lead);
});

async function refreshMessages() {
  try {
    const [templateResult, leadResult] = await Promise.all([
      api("/api/message-templates"),
      // Sempre buscar novamente: leads podem ter sido salvos depois
      // da última abertura da tela de mensagens.
      api("/api/leads?limite=500")
    ]);

    cachedTemplates = templateResult.templates || [];
    cachedLeads = leadResult.leads || [];

    const select = $("#messageTemplate");
    const current = select.value;
    select.replaceChildren(node("option", "", "Selecione um modelo"));
    cachedTemplates.forEach(template => {
      const option = node("option", "", `${template.nome} · ${template.canal}`);
      option.value = template.id;
      select.append(option);
    });
    if ([...select.options].some(option => option.value === current)) {
      select.value = current;
    }

    renderTemplates();
    await refreshMessageLeadOptions();
  } catch (error) {
    toast(error.message, true);
  }
}

function renderTemplates() {
  const container = $("#templatesList"); container.replaceChildren();
  if (!cachedTemplates.length) { container.className = "empty-state"; container.textContent = "Nenhum modelo salvo."; return; }
  container.className = "template-list";
  cachedTemplates.forEach(template => {
    const card = node("article", "template-card");
    const text = node("div"); text.append(node("h4", "", template.nome), node("p", "", `${template.canal} · ${template.assunto || "Sem assunto"}`));
    const actions = node("div", "result-actions");
    const edit = node("button", "btn btn-secondary", "Editar");
    edit.addEventListener("click", () => {
      const form = $("#templateForm"); editingTemplateId = template.id;
      form.elements.nome.value = template.nome; form.elements.canal.value = template.canal;
      form.elements.assunto.value = template.assunto; form.elements.corpo.value = template.corpo;
      $("#templateForm button[type=submit]").textContent = "Atualizar modelo";
      form.scrollIntoView({ behavior: "smooth", block: "center" });
    });
    const remove = node("button", "btn btn-danger", "Excluir");
    remove.addEventListener("click", async () => { if (!confirm(`Excluir o modelo "${template.nome}"?`)) return; try { await api(`/api/message-templates/${template.id}`, { method: "DELETE" }); toast("Modelo removido."); refreshMessages(); refreshDashboard(); } catch (error) { toast(error.message, true); } });
    actions.append(edit, remove); card.append(text, actions); container.append(card);
  });
}

$("#templateForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget; const data = Object.fromEntries(new FormData(form).entries());
  const endpoint = editingTemplateId ? `/api/message-templates/${editingTemplateId}` : "/api/message-templates";
  const method = editingTemplateId ? "PATCH" : "POST";
  try { await api(endpoint, { method, body: data }); toast(editingTemplateId ? "Modelo atualizado." : "Modelo criado."); editingTemplateId = null; form.reset(); $("#templateForm button[type=submit]").textContent = "Salvar modelo"; refreshMessages(); refreshDashboard(); }
  catch (error) { toast(error.message, true); }
});

$("#renderMessage").addEventListener("click", async () => {
  const leadId = $("#messageLead").value; const templateId = $("#messageTemplate").value;
  if (!leadId || !templateId) { toast("Selecione uma empresa e um modelo.", true); return; }
  const selectedLead = cachedLeads.find(item => String(item.id) === String(leadId));
  if (!leadCanGenerateMessage(selectedLead)) {
    toast("Complete e confirme o perfil comercial no CRM antes de gerar a mensagem.", true);
    updateMessageLeadState();
    return;
  }
  try { const result = await api("/api/messages/render", { method: "POST", body: { lead_id: Number(leadId), template_id: Number(templateId) } }); $("#messagePreview").value = `${result.assunto ? `${result.assunto}\n\n` : ""}${result.mensagem}`; $("#copyMessage").disabled = false; toast("Rascunho gerado para revisão."); }
  catch (error) { toast(error.message, true); }
});

$("#copyMessage").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText($("#messagePreview").value); toast("Mensagem copiada."); }
  catch (_error) { toast("Não foi possível acessar a área de transferência. Selecione e copie o texto.", true); }
});

async function refreshContracts() {
  try {
    const result = await api("/api/contracts"); const container = $("#contractsList"); container.replaceChildren();
    if (!result.contracts.length) { container.className = "empty-state"; container.textContent = "Nenhuma minuta gerada."; return; }
    container.className = "contract-list";
    result.contracts.forEach(item => {
      const card = node("article", "contract-card"); const text = node("div");
      text.append(node("h4", "", item.contratante), node("p", "", `${item.objeto} · ${item.criado_em}`));
      const link = node("a", "btn btn-secondary", "Baixar DOCX"); link.href = `/api/contracts/${item.id}/download`;
      card.append(text, link); container.append(card);
    });
  } catch (error) { toast(error.message, true); }
}

$("#contractForm").addEventListener("submit", async event => {
  event.preventDefault(); const form = event.currentTarget; const data = Object.fromEntries(new FormData(form).entries());
  data.confirmado_independentemente = form.elements.confirmado_independentemente.checked;
  const status = $("#contractStatus"); status.textContent = "Gerando documento…";
  try {
    const result = await api("/api/contracts/generate", { method: "POST", body: data });
    status.textContent = result.message; toast("Minuta DOCX criada.");
    window.location.href = result.download_url;
    refreshContracts();
  } catch (error) { status.textContent = error.message; toast(error.message, true); }
});

$$('[data-view]').forEach(button => button.addEventListener("click", () => navigate(button.dataset.view)));
$$('[data-go]').forEach(button => button.addEventListener("click", () => navigate(button.dataset.go)));
$$('[data-close]').forEach(button => button.addEventListener("click", () => document.getElementById(button.dataset.close).close()));

async function initialize() {
  await checkHealth();
  await refreshDashboard();
  await refreshLeads();
  await refreshMessages();
  await refreshContracts();
  setInterval(checkHealth, 30000);
}

document.addEventListener("DOMContentLoaded", initialize);
