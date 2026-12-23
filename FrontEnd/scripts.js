const API = "";
const STATUS_OPTIONS = [
  ["NOVO", "Novo"],
  ["CONTATO_PENDENTE", "Contato pendente"],
  ["CONTATADO", "Contatado"],
  ["RESPONDEU", "Respondeu"],
  ["INTERESSADO", "Interessado"],
  ["DESCARTADO", "Descartado"],
];

const state = {
  liveResults: [],
  savedLeads: [],
  details: new Map(),
};

const $ = (selector) => document.querySelector(selector);

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
    cache: "no-store",
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Erro HTTP ${response.status}`);
  return data;
}

function setMessage(selector, message, type = "") {
  const node = $(selector);
  node.textContent = message || "";
  node.className = `message ${type}`.trim();
}

function make(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function safeLink(url, label, className = "link") {
  if (!url) return make("span", "subtext", "Não informado");
  try {
    const parsed = new URL(url);
    if (!["https:", "http:"].includes(parsed.protocol)) throw new Error("URL inválida");
    const link = make("a", className, label);
    link.href = parsed.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    return link;
  } catch {
    return make("span", "subtext", "Link indisponível");
  }
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString("pt-BR");
}

async function checkServer() {
  try {
    const result = await apiRequest("/api/health");
    $("#serverDot").className = `status-dot ${result.database ? "online" : "offline"}`;
    $("#serverStatus").textContent = result.database ? "Servidor e banco conectados" : "Servidor ativo · banco indisponível";
  } catch {
    $("#serverDot").className = "status-dot offline";
    $("#serverStatus").textContent = "Servidor indisponível";
  }
}

function renderStats() {
  const leads = state.savedLeads;
  $("#statTotal").textContent = formatNumber(leads.length);
  $("#statNew").textContent = formatNumber(leads.filter(x => x.status_prospeccao === "NOVO").length);
  $("#statContact").textContent = formatNumber(leads.filter(x => ["CONTATO_PENDENTE", "CONTATADO", "RESPONDEU"].includes(x.status_prospeccao)).length);
  $("#statInterested").textContent = formatNumber(leads.filter(x => x.status_prospeccao === "INTERESSADO").length);
}

function renderResults() {
  const body = $("#resultsBody");
  body.replaceChildren();
  $("#resultCount").textContent = String(state.liveResults.length);
  if (!state.liveResults.length) {
    const row = make("tr");
    const cell = make("td", "empty-cell", "Nenhum resultado para exibir. Faça uma pesquisa acima.");
    cell.colSpan = 6;
    row.append(cell);
    body.append(row);
    return;
  }

  const savedIds = new Set(state.savedLeads.map(lead => lead.place_id));
  for (const business of state.liveResults) {
    const row = make("tr");

    const nameCell = make("td");
    nameCell.append(make("div", "business-name", business.nome || "Sem nome"));
    if (business.endereco) nameCell.append(make("span", "business-address", business.endereco));

    const ratingCell = make("td");
    ratingCell.append(make("span", "rating", business.estrelas ? `★ ${business.estrelas}` : "Sem nota"));
    ratingCell.append(make("span", "subtext", `${formatNumber(business.num_avaliacoes)} avaliações`));

    const contactCell = make("td");
    if (business.telefone) {
      const phone = make("a", "link", business.telefone);
      phone.href = `tel:${business.telefone.replace(/[^+\d]/g, "")}`;
      contactCell.append(phone);
    } else contactCell.append(make("span", "subtext", "Sem telefone público"));
    contactCell.append(make("span", "subtext", "WhatsApp não verificado"));

    const webCell = make("td");
    const tagClass = business.status_site === "REDE_SOCIAL_INFORMADA" ? "tag social" : "tag no-site";
    const tagText = business.status_site === "REDE_SOCIAL_INFORMADA" ? "Rede social" : "Sem site informado";
    webCell.append(make("span", tagClass, tagText));
    if (business.site) webCell.append(safeLink(business.site, "Abrir endereço", "link subtext"));

    const mapsCell = make("td");
    mapsCell.append(safeLink(business.link_maps, "Abrir no Maps"));

    const actionCell = make("td");
    const saveButton = make("button", "save-button", savedIds.has(business.place_id) ? "Salvo" : "＋ Salvar");
    saveButton.type = "button";
    saveButton.disabled = savedIds.has(business.place_id);
    if (saveButton.disabled) saveButton.classList.add("saved");
    saveButton.addEventListener("click", () => saveLead(business.place_id, saveButton));
    actionCell.append(saveButton);

    row.append(nameCell, ratingCell, contactCell, webCell, mapsCell, actionCell);
    body.append(row);
  }
}

async function searchBusinesses(event) {
  event.preventDefault();
  const button = $("#searchButton");
  const payload = {
    nicho: $("#nicho").value.trim(),
    cidade: $("#cidade").value.trim(),
    estado: $("#estado").value.trim().toUpperCase(),
    limite: Number($("#limite").value),
    exigir_telefone: $("#exigirTelefone").checked,
  };
  if (!payload.nicho || !payload.cidade || !payload.estado) {
    setMessage("#searchMessage", "Preencha nicho, cidade e estado.", "error");
    return;
  }
  button.disabled = true;
  button.textContent = "Pesquisando...";
  setMessage("#searchMessage", "Consultando Google Places. Os dados serão exibidos apenas nesta sessão.");
  try {
    const result = await apiRequest("/api/search", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    state.liveResults = result.results || [];
    renderResults();
    setMessage("#searchMessage", `${result.count} possíveis oportunidades retornadas. Revise os dados antes de salvar o Place ID.`, "success");
  } catch (error) {
    state.liveResults = [];
    renderResults();
    setMessage("#searchMessage", error.message, "error");
  } finally {
    button.disabled = false;
    button.innerHTML = "<span>⌕</span> Pesquisar agora";
  }
}

async function saveLead(placeId, button) {
  button.disabled = true;
  try {
    const result = await apiRequest("/api/leads", {
      method: "POST",
      body: JSON.stringify({ place_id: placeId }),
    });
    setMessage("#leadsMessage", result.message, "success");
    await loadLeads();
    renderResults();
  } catch (error) {
    button.disabled = false;
    setMessage("#leadsMessage", error.message, "error");
  }
}

function renderLeadCard(lead) {
  const card = make("article", "lead-card");
  const top = make("div", "lead-top");
  const identity = make("div");
  identity.append(make("div", "lead-id", `Place ID: ${lead.place_id}`));
  identity.append(make("div", "lead-meta", `Adicionado: ${lead.criado_em} · Atualizado: ${lead.atualizado_em}`));
  const statusTag = make("span", "tag", lead.status_prospeccao.replaceAll("_", " "));
  top.append(identity, statusTag);

  const fields = make("div", "lead-fields");
  const statusLabel = make("label", "", "Status da prospecção");
  const statusSelect = make("select");
  for (const [value, label] of STATUS_OPTIONS) {
    const option = make("option", "", label);
    option.value = value;
    option.selected = value === lead.status_prospeccao;
    statusSelect.append(option);
  }
  statusLabel.append(statusSelect);

  const notesLabel = make("label", "", "Anotações próprias");
  const notes = make("textarea");
  notes.maxLength = 5000;
  notes.placeholder = "Registre informações obtidas por você, próximos passos ou histórico de contato...";
  notes.value = lead.anotacoes || "";
  notesLabel.append(notes);
  fields.append(statusLabel, notesLabel);

  const actions = make("div", "lead-actions");
  const updateButton = make("button", "save-button", "Salvar alterações");
  updateButton.type = "button";
  updateButton.addEventListener("click", () => updateLead(lead.place_id, statusSelect.value, notes.value, updateButton));
  const detailsButton = make("button", "subtle-button", "Consultar dados atuais no Google");
  detailsButton.type = "button";
  const deleteButton = make("button", "danger-button", "Remover lead");
  deleteButton.type = "button";
  deleteButton.addEventListener("click", () => deleteLead(lead.place_id));
  const detailsBox = make("div", "live-details");
  detailsBox.hidden = true;
  detailsButton.addEventListener("click", () => loadPlaceDetails(lead.place_id, detailsBox, detailsButton));
  actions.append(updateButton, detailsButton, deleteButton);
  card.append(top, fields, actions, detailsBox);
  return card;
}

function renderSavedLeads() {
  const container = $("#savedLeads");
  container.replaceChildren();
  if (!state.savedLeads.length) {
    container.append(make("div", "empty-state", "Nenhum lead salvo ainda. Pesquise empresas e clique em “Salvar”."));
    return;
  }
  for (const lead of state.savedLeads) container.append(renderLeadCard(lead));
}

async function loadLeads() {
  const data = await apiRequest("/api/leads?limite=200");
  state.savedLeads = data.leads || [];
  renderSavedLeads();
  renderStats();
}

async function updateLead(placeId, status, anotacoes, button) {
  button.disabled = true;
  try {
    await apiRequest(`/api/leads/${encodeURIComponent(placeId)}`, {
      method: "PATCH",
      body: JSON.stringify({ status_prospeccao: status, anotacoes }),
    });
    setMessage("#leadsMessage", "Lead atualizado com sucesso.", "success");
    await loadLeads();
    renderResults();
  } catch (error) {
    setMessage("#leadsMessage", error.message, "error");
  } finally {
    button.disabled = false;
  }
}

async function deleteLead(placeId) {
  if (!window.confirm("Remover este registro de acompanhamento do EmpressRadar?")) return;
  try {
    await apiRequest(`/api/leads/${encodeURIComponent(placeId)}`, { method: "DELETE" });
    setMessage("#leadsMessage", "Lead removido.", "success");
    await loadLeads();
    renderResults();
  } catch (error) {
    setMessage("#leadsMessage", error.message, "error");
  }
}

async function loadPlaceDetails(placeId, container, button) {
  button.disabled = true;
  button.textContent = "Consultando...";
  try {
    const data = await apiRequest(`/api/places/${encodeURIComponent(placeId)}`);
    const place = data.place;
    container.replaceChildren();
    const title = make("strong", "", place.nome || "Estabelecimento");
    const address = make("div", "", place.endereco || "Endereço não informado");
    const rating = make("div", "", `Avaliação: ${place.estrelas ?? "Não informada"} · ${formatNumber(place.num_avaliacoes)} avaliações`);
    const phone = make("div", "", `Telefone: ${place.telefone || "Não informado"} · WhatsApp: não verificado`);
    const site = make("div", "");
    site.append(document.createTextNode("Site: "));
    site.append(place.site ? safeLink(place.site, place.site) : document.createTextNode("não informado"));
    const maps = make("div", "");
    maps.append(safeLink(place.link_maps, "Abrir no Google Maps"));
    const attribution = make("div", "attribution");
    attribution.setAttribute("translate", "no");
    attribution.append(make("span", "google-mark", "Google Maps"));
    attribution.append(make("span", "", "Detalhes consultados agora; não armazenados no banco local."));
    container.append(title, address, rating, phone, site, maps, attribution);
    container.hidden = false;
  } catch (error) {
    container.hidden = false;
    container.textContent = `Não foi possível consultar os detalhes: ${error.message}`;
  } finally {
    button.disabled = false;
    button.textContent = "Consultar dados atuais no Google";
  }
}

async function refreshAll() {
  try {
    await checkServer();
    await loadLeads();
  } catch (error) {
    setMessage("#leadsMessage", error.message, "error");
  }
}

$("#searchForm").addEventListener("submit", searchBusinesses);
$("#clearResults").addEventListener("click", () => {
  state.liveResults = [];
  renderResults();
  setMessage("#searchMessage", "Resultados limpos.");
});
$("#refreshLeads").addEventListener("click", refreshAll);

renderResults();
refreshAll();
