from odoo import _, api, fields, models
from odoo.exceptions import UserError


class EwsIndicateur(models.Model):
    _name = "cours.ews.indicateur"
    _description = "Indicateur EWS quotidien"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "date"
    _order = "date desc"
    _sql_constraints = [
        ("date_unique", "unique(date)", "Un seul indicateur par date."),
    ]

    date = fields.Date(required=True, index=True)
    correlation_moyenne = fields.Float(
        string="Corrélation moyenne", digits=(16, 6), group_operator="avg"
    )
    covar_systeme = fields.Float(
        string="CoVaR système", digits=(16, 6), group_operator="avg"
    )
    score_anomalie = fields.Float(
        string="Score d'anomalie IA", digits=(16, 4), group_operator="avg"
    )
    alerte_ia = fields.Boolean(string="Alerte IA")
    niveau = fields.Selection(
        [("vert", "Vert"), ("orange", "Orange"), ("rouge", "Rouge")],
        string="Niveau",
        default="vert",
        tracking=True,
    )

    @api.model
    def recalculer_niveaux(self):
        """Vert / orange / rouge pour tous les jours, selon les seuils de la config."""
        config = self.env["cours.ews.config"].get_config()
        config.calculer_seuils()

        groupes = {"vert": [], "orange": [], "rouge": []}
        ids_ia = []

        for rec in self.search([]):
            alerte = rec.score_anomalie > config.seuil_anomalie
            if alerte:
                ids_ia.append(rec.id)
            if rec.correlation_moyenne >= config.seuil_rouge or alerte:
                groupes["rouge"].append(rec.id)
            elif rec.correlation_moyenne >= config.seuil_orange:
                groupes["orange"].append(rec.id)
            else:
                groupes["vert"].append(rec.id)

        tout = self.with_context(tracking_disable=True).search([])
        tout.write({"alerte_ia": False})
        self.browse(ids_ia).with_context(tracking_disable=True).write(
            {"alerte_ia": True}
        )

        for niveau, ids in groupes.items():
            self.browse(ids).with_context(tracking_disable=True).write(
                {"niveau": niveau}
            )

    def _notifier_si_rouge(self):
        """Alerte (chatter + activité) si le dernier jour vient de passer au rouge."""
        derniers = self.search([], order="date desc", limit=2)
        if (
            len(derniers) < 2
            or derniers[0].niveau != "rouge"
            or derniers[1].niveau == "rouge"
        ):
            return

        rec = derniers[0]
        rec.message_post(
            body=_("Le niveau d'alerte est passé au ROUGE le %s.") % rec.date
        )
        rec.activity_schedule(
            "mail.mail_activity_data_todo",
            summary="Alerte EWS : niveau rouge",
            note="Vérifier la corrélation moyenne et le score d'anomalie.",
            user_id=self.env.user.id,
        )

    @api.model
    def action_situation_actuelle(self):
        """Ouvre la fiche du dernier jour : c'est le « feu » du moment."""
        dernier = self.search([], order="date desc", limit=1)
        if not dernier:
            return self.env["ir.actions.act_window"]._for_xml_id(
                "cours_derives.action_ews_import_wizard"
            )
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": dernier.id,
            "view_mode": "form",
            "target": "current",
        }