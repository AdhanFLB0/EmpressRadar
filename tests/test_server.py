import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY_DIR = ROOT / "py"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(PY_DIR) not in sys.path:
    sys.path.insert(0, str(PY_DIR))

HAS_FLASK = importlib.util.find_spec("flask") is not None


@unittest.skipUnless(HAS_FLASK, "Instale requirements.txt para testar as rotas Flask.")
class ServerTests(unittest.TestCase):
    def setUp(self):
        from BackEndLocal.ConectorBanco import ConectorBanco
        from BackEndLocal.Dao import LeadDAO
        from BackEndLocal.Servidor import criar_app

        self.temp = tempfile.TemporaryDirectory()
        dao = LeadDAO(ConectorBanco(Path(self.temp.name) / "server-test.db"))
        self.app = criar_app(dao=dao, expansor=object()).test_client()
        self.dao = dao

    def tearDown(self):
        self.temp.cleanup()

    def test_health_and_lead_crud(self):
        response = self.app.get("/api/health")
        self.assertEqual(response.status_code, 200)
        response = self.app.post("/api/leads", json={"place_id": "test-place"})
        self.assertEqual(response.status_code, 201)
        response = self.app.get("/api/leads")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total"], 1)
        response = self.app.patch("/api/leads/test-place", json={"status_prospeccao": "CONTATADO"})
        self.assertEqual(response.status_code, 200)
        response = self.app.delete("/api/leads/test-place")
        self.assertEqual(response.status_code, 200)

    def test_templates_endpoint(self):
        response = self.app.get("/api/message-templates")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.json["templates"]), 2)

    def test_profile_message_generation_and_exports(self):
        created = self.app.post("/api/leads", json={"place_id": "profile-place"})
        self.assertEqual(created.status_code, 201)
        profile = {
            "empresa": "Empresa de teste", "contato": "Pessoa de teste",
            "telefone": "", "whatsapp": "", "email": "", "website": "",
            "endereco": "", "cidade": "Ponta Porã", "estado": "MS",
            "servico": "Desenvolvimento web", "presenca_digital": "NAO_VERIFICADO",
            "remetente": "Equipe", "fonte_informacao": "Informado pela empresa",
            "confirmado_independentemente": True, "autorizado_para_contato": True,
        }
        response = self.app.put("/api/leads/profile-place/profile", json=profile)
        self.assertEqual(response.status_code, 200)
        templates = self.app.get("/api/message-templates").json["templates"]
        template = next(item for item in templates if item["nome"] == "Apresentação inicial")
        response = self.app.post("/api/messages/render", json={
            "lead_id": created.json["lead"]["id"], "template_id": template["id"]
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("Empresa de teste", response.json["mensagem"])
        self.assertEqual(self.app.get("/api/export/leads.csv").status_code, 200)
        self.assertEqual(self.app.get("/api/export/leads.xlsx").status_code, 200)


if __name__ == "__main__":
    unittest.main()
