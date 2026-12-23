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

from BackEndLocal.ConectorBanco import ConectorBanco
from BackEndLocal.Dao import LeadDAO
from Exportador import Exportador
from ExpansorLocalizador import ExpansorLocalizador
from GeradorContratos import GeradorContratos
from GeradorMensagens import GeradorMensagens


class FakePlaces:
    def __init__(self):
        self.calls = []

    def buscar_pagina(self, consulta, limite=20, page_token=None):
        self.calls.append((consulta, page_token))
        if page_token is None:
            return {
                "resultados": [
                    {"place_id": "place-1", "nome": "Dado transitório A", "site": None, "telefone": "111"},
                    {"place_id": "place-2", "nome": "Dado transitório B", "site": "https://instagram.com/loja", "telefone": None},
                ],
                "next_page_token": "next-token",
            }
        return {
            "resultados": [
                {"place_id": "place-2", "nome": "Duplicado transitório", "site": None},
                {"place_id": "place-3", "nome": "Dado transitório C", "site": "https://site.example"},
            ],
            "next_page_token": None,
        }


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db_path = Path(self.tmp.name) / "test.db"
        self.dao = LeadDAO(ConectorBanco(db_path))

    def tearDown(self):
        self.tmp.cleanup()

    def test_dao_crud_and_profile(self):
        self.assertTrue(self.dao.salvar_place_id("place-abc"))
        self.assertFalse(self.dao.salvar_place_id("place-abc"))
        self.assertEqual(self.dao.contar_leads(), 1)
        self.dao.atualizar_lead("place-abc", status="CONTATADO", anotacoes="Nota própria")
        lead = self.dao.buscar_por_place_id("place-abc")
        self.assertEqual(lead["status_prospeccao"], "CONTATADO")
        self.assertEqual(lead["anotacoes"], "Nota própria")
        profile = self.dao.salvar_perfil("place-abc", {
            "empresa": "Empresa cadastrada pelo usuário",
            "contato": "Contato de exemplo",
            "telefone": "0000",
            "whatsapp": "0000",
            "email": "contato@example.test",
            "website": "https://example.test",
            "cidade": "Ponta Porã",
            "estado": "MS",
            "servico": "Criação de sites",
            "presenca_digital": "SEM_SITE_PROPRIO",
            "remetente": "Equipe Empress",
            "fonte_informacao": "Dados fornecidos diretamente pela empresa",
            "confirmado_independentemente": True,
            "autorizado_para_contato": True,
        })
        self.assertEqual(profile["empresa"], "Empresa cadastrada pelo usuário")
        self.assertEqual(profile["presenca_digital"], "SEM_SITE_PROPRIO")
        self.assertEqual(self.dao.buscar_perfil_por_lead(lead["id"])["cidade"], "Ponta Porã")
        self.assertGreaterEqual(len(self.dao.listar_atividades("place-abc")), 3)

    def test_dao_can_find_lead_by_internal_id(self):
        self.dao.salvar_place_id("place-by-id")
        saved = self.dao.buscar_por_place_id("place-by-id")

        found = self.dao.buscar_por_id(saved["id"])
        self.assertIsNotNone(found)
        self.assertEqual(found["place_id"], "place-by-id")

        self.assertIsNone(self.dao.buscar_por_id(999999))
        with self.assertRaises(ValueError):
            self.dao.buscar_por_id("id-invalido")

    def test_profile_requires_independent_confirmation(self):
        self.dao.salvar_place_id("place-x")
        with self.assertRaises(ValueError):
            self.dao.salvar_perfil("place-x", {
                "empresa": "Teste", "fonte_informacao": "Google Places",
                "confirmado_independentemente": False,
            })

    def test_expanded_search_deduplicates_without_filtering_google_content(self):
        fake = FakePlaces()
        search = ExpansorLocalizador(conector=fake)
        result = search.pesquisar("Ponta Porã", "MS", ["Pet shops"], paginas_por_termo=2)
        self.assertEqual(result["requisicoes"], 2)
        self.assertEqual(result["total_bruto"], 4)
        self.assertEqual(result["total_resultados_unicos"], 3)
        # A V2 apenas deduplica por Place ID; não classifica nem filtra conteúdo do Google.
        self.assertEqual([x["place_id"] for x in result["resultados"]], ["place-1", "place-2", "place-3"])

    def test_message_template(self):
        text = GeradorMensagens.renderizar_texto(
            "Olá {{contato}}, sou {{remetente}} de {{empresa}}.",
            {"contato": "Ana", "remetente": "Equipe", "empresa": "Loja"},
        )
        self.assertEqual(text, "Olá Ana, sou Equipe de Loja.")
        with self.assertRaises(ValueError):
            GeradorMensagens.renderizar_texto("Oi {{nao_permitido}}", {})

    def test_contract_generation(self):
        out = Path(self.tmp.name) / "contracts"
        generator = GeradorContratos(out)
        result = generator.gerar({
            "contratante": "Cliente Teste", "prestador": "Prestador Teste",
            "objeto": "Desenvolvimento de página institucional",
            "entregaveis": "Página inicial e formulário de contato",
            "valor": "R$ 500,00", "forma_pagamento": "Duas parcelas",
            "prazo_entrega": "20 dias",
        })
        self.assertTrue(result["path"].is_file())
        self.assertGreater(result["path"].stat().st_size, 1000)

    def test_v1_database_is_upgraded_without_losing_leads(self):
        old_db = Path(self.tmp.name) / "v1.db"
        import sqlite3
        connection = sqlite3.connect(old_db)
        connection.executescript("""
            CREATE TABLE leads (
                id INTEGER PRIMARY KEY,
                place_id TEXT NOT NULL UNIQUE,
                status_prospeccao TEXT NOT NULL DEFAULT 'NOVO',
                anotacoes TEXT NOT NULL DEFAULT '',
                criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO leads (place_id, anotacoes) VALUES ('v1-place', 'registro antigo');
        """)
        connection.commit()
        connection.close()
        dao = LeadDAO(ConectorBanco(old_db))
        lead = dao.buscar_por_place_id("v1-place")
        self.assertIsNotNone(lead)
        self.assertEqual(lead["anotacoes"], "registro antigo")
        self.assertEqual(dao.contar_leads(), 1)

    def test_default_message_templates_have_real_line_breaks(self):
        templates = self.dao.listar_templates()
        self.assertGreaterEqual(len(templates), 2)
        first = next(item for item in templates if item["nome"] == "Apresentação inicial")
        self.assertIn("\n", first["corpo"])
        self.assertNotIn("\\n", first["corpo"])

    def test_exporters(self):
        self.dao.salvar_place_id("place-export")
        records = self.dao.listar_registros_exportacao()
        csv_data = Exportador.gerar_csv(records).getvalue()
        xlsx_data = Exportador.gerar_xlsx(records).getvalue()
        self.assertIn(b"place_id", csv_data)
        self.assertTrue(xlsx_data.startswith(b"PK"))


if __name__ == "__main__":
    unittest.main()
