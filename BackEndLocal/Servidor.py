"""Servidor Flask local: busca transitória, CRM, mensagens, contratos e exportação."""

import sqlite3
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, abort, jsonify, request, send_file, send_from_directory

from .Dao import LeadDAO
from Exportador import Exportador
from GeradorContratos import GeradorContratos
from GeradorMensagens import GeradorMensagens
from ConectorAPI import PlacesAPIError

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "FrontEnd"


def criar_app(dao=None, expansor=None, contratos=None):
    app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 128 * 1024
    app.config["JSON_SORT_KEYS"] = False

    lead_dao = dao or LeadDAO()
    contract_generator = contratos or GeradorContratos(ROOT_DIR / "generated" / "contracts")
    search_engine = expansor  # Inicialização sob demanda para permitir uso offline do CRM.

    @app.before_request
    def restringir_acesso_local():
        if request.remote_addr not in {"127.0.0.1", "::1", "localhost"}:
            abort(403)
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = request.headers.get("Origin")
            if origin:
                parsed = urlparse(origin)
                allowed = parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"} and parsed.port in {None, 5000}
                if not allowed:
                    abort(403)

    @app.after_request
    def cabecalhos_seguranca(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'"
        )
        return response

    @app.errorhandler(400)
    def erro_400(_erro):
        return jsonify({"error": "Requisição inválida."}), 400

    @app.errorhandler(403)
    def erro_403(_erro):
        return jsonify({"error": "Acesso permitido somente localmente."}), 403

    @app.errorhandler(404)
    def erro_404(_erro):
        return jsonify({"error": "Recurso não encontrado."}), 404

    @app.errorhandler(413)
    def erro_413(_erro):
        return jsonify({"error": "Requisição muito grande."}), 413

    @app.errorhandler(ValueError)
    def erro_valor(erro):
        return jsonify({"error": str(erro)}), 400

    @app.errorhandler(PlacesAPIError)
    def erro_places(erro):
        return jsonify({"error": str(erro)}), 502

    @app.errorhandler(sqlite3.IntegrityError)
    def erro_integridade(erro):
        return jsonify({"error": f"Conflito de dados: {erro}"}), 409

    @app.errorhandler(sqlite3.Error)
    def erro_sql(erro):
        app.logger.exception("Erro SQLite")
        return jsonify({"error": "Erro ao acessar o banco de dados."}), 500

    def json_body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Envie um objeto JSON válido.")
        return data

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "database": lead_dao.banco.testar_conexao(),
            "version": "2.0",
        })

    # ------------------------------ Busca ------------------------------
    @app.post("/api/search")
    def pesquisar():
        nonlocal search_engine
        data = json_body()
        cidade = data.get("cidade", "")
        estado = data.get("estado", "")
        termos = data.get("nichos", data.get("nicho", ""))
        limite = data.get("limite_por_pagina", 20)
        paginas = data.get("paginas_por_termo", 1)
        if search_engine is None:
            from ExpansorLocalizador import ExpansorLocalizador
            search_engine = ExpansorLocalizador()
        resultado = search_engine.pesquisar(
            cidade=cidade,
            estado=estado,
            termos=termos,
            limite_por_pagina=limite,
            paginas_por_termo=paginas,
        )
        # Nenhum campo retornado pelo Google é entregue ao DAO.
        return jsonify(resultado)

    # ------------------------------- Leads ------------------------------
    @app.get("/api/leads")
    def listar_leads():
        status = request.args.get("status") or None
        limite = request.args.get("limite", default=200, type=int)
        deslocamento = request.args.get("deslocamento", default=0, type=int)
        leads = lead_dao.listar_leads(status=status, limite=limite, deslocamento=deslocamento)
        return jsonify({"count": len(leads), "total": lead_dao.contar_leads(), "leads": leads})

    @app.post("/api/leads")
    def salvar_lead():
        data = json_body()
        place_id = data.get("place_id")
        created = lead_dao.salvar_place_id(place_id)
        lead = lead_dao.buscar_por_place_id(place_id)
        return jsonify({
            "created": created,
            "message": "Lead salvo." if created else "Este Place ID já está salvo.",
            "lead": lead,
        }), 201 if created else 200

    @app.patch("/api/leads/<path:place_id>")
    def editar_lead(place_id):
        data = json_body()
        updated = lead_dao.atualizar_lead(
            place_id,
            status=data.get("status_prospeccao"),
            anotacoes=data.get("anotacoes"),
        )
        if not updated:
            return jsonify({"error": "Lead não encontrado."}), 404
        return jsonify({"message": "Lead atualizado.", "lead": lead_dao.buscar_por_place_id(place_id)})

    @app.delete("/api/leads/<path:place_id>")
    def excluir_lead(place_id):
        if not lead_dao.remover_lead(place_id):
            return jsonify({"error": "Lead não encontrado."}), 404
        return jsonify({"message": "Lead removido."})

    @app.get("/api/places/<path:place_id>")
    def detalhes_google(place_id):
        # Consulta atual sob demanda; não persiste os detalhes retornados.
        nonlocal search_engine
        if search_engine is None:
            from ExpansorLocalizador import ExpansorLocalizador
            search_engine = ExpansorLocalizador()
        detalhe = search_engine.api.buscar_por_id(place_id)
        return jsonify({"place": detalhe, "attribution": "Google Maps"})

    # -------------------------- Perfil comercial ------------------------
    @app.put("/api/leads/<path:place_id>/profile")
    def salvar_perfil(place_id):
        perfil = lead_dao.salvar_perfil(place_id, json_body())
        return jsonify({"message": "Perfil próprio salvo.", "profile": perfil})

    @app.get("/api/leads/<path:place_id>/activities")
    def listar_atividades(place_id):
        return jsonify({"activities": lead_dao.listar_atividades(place_id)})

    @app.post("/api/leads/<path:place_id>/activities")
    def adicionar_atividade(place_id):
        data = json_body()
        lead_dao.adicionar_atividade(place_id, data.get("tipo", "NOTA"), data.get("descricao", ""))
        return jsonify({"message": "Atividade registrada."}), 201

    # ------------------------- Modelos de mensagem ----------------------
    @app.get("/api/message-templates")
    def listar_templates():
        return jsonify({"templates": lead_dao.listar_templates()})

    @app.post("/api/message-templates")
    def criar_template():
        template_id = lead_dao.salvar_template(json_body())
        return jsonify({"id": template_id, "message": "Modelo criado."}), 201

    @app.patch("/api/message-templates/<int:template_id>")
    def editar_template(template_id):
        if not lead_dao.buscar_template(template_id):
            return jsonify({"error": "Modelo não encontrado."}), 404
        lead_dao.salvar_template(json_body(), template_id=template_id)
        return jsonify({"message": "Modelo atualizado."})

    @app.delete("/api/message-templates/<int:template_id>")
    def excluir_template(template_id):
        if not lead_dao.remover_template(template_id):
            return jsonify({"error": "Modelo não encontrado."}), 404
        return jsonify({"message": "Modelo removido."})

    @app.post("/api/messages/render")
    def gerar_mensagem():
        data = json_body()
        template = lead_dao.buscar_template(data.get("template_id"))
        if not template:
            return jsonify({"error": "Modelo não encontrado."}), 404
        lead = lead_dao.buscar_por_id(data.get("lead_id"))
        if not lead:
            return jsonify({"error": "Lead não encontrado."}), 404
        profile = lead_dao.buscar_perfil_por_lead(lead["id"])
        if not profile:
            return jsonify({"error": "Cadastre primeiro o perfil comercial próprio do lead."}), 400
        perfil_mensagem = {
            "empresa": profile["empresa"], "contato": profile["contato"],
            "telefone": profile["telefone"], "email": profile["email"],
            "cidade": profile["cidade"], "estado": profile["estado"],
            "servico": profile["servico"], "remetente": profile["remetente"],
            "confirmado_independentemente": bool(profile["confirmado_independentemente"]),
            "autorizado_para_contato": bool(profile["autorizado_para_contato"]),
        }
        return jsonify(GeradorMensagens.gerar(template, perfil_mensagem))

    # ---------------------------- Contratos -----------------------------
    @app.get("/api/contracts")
    def listar_contratos():
        return jsonify({"contracts": lead_dao.listar_contratos()})

    @app.post("/api/contracts/generate")
    def criar_contrato():
        data = json_body()
        if data.get("confirmado_independentemente") is not True:
            raise ValueError("Confirme que os dados da minuta foram fornecidos por você ou pelas partes, não copiados do Google Places.")
        lead_id = data.get("lead_id")
        if lead_id not in (None, ""):
            lead = lead_dao.buscar_por_id(lead_id)
            profile = lead_dao.buscar_perfil_por_lead(lead_id)
            if not lead or not profile or not profile["confirmado_independentemente"]:
                raise ValueError("O lead vinculado precisa ter perfil próprio confirmado.")
        resultado = contract_generator.gerar(data)
        try:
            contract_id = lead_dao.registrar_contrato(
                lead_id=int(lead_id) if lead_id not in (None, "") else None,
                file_name=resultado["filename"],
                contratante=resultado["contratante"],
                objeto=resultado["servico"],
            )
        except Exception:
            resultado["path"].unlink(missing_ok=True)
            raise
        return jsonify({
            "id": contract_id,
            "filename": resultado["filename"],
            "download_url": f"/api/contracts/{contract_id}/download",
            "message": "Minuta gerada. Revise com um profissional qualificado antes de usar ou assinar.",
        }), 201

    @app.get("/api/contracts/<int:contract_id>/download")
    def baixar_contrato(contract_id):
        contract = lead_dao.buscar_contrato(contract_id)
        if not contract:
            return jsonify({"error": "Documento não encontrado."}), 404
        file_path = (ROOT_DIR / "generated" / "contracts" / contract["file_name"]).resolve()
        base = (ROOT_DIR / "generated" / "contracts").resolve()
        if file_path.parent != base or not file_path.is_file():
            return jsonify({"error": "Arquivo não disponível."}), 404
        return send_file(file_path, as_attachment=True, download_name=file_path.name)

    # ------------------------------ Exportar ----------------------------
    @app.get("/api/export/leads.csv")
    def exportar_csv():
        arquivo = Exportador.gerar_csv(lead_dao.listar_registros_exportacao())
        return send_file(arquivo, mimetype="text/csv; charset=utf-8", as_attachment=True, download_name="empressradar_crm.csv")

    @app.get("/api/export/leads.xlsx")
    def exportar_xlsx():
        arquivo = Exportador.gerar_xlsx(lead_dao.listar_registros_exportacao())
        return send_file(arquivo, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", as_attachment=True, download_name="empressradar_crm.xlsx")

    app.extensions["empressradar_dao"] = lead_dao
    return app
