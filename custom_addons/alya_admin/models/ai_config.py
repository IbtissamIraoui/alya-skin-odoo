import time

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from odoo.addons.alyaskin_ai_advisor.models.ai_providers import PROVIDERS, ProviderError, read_key

PROVIDER_CHOICES = [
    ("mock", "Mock — démonstration locale"),
    ("gemini", "Google Gemini (AI Studio)"),
    ("anthropic", "Anthropic Claude"),
    ("openai_compatible", "Compatible OpenAI (Groq, proxy)"),
]
TEST_MESSAGES = {
    "config": "Clé refusée ou absente : vérifiez la variable d'environnement du serveur.",
    "timeout": "Le fournisseur n'a pas répondu dans le délai.",
    "quota": "Quota atteint (HTTP 429) : réessayez plus tard ou passez au palier payant.",
    "unavailable": "Le fournisseur est indisponible pour le moment.",
    "invalid": "Le fournisseur a répondu, mais la requête a été refusée (modèle ou URL à vérifier).",
}


class AlyaAIConfig(models.Model):
    """Fiche unique de configuration IA, réservée aux administrateurs Alya.

    Les valeurs de référence restent les paramètres alyaskin_ai.* (aussi modifiables depuis les
    Réglages) : la fiche est relue depuis ces paramètres à chaque ouverture du menu, et chaque
    enregistrement les réécrit. La clé n'est jamais lue ni affichée : seul son état est calculé.
    """

    _name = "alya.ai.config"
    _description = "Configuration de l'analyse IA Alya"

    name = fields.Char(default="Configuration IA", readonly=True)
    provider = fields.Selection(PROVIDER_CHOICES, string="Fournisseur", required=True, default="mock")
    model_name = fields.Char(string="Modèle", help="Vide : modèle par défaut du fournisseur.")
    tier = fields.Selection([("free", "Gratuit (démo uniquement)"), ("paid", "Payant")],
                            string="Palier", required=True, default="free")
    base_url = fields.Char(string="URL de base", help="Seulement pour le fournisseur compatible OpenAI.")
    timeout = fields.Integer(string="Délai maximal (s)", default=60)
    max_retries = fields.Integer(string="Nouveaux essais réseau", default=1)
    hourly_cap = fields.Integer(string="Appels par heure et par IP", default=10)
    usd_mad_rate = fields.Float(string="Taux 1 $ en DH", default=10.0, digits=(6, 2))
    force_production = fields.Boolean(string="Forcer le mode production")
    key_variable = fields.Char(string="Variable de la clé", compute="_compute_status")
    key_status = fields.Char(string="Clé", compute="_compute_status")
    default_model = fields.Char(string="Modèle par défaut", compute="_compute_status")
    sellable = fields.Boolean(string="Analyse en vente", compute="_compute_status")
    warnings = fields.Text(string="Avertissements", compute="_compute_status")
    test_result = fields.Text(string="Résultat du test", readonly=True)

    PARAM_FIELDS = ("provider", "model_name", "tier", "base_url", "timeout", "max_retries",
                    "hourly_cap", "usd_mad_rate", "force_production")

    @api.model
    def _check_admin(self):
        if not self.env.user.has_group("alya_admin.group_alya_admin"):
            raise AccessError(_("La configuration de l'analyse IA est réservée aux administrateurs Alya."))

    @api.model
    def _values_from_params(self):
        params = self.env["ir.config_parameter"].sudo()
        provider = params.get_param("alyaskin_ai.provider", "mock")
        return {
            "provider": provider if provider in PROVIDERS else "mock",
            "model_name": params.get_param("alyaskin_ai.model") or False,
            "tier": "paid" if params.get_param("alyaskin_ai.tier", "free") == "paid" else "free",
            "base_url": params.get_param("alyaskin_ai.base_url") or False,
            "timeout": int(params.get_param("alyaskin_ai.timeout", 60) or 60),
            "max_retries": int(params.get_param("alyaskin_ai.max_retries", 1) or 0),
            "hourly_cap": int(params.get_param("alyaskin_ai.hourly_cap", 10) or 10),
            "usd_mad_rate": float(params.get_param("alya_admin.usd_mad_rate", 10) or 10),
            "force_production": params.get_param("alyaskin_ai.production") == "1",
        }

    @api.model
    def _alya_default_config(self):
        """L'unique fiche, relue depuis les paramètres enregistrés (jamais une fiche vide)."""
        self._check_admin()
        config = self.sudo().search([], order="id", limit=1)
        values = self._values_from_params()
        if not config:
            config = self.sudo().with_context(alya_from_params=True).create(values)
        else:
            changed = {key: value for key, value in values.items() if config[key] != value}
            if changed:
                config.with_context(alya_from_params=True).write(changed)
        # Recordset neutre : les enregistrements suivants réécrivent bien les paramètres.
        return self.browse(config.id)

    @api.model
    def action_open_config(self):
        config = self._alya_default_config()
        return {
            "type": "ir.actions.act_window",
            "name": _("Configuration IA"),
            "res_model": self._name,
            "res_id": config.id,
            "view_mode": "form",
            "views": [(self.env.ref("alya_admin.view_alya_ai_config_form").id, "form")],
            "target": "current",
        }

    @api.model_create_multi
    def create(self, vals_list):
        self._check_admin()
        if not self.env.context.get("alya_from_params") and self.sudo().search_count([]):
            raise UserError(_("La configuration IA existe déjà : ouvrez Alya Skin > Configuration > Analyse IA."))
        return super().create(vals_list)

    def write(self, vals):
        self._check_admin()
        result = super().write(vals)
        if not self.env.context.get("alya_from_params") and set(vals) & set(self.PARAM_FIELDS):
            self[:1]._save_params()
        return result

    def unlink(self):
        raise UserError(_("La configuration IA ne peut pas être supprimée."))

    @api.depends("provider", "tier", "model_name", "base_url", "force_production")
    def _compute_status(self):
        params = self.env["ir.config_parameter"].sudo()
        status = self.env["alyaskin.ai.service"].sudo().ai_status()
        for config in self:
            cls = PROVIDERS.get(config.provider)
            config.key_variable = cls.env_var if cls and cls.needs_key else ""
            if not cls or not cls.needs_key:
                config.key_status = "Aucune clé nécessaire"
            elif read_key(cls, params.get_param("alyaskin_ai.api_key", "")):
                config.key_status = "Présente"
            else:
                config.key_status = "Absente"
            config.default_model = cls.default_model if cls else ""
            # Avertissements de la configuration enregistrée (ai_status du module d'analyse).
            config.sellable = status["sellable"]
            config.warnings = "\n".join(status["warnings"]) or False

    def action_save(self):
        self._check_admin()
        self.ensure_one()
        self._save_params()
        return True

    def _save_params(self):
        self.ensure_one()
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("alyaskin_ai.provider", self.provider)
        params.set_param("alyaskin_ai.model", (self.model_name or "").strip() or False)
        params.set_param("alyaskin_ai.tier", self.tier)
        params.set_param("alyaskin_ai.base_url", (self.base_url or "").strip() or False)
        params.set_param("alyaskin_ai.timeout", max(5, min(300, self.timeout or 60)))
        params.set_param("alyaskin_ai.max_retries", max(0, min(3, self.max_retries)))
        params.set_param("alyaskin_ai.hourly_cap", max(1, min(1000, self.hourly_cap or 10)))
        params.set_param("alya_admin.usd_mad_rate", self.usd_mad_rate or 10.0)
        params.set_param("alyaskin_ai.production", "1" if self.force_production else False)
        # Les statuts calculés (clé, mise en vente) dépendent de ces paramètres.
        self.invalidate_recordset(["key_variable", "key_status", "default_model", "sellable", "warnings"])

    def action_test_connection(self):
        """Enregistre puis envoie une requête texte minimale au fournisseur actif."""
        self.action_save()
        self.test_result = self._ping()
        return True

    def _ping(self):
        provider = self.env["alyaskin.ai.service"].sudo()._provider()
        if not provider:
            return "Fournisseur inconnu."
        if provider.code == "mock":
            return "Mode démo : aucun appel réseau, aucune clé nécessaire."
        if provider.needs_key and not provider.key:
            return "Clé absente : définissez %s sur le serveur, puis relancez Odoo." % provider.env_var
        started = time.monotonic()
        try:
            self._send_ping(provider)
        except ProviderError as exc:
            return "Échec (%s) : %s" % (exc.detail or exc.kind, TEST_MESSAGES.get(exc.kind, "Erreur inconnue."))
        return "Connexion réussie à %s (%s) en %.1f s." % (provider.label, provider.model, time.monotonic() - started)

    @staticmethod
    def _send_ping(provider):
        if provider.code == "gemini":
            provider._post(
                "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % provider.model,
                {"x-goog-api-key": provider.key, "Content-Type": "application/json"},
                {"contents": [{"parts": [{"text": "Réponds OK."}]}], "generationConfig": {"maxOutputTokens": 32}},
            )
        elif provider.code == "anthropic":
            provider._post(
                "https://api.anthropic.com/v1/messages",
                {"x-api-key": provider.key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                {"model": provider.model, "max_tokens": 16, "messages": [{"role": "user", "content": "Réponds OK."}]},
            )
        else:
            provider._post(
                provider.base_url.rstrip("/") + "/chat/completions",
                {"Authorization": "Bearer %s" % provider.key, "Content-Type": "application/json"},
                {"model": provider.model, "max_tokens": 16, "messages": [{"role": "user", "content": "Réponds OK."}]},
            )
