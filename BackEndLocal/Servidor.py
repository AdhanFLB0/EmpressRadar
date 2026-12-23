"""Servidor HTTP local e API JSON do EmpressRadar."""

from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

from .Dao import LeadDAO

# O main.py acrescenta a pasta py/ ao sys.path antes de importar este módulo.
from buscador import BuscadorEmpresas
from ConectorAPI import PlacesAPIError

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "FrontEnd"


def criar_app(dao=None, buscador=None):
    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIR),
        static_url_path="/static",
    )
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024

    lead_dao = dao or LeadDAO()
    business_finder = buscador or BuscadorEmpresas()

    @app.before_request
    def limitar_a_acesso_local():
        # O servidor é destinado apenas ao próprio computador.
        if request.path.startswith("/api/") and request.remote_addr not in {
            "127.0.0.1", "::1", "localhost"
        }:
            abort(403)

    @app.after_request
    def impedir_cache_de_respostas(request_response):
        request_response.headers["Cache-Control"] = "no-store"
        request_response.headers["X-Content-Type-Options"] = "nosniff"
        return request_response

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
        return jsonify({"error": "Corpo da requisição muito grande."}), 413

    @app.errorhandler(PlacesAPIError)
    def erro_places(erro):
        return jsonify({"error": str(erro)}), 502

    @app.errorhandler(ValueError)
    def erro_valor(erro):
        return jsonify({"error": str(erro)}), 400

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "database": lead_dao.banco.testar_conexao(),
        })

    @app.post("/api/search")
    def pesquisar():
        data = request.get_json(silent=True) or {}
        cidade = data.get("cidade", "")
        estado = data.get("estado", "")
        nicho = data.get("nicho", "")
        limite = data.get("limite", 20)
        exigir_telefone = data.get("exigir_telefone", False)

        resultados = business_finder.buscar_empresas(
            cidade=cidade,
            estado=estado,
            nicho=nicho,
            limite=limite,
            exigir_telefone=exigir_telefone,
        )
        return jsonify({
            "query": f"{nicho} em {cidade}, {estado}, Brasil",
            "count": len(resultados),
            "results": resultados,
            "notice": (
                "Dados do Google são exibidos em tempo real e não são persistidos. "
                "O telefone não confirma disponibilidade de WhatsApp."
            ),
        })

    @app.get("/api/leads")
    def listar_leads():
        status = request.args.get("status") or None
        limite = request.args.get("limite", default=100, type=int)
        deslocamento = request.args.get("deslocamento", default=0, type=int)
        leads = lead_dao.listar_leads(
            status=status,
            limite=limite,
            deslocamento=deslocamento,
        )
        return jsonify({
            "count": len(leads),
            "total": lead_dao.contar_leads(),
            "leads": leads,
        })

    @app.post("/api/leads")
    def salvar_lead():
        data = request.get_json(silent=True) or {}
        place_id = data.get("place_id")
        criado = lead_dao.salvar_place_id(place_id)
        lead = lead_dao.buscar_por_place_id(place_id)
        return jsonify({
            "created": criado,
            "message": "Lead salvo." if criado else "Este Place ID já estava salvo.",
            "lead": lead,
        }), 201 if criado else 200

    @app.patch("/api/leads/<path:place_id>")
    def editar_lead(place_id):
        data = request.get_json(silent=True) or {}
        status = data.get("status_prospeccao")
        anotacoes = data.get("anotacoes")
        if status is None and anotacoes is None:
            raise ValueError("Envie status_prospeccao e/ou anotacoes.")
        atualizado = lead_dao.atualizar_lead(
            place_id=place_id,
            status=status,
            anotacoes=anotacoes,
        )
        if not atualizado:
            return jsonify({"error": "Lead não encontrado."}), 404
        return jsonify({
            "message": "Lead atualizado.",
            "lead": lead_dao.buscar_por_place_id(place_id),
        })

    @app.delete("/api/leads/<path:place_id>")
    def excluir_lead(place_id):
        removido = lead_dao.remover_lead(place_id)
        if not removido:
            return jsonify({"error": "Lead não encontrado."}), 404
        return jsonify({"message": "Lead removido."})

    @app.get("/api/places/<path:place_id>")
    def detalhes_google(place_id):
        # Consulta nova sob demanda. Não grava conteúdo Google no SQLite.
        detalhes = business_finder.api.buscar_por_id(place_id)
        return jsonify({"place": detalhes})

    return app
