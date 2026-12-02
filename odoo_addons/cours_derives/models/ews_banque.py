from odoo import api, fields, models

class EwsBanque(models.Model):
    _name = "cours.ews.banque"
    _description = "Banque suivie par l'EWS"
    _order = "delta_covar" # le plus négatif (le plus systémique) en premier
    _sql_constraints = [("ticker_unique", "unique(ticker)", "Ce ticker existe déjà.")]
    name = fields.Char(string="Banque", required=True)
    ticker = fields.Char(required=True)
    covar_distress = fields.Float(string="CoVaR détresse", digits=(16, 6))
    covar_normal = fields.Float(string="CoVaR normal", digits=(16, 6))
    delta_covar = fields.Float(string="ΔCoVaR", digits=(16, 6),
compute="_compute_delta", store=True)
    rang = fields.Integer(string="Rang systémique", compute="_compute_rang")
    date_calcul = fields.Date(string="Date du calcul")
    @api.depends("covar_distress", "covar_normal")
    def _compute_delta(self):
        for rec in self:
            rec.delta_covar = rec.covar_distress - rec.covar_normal
    @api.depends("delta_covar")
    def _compute_rang(self):
        ordre = self.search([], order="delta_covar asc")
        position = {b.id: i + 1 for i, b in enumerate(ordre)}
        for rec in self:
            rec.rang = position.get(rec.id, 0)
