import base64

from odoo.tests import TransactionCase


class TestEwsImportWizard(TransactionCase):
    def test_import_banks_without_indicator_data(self):
        csv_content = "ticker,covar_distress,covar_normal,name\nTEST,-0.02,-0.01,Test Bank\n"
        wizard = self.env["cours.ews.import.wizard"].create(
            {
                "fichier_banques": base64.b64encode(csv_content.encode("utf-8")),
                "nom_banques": "banks.csv",
            }
        )

        action = wizard.action_importer()

        self.assertEqual(action["res_model"], "cours.ews.banque")
        self.assertTrue(
            self.env["cours.ews.banque"].search([("ticker", "=", "TEST")])
        )
