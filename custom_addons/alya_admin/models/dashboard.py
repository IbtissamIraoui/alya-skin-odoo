from datetime import datetime, time

import pytz

from odoo import _, fields, models


class AlyaAdminDashboard(models.Model):
    """Fiche unique dont les chiffres sont calculés à l'ouverture ; chaque tuile ouvre une vue native."""

    _name = "alya.admin.dashboard"
    _description = "Tableau de bord Alya Skin"

    name = fields.Char(default="Tableau de bord Alya Skin", readonly=True)
    currency_id = fields.Many2one("res.currency", compute="_compute_kpis")
    sales_today_amount = fields.Monetary(string="Ventes du jour", compute="_compute_kpis")
    sales_today_count = fields.Integer(string="Commandes du jour", compute="_compute_kpis")
    critical_count = fields.Integer(string="Produits critiques", compute="_compute_kpis")
    attention_count = fields.Integer(string="Produits à surveiller", compute="_compute_kpis")
    pending_alert_count = fields.Integer(string="Alertes en attente", compute="_compute_kpis")
    error_alert_count = fields.Integer(string="Alertes en erreur", compute="_compute_kpis")
    ai_month_analyses = fields.Integer(string="Analyses IA du mois", compute="_compute_kpis")
    ai_month_failures = fields.Integer(string="Appels IA en échec", compute="_compute_kpis")
    ai_month_cost = fields.Monetary(string="Coût IA estimé", compute="_compute_kpis")
    ai_mode = fields.Char(string="Mode IA", compute="_compute_kpis")

    def _day_bounds(self):
        # Début et fin de la journée de l'utilisateur, convertis en UTC pour les dates Odoo.
        tz = pytz.timezone(self.env.user.tz or "Africa/Casablanca")
        today = datetime.now(tz).date()
        start = tz.localize(datetime.combine(today, time.min)).astimezone(pytz.utc).replace(tzinfo=None)
        end = tz.localize(datetime.combine(today, time.max)).astimezone(pytz.utc).replace(tzinfo=None)
        return start, end

    def _month_start(self):
        tz = pytz.timezone(self.env.user.tz or "Africa/Casablanca")
        first = datetime.now(tz).date().replace(day=1)
        return tz.localize(datetime.combine(first, time.min)).astimezone(pytz.utc).replace(tzinfo=None)

    def _sales_domain(self):
        start, end = self._day_bounds()
        return [("state", "=", "sale"), ("date_order", ">=", start), ("date_order", "<=", end)]

    def _ai_domain(self):
        return [("create_date", ">=", self._month_start())]

    def _compute_kpis(self):
        env = self.env
        orders = env["sale.order"].sudo().search(self._sales_domain())
        products = env["product.template"].sudo()
        alerts = env["stock.notify.request"].sudo()
        calls = env["alya.ai.call"].sudo().search(self._ai_domain())
        status = env["alyaskin.ai.service"].sudo().ai_status()
        modes = {"mock": _("Démo (résultat fictif)"), "free": _("Palier gratuit"), "paid": _("Palier payant")}
        values = {
            "currency_id": env.company.currency_id.id,
            "sales_today_amount": sum(orders.mapped("amount_total")),
            "sales_today_count": len(orders),
            "critical_count": products.search_count([("sr_alert_level", "=", "critical")]),
            "attention_count": products.search_count([("sr_alert_level", "=", "attention")]),
            "pending_alert_count": alerts.search_count([("state", "=", "pending")]),
            "error_alert_count": alerts.search_count([("state", "=", "error")]),
            "ai_month_analyses": len(calls.filtered(lambda call: call.status == "ok")),
            "ai_month_failures": len(calls.filtered(lambda call: call.status != "ok")),
            "ai_month_cost": sum(calls.mapped("cost")),
            "ai_mode": "%s · %s" % (status["label"], modes.get(status["mode"], status["mode"])),
        }
        for dashboard in self:
            dashboard.update(values)

    def _open(self, name, model, domain, views, context=None):
        return {
            "type": "ir.actions.act_window",
            "name": name,
            "res_model": model,
            "domain": domain,
            "views": [(False, view) for view in views],
            "context": context or {},
            "target": "current",
        }

    def action_open_sales_today(self):
        return self._open(_("Ventes du jour"), "sale.order", self._sales_domain(), ["list", "graph", "pivot", "form"])

    def action_open_critical(self):
        action = self.env["ir.actions.act_window"]._for_xml_id("alya_admin.action_alya_critical_products")
        return action

    def action_open_alerts(self):
        action = self.env["ir.actions.act_window"]._for_xml_id("alya_admin.action_alya_stock_notify")
        action["context"] = {"search_default_filter_pending": 1}
        return action

    def action_open_ai_calls(self):
        action = self.env["ir.actions.act_window"]._for_xml_id("alya_admin.action_alya_ai_calls")
        action["domain"] = self._ai_domain()
        action["name"] = _("Appels IA du mois")
        return action
