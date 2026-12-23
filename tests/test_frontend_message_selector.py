import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "FrontEnd" / "scripts.js").read_text(encoding="utf-8")
HTML = (ROOT / "FrontEnd" / "index.html").read_text(encoding="utf-8")


class MessageLeadSelectorTests(unittest.TestCase):
    def test_all_saved_leads_are_added_to_message_selector(self):
        self.assertIn("cachedLeads.forEach(lead => {", JS)
        self.assertNotIn(
            "cachedLeads.filter(lead => lead.profile_id && lead.confirmado_independentemente && lead.autorizado_para_contato)",
            JS,
        )

    def test_incomplete_profile_has_a_path_to_crm_profile_editor(self):
        self.assertIn('id="messageLeadInfo"', HTML)
        self.assertIn('id="openMessageLeadProfile"', HTML)
        self.assertIn('openProfile(lead);', JS)

    def test_messages_refreshes_leads_from_server(self):
        self.assertIn('api("/api/leads?limite=500")', JS)
        self.assertIn("cachedLeads = leadResult.leads || [];", JS)

    def test_generation_still_requires_verified_and_authorized_profile(self):
        self.assertIn("lead.confirmado_independentemente", JS)
        self.assertIn("lead.autorizado_para_contato", JS)
        self.assertIn("if (!leadCanGenerateMessage(selectedLead))", JS)


if __name__ == "__main__":
    unittest.main()
