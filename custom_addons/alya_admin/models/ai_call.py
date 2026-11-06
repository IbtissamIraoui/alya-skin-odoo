from odoo import api, fields, models

# Tarifs publics en dollars par million de tokens (entrée, sortie), relevés en novembre 2026
# sur aistudio.google.com/docs/pricing. Gemini 3.8 Flash double au 1er janvier 2027.
PRICES_USD_PER_MILLION = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.8-flash": (0.75, 3.75),
}


class AlyaAICall(models.Model):
    """Un appel au fournisseur d'analyse : de quoi suivre pannes et coûts, sans photo ni clé."""

    _name = "alya.ai.call"
    _description = "Appel au fournisseur d'analyse IA Alya"
    _order = "create_date desc, id desc"
    _rec_name = "reference"

    analysis_id = fields.Many2one(
        "alyaskin.skin.analysis", string="Accès d'analyse", index=True, ondelete="set null", readonly=True,
    )
    reference = fields.Char(string="Référence", readonly=True)
    provider = fields.Char(string="Fournisseur", readonly=True)
    model_name = fields.Char(string="Modèle", readonly=True)
    status = fields.Selection([
        ("ok", "Réussi"),
        ("invalid", "Réponse invalide"),
        ("timeout", "Délai dépassé"),
        ("quota", "Quota atteint"),
        ("unavailable", "Service indisponible"),
        ("config", "Configuration refusée"),
    ], string="Statut", readonly=True, index=True)
    detail = fields.Char(string="Détail technique", readonly=True, help="Code HTTP ou type d'erreur, jamais le contenu.")
    duration = fields.Float(string="Durée (s)", digits=(6, 1), readonly=True)
    tokens_input = fields.Integer(string="Tokens en entrée", readonly=True)
    tokens_output = fields.Integer(string="Tokens en sortie", readonly=True)
    tokens_thinking = fields.Integer(string="Tokens de réflexion", readonly=True)
    # Un appel coûte de l'ordre du centime : 4 décimales, sinon le cumul mensuel serait faussé.
    cost = fields.Float(string="Coût estimé (DH)", digits=(10, 4), readonly=True,
                        help="Estimation à partir des tarifs publics et du taux $ → DH.")
    priced = fields.Boolean(string="Tarif connu", readonly=True)

    @api.model
    def _record(self, reference, provider, duration, status, detail=""):
        usage = provider.usage or {}
        tokens = {key: int(usage.get(key) or 0) for key in ("input", "output", "thinking")}
        price = PRICES_USD_PER_MILLION.get(provider.model)
        cost = 0.0
        if price:
            # La réflexion est facturée comme la sortie.
            usd = (tokens["input"] * price[0] + (tokens["output"] + tokens["thinking"]) * price[1]) / 1_000_000
            cost = usd * self._usd_rate()
        analysis = self.env["alyaskin.skin.analysis"].sudo().search(
            [("sale_order_id.name", "=", reference)], order="id desc", limit=1,
        ) if reference else self.env["alyaskin.skin.analysis"]
        return self.sudo().create({
            "analysis_id": analysis.id,
            "reference": reference or "",
            "provider": provider.code,
            "model_name": provider.model or "",
            "status": status if status in dict(self._fields["status"].selection) else "invalid",
            "detail": (detail or "")[:64],
            "duration": round(duration, 1),
            "tokens_input": tokens["input"],
            "tokens_output": tokens["output"],
            "tokens_thinking": tokens["thinking"],
            "cost": cost,
            "priced": bool(price),
        })

    @api.model
    def _usd_rate(self):
        try:
            return float(self.env["ir.config_parameter"].sudo().get_param("alya_admin.usd_mad_rate", "10"))
        except ValueError:
            return 10.0
