import logging
import secrets

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


DATA_RETENTION_DAYS = 90


class AlyaSkinAnalysis(models.Model):
    _name = "alyaskin.skin.analysis"
    _description = "Accès au conseiller IA Alya"
    _order = "create_date desc, id desc"

    name = fields.Char(default="Nouvelle analyse Alya", required=True)
    sale_order_line_id = fields.Many2one(
        "sale.order.line", required=True, index=True, ondelete="restrict"
    )
    sale_order_id = fields.Many2one(related="sale_order_line_id.order_id", store=True, index=True)
    partner_id = fields.Many2one(related="sale_order_id.partner_id", store=True, index=True, string="Client")
    access_token = fields.Char(required=True, copy=False, index=True, readonly=True)
    state = fields.Selection([
        ("paid", "Payé — analyse disponible"),
        ("analyzed", "Analyse effectuée"),
        ("expired", "Expiré"),
        ("deleted", "Données supprimées"),
    ], default="paid", required=True, index=True)
    analyses_allowed = fields.Integer(default=1, required=True, readonly=True)
    analyses_used = fields.Integer(default=0, required=True, readonly=True)
    expires_at = fields.Datetime(required=True, index=True, readonly=True)
    analysis_json = fields.Text(copy=False)
    answers_json = fields.Text(copy=False)
    routine_json = fields.Text(copy=False)
    doctors_json = fields.Text(copy=False)
    last_attempt_at = fields.Datetime(copy=False)
    attempt_count = fields.Integer(default=0, copy=False)

    _sale_line_unique = models.Constraint(
        "unique(sale_order_line_id)", "Une ligne d’achat ne peut créer qu’un accès Alya."
    )
    _token_unique = models.Constraint("unique(access_token)", "Le jeton doit être unique.")
    _one_analysis = models.Constraint("check(analyses_allowed = 1)", "Un achat autorise une analyse.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals.setdefault("access_token", secrets.token_urlsafe(32))
            vals.setdefault("expires_at", fields.Datetime.now() + relativedelta(days=7))
            vals.setdefault("analyses_allowed", 1)
        return super().create(vals_list)

    def _is_purchase_paid(self):
        self.ensure_one()
        order = self.sale_order_id.sudo()
        line = self.sale_order_line_id.sudo()
        if (not line.product_id.product_tmpl_id.alya_analysis_service
                or order.state not in ("sale", "done")
                or not order._is_paid()):
            return False
        paid = order.transaction_ids.filtered(
            lambda tx: tx.state == "done" and order in tx.sale_order_ids
        )
        return bool(paid)

    def _refresh_expiry(self):
        self.ensure_one()
        # Only an unused access expires: a finished report stays readable until it is purged.
        if self.state == "paid" and self.expires_at <= fields.Datetime.now():
            self.sudo().write({"state": "expired"})
        return self.state == "expired"

    def _has_valid_access(self, require_unused=False):
        self.ensure_one()
        if self._refresh_expiry() or not self._is_purchase_paid():
            return False
        if require_unused:
            return self.state == "paid" and self.analyses_used < self.analyses_allowed
        return self.state in ("paid", "analyzed")

    def action_reset_attempts(self):
        # Après une panne du fournisseur : la cliente retrouve ses essais, l'analyse payée reste due.
        self.filtered(lambda analysis: analysis.state == "paid").sudo().write({"attempt_count": 0})

    def _erase_personal_data(self):
        self.sudo().write({
            "state": "deleted",
            "analysis_json": False,
            "answers_json": False,
            "routine_json": False,
            "doctors_json": False,
        })

    @api.model
    def _cron_purge_old_data(self):
        limit = fields.Datetime.now() - relativedelta(days=DATA_RETENTION_DAYS)
        self.sudo().search([
            ("state", "in", ("analyzed", "expired")), ("expires_at", "<", limit),
        ])._erase_personal_data()

    @api.model
    def _grant_for_order_line(self, line):
        line = line.sudo().exists()
        if not line or not line.product_id.product_tmpl_id.alya_analysis_service:
            return self.browse()
        existing = self.sudo().search([("sale_order_line_id", "=", line.id)], limit=1)
        if existing:
            return existing
        order = line.order_id
        txs = order.transaction_ids.filtered(lambda tx: tx.state == "done")
        if order.state not in ("sale", "done") or not order._is_paid() or not txs:
            return self.browse()
        try:
            with self.env.cr.savepoint():
                self._invoice_paid_order(order, txs)
        except (UserError, ValidationError):
            # The customer paid: a billing issue is for the back office, not a reason to refuse access.
            _logger.exception("Facture Alya non créée pour %s", order.name)
        return self.sudo().create({
            "name": "Analyse Alya — %s" % order.name,
            "sale_order_line_id": line.id,
        })

    @api.model
    def _invoice_paid_order(self, order, txs):
        if not order.invoice_ids.filtered(lambda inv: inv.state == "posted"):
            if not order.invoice_ids:
                txs._invoice_sale_orders()
            for move in order.invoice_ids.filtered(lambda inv: inv.state == "draft"):
                move.action_post()

    @api.model
    def _find_by_token(self, token):
        if not token or len(token) > 100:
            return self.browse()
        return self.sudo().search([("access_token", "=", token)], limit=1)
