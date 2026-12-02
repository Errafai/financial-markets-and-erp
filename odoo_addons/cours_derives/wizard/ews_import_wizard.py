import base64
import csv
import io

from odoo import fields, models
from odoo.exceptions import UserError


class EwsImportWizard(models.TransientModel):
    _name = "cours.ews.import.wizard"
    _description = "Import des résultats Python (CSV)"

    fichier_indicateurs = fields.Binary(string="ews_indicateurs.csv")
    nom_indicateurs = fields.Char()
    fichier_banques = fields.Binary(string="ews_banques.csv")
    nom_banques = fields.Char()

    def _lire_csv(self, contenu):
        texte = base64.b64decode(contenu).decode("utf-8-sig")
        return list(csv.DictReader(io.StringIO(texte)))

    def _importer_indicateurs(self):
        Indicateur = self.env["cours.ews.indicateur"].with_context(
            tracking_disable=True, mail_create_nolog=True
        )
        existants = {r.date: r for r in Indicateur.search([])}
        a_creer = []
        for ligne in self._lire_csv(self.fichier_indicateurs):
            jour = fields.Date.to_date(ligne["date"])
            valeurs = {
                "date": jour,
                "correlation_moyenne": float(ligne["correlation_moyenne"]),
                "covar_systeme": float(ligne.get("covar_systeme") or 0.0),
                "score_anomalie": float(ligne.get("score_anomalie") or 0.0),
            }
            if jour in existants:
                existants[jour].write(valeurs)
            else:
                a_creer.append(valeurs)
        Indicateur.create(a_creer)

    def _importer_banques(self):
        Banque = self.env["cours.ews.banque"]
        for ligne in self._lire_csv(self.fichier_banques):
            valeurs = {
                "ticker": ligne["ticker"].strip(),
                "covar_distress": float(ligne["covar_distress"]),
                "covar_normal": float(ligne["covar_normal"]),
                "date_calcul": fields.Date.today(),
            }
            banque = Banque.search([("ticker", "=", valeurs["ticker"])], limit=1)
            if banque:
                banque.write(valeurs)
            else:
                Banque.create({**valeurs, "name": ligne.get("name") or valeurs["ticker"]})

    def action_importer(self):
        self.ensure_one()
        if not (self.fichier_indicateurs or self.fichier_banques):
            raise UserError("Choisissez au moins un fichier CSV.")
        if self.fichier_banques:
            self._importer_banques()
        if self.fichier_indicateurs:
            self._importer_indicateurs()
            Indicateur = self.env["cours.ews.indicateur"]
            Indicateur.recalculer_niveaux()
            Indicateur._notifier_si_rouge()
            action = "cours_derives.action_ews_indicateur"
        else:
            action = "cours_derives.action_ews_banque"
        return self.env["ir.actions.act_window"]._for_xml_id(action)