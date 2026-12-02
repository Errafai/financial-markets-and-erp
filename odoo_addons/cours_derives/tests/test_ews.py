from datetime import date, timedelta

from odoo.tests.common import TransactionCase


class TestEws(TransactionCase):
    def test_niveaux(self):
        Ind = self.env["cours.ews.indicateur"]
        Ind.search([]).unlink()
        config = self.env["cours.ews.config"].get_config()
        config.write({"date_fin_calibrage": "2024-02-29", "seuil_anomalie": 5.0})
        for i in range(40):  # calibrage : corrélations de 0,30 à 0,69
            Ind.create({"date": date(2024, 1, 1) + timedelta(days=i),
                        "correlation_moyenne": 0.30 + 0.01 * i})
        vert = Ind.create({"date": "2024-03-01", "correlation_moyenne": 0.31})
        orange = Ind.create({"date": "2024-03-04", "correlation_moyenne": 0.60})
        rouge = Ind.create({"date": "2024-03-05", "correlation_moyenne": 0.95})
        ia = Ind.create({"date": "2024-03-06", "correlation_moyenne": 0.31, "score_anomalie": 9.0})
        Ind.recalculer_niveaux()
        self.assertEqual(vert.niveau, "vert")
        self.assertEqual(orange.niveau, "orange")
        self.assertEqual(rouge.niveau, "rouge")
        self.assertEqual(ia.niveau, "rouge")
        self.assertTrue(ia.alerte_ia)

    def test_delta_covar_et_rang(self):
        Banque = self.env["cours.ews.banque"]
        a = Banque.search([("ticker", "=", "ATW")])
        b = Banque.search([("ticker", "=", "BCP")])
        a.write({"covar_distress": -0.05, "covar_normal": -0.02})
        b.write({"covar_distress": -0.04, "covar_normal": -0.03})
        self.assertAlmostEqual(a.delta_covar, -0.03)
        self.assertAlmostEqual(b.delta_covar, -0.01)
        self.assertLess(a.rang, b.rang)