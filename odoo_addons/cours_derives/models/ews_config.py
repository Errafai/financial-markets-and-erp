from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


def percentile(valeurs, p):
    """Percentile p (0-100), interpolation linéaire, sans numpy."""
    data = sorted(valeurs)
    k = (len(data) - 1) * p / 100.0
    bas = int(k)
    haut = min(bas + 1, len(data) - 1)
    return data[bas] + (data[haut] - data[bas]) * (k - bas)

class EwsConfig(models.Model):
    _name = "cours.ews.config"
    _description = "Paramètres de l'Early Warning System"
    name = fields.Char(default="Paramètres EWS", required=True)
    seuil_orange_pct = fields.Float(string="Percentile orange", default=75.0)
    seuil_rouge_pct = fields.Float(string="Percentile rouge", default=90.0)
    date_fin_calibrage = fields.Date(string="Fin du calibrage",
required=True)
    seuil_anomalie = fields.Float(string="Seuil d'anomalie IA", digits=(16,
4), default=5.9)
    seuil_orange = fields.Float(string="Corrélation orange", digits=(16, 4),
readonly=True)
    seuil_rouge = fields.Float(string="Corrélation rouge", digits=(16, 4),
readonly=True)
    @api.constrains("seuil_orange_pct", "seuil_rouge_pct")

    def _check_percentiles(self):
        for rec in self:
            if not 0 < rec.seuil_orange_pct < rec.seuil_rouge_pct < 100:
                raise ValidationError("Il faut 0 < percentile orange <percentile rouge < 100.")
    @api.model
    def get_config(self):
        return self.search([], limit=1) or self.create({"date_fin_calibrage":
"2025-12-15"})
    def calculer_seuils(self):
        """Percentiles de la corrélation moyenne, calculés sur le calibrage
uniquement."""
        self.ensure_one()
        calibrage = self.env["cours.ews.indicateur"].search(
            [("date", "<=", self.date_fin_calibrage)]
)
        valeurs = calibrage.mapped("correlation_moyenne")
        if len(valeurs) < 30:
            raise UserError("Moins de 30 jours dans la période de calibrage : importez les données.")
        self.seuil_orange = percentile(valeurs, self.seuil_orange_pct)
        self.seuil_rouge = percentile(valeurs, self.seuil_rouge_pct)
    
    def action_recalculer(self):
        self.ensure_one()
        self.env["cours.ews.indicateur"].recalculer_niveaux()
        return {"type": "ir.actions.client", "tag": "reload"}
