from collections import defaultdict
from datetime import timedelta
from math import ceil

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _name = "product.template"
    _inherit = ["product.template", "mail.activity.mixin"]

    def action_download_replenishment_pdf(self):
        self.ensure_one()
        if not self.is_storable:
            raise UserError(_("La fiche de réapprovisionnement concerne les produits stockables."))
        return {
            "type": "ir.actions.act_url",
            "url": f"/smart_replenishment/replenishment-pdf/{self.id}",
            "target": "new",
        }

    sr_manual_threshold = fields.Float(
        string="Seuil manuel de secours",
        digits="Product Unit",
        help="Utilisé tant qu'aucune livraison client n'est disponible dans la période d'analyse.",
    )
    sr_average_daily_demand = fields.Float(
        string="Demande moyenne / jour",
        digits=(16, 4),
        readonly=True,
        copy=False,
    )
    sr_alert_threshold = fields.Float(
        string="Seuil d'alerte",
        digits="Product Unit",
        readonly=True,
        copy=False,
    )
    sr_stock_coverage_days = fields.Float(
        string="Couverture (jours)",
        digits=(16, 2),
        readonly=True,
        copy=False,
    )
    sr_suggested_qty = fields.Float(
        string="Quantité suggérée",
        digits="Product Unit",
        readonly=True,
        copy=False,
    )
    sr_alert_level = fields.Selection(
        [
            ("normal", "Normal"),
            ("attention", "Attention"),
            ("critical", "Critique"),
        ],
        string="Niveau de réapprovisionnement",
        default="normal",
        readonly=True,
        copy=False,
        index=True,
    )
    sr_best_supplier_id = fields.Many2one(
        "res.partner",
        string="Meilleur fournisseur",
        readonly=True,
        copy=False,
    )
    sr_last_recomputed = fields.Datetime(
        string="Dernier recalcul",
        readonly=True,
        copy=False,
    )

    @api.model
    def _sr_alert_level(self, stock, threshold, coverage, lead_days, has_demand=True):
        """Retourne le niveau d'alerte selon les seuils du cahier des charges."""
        if stock <= 0 or (
            threshold > 0 and stock <= threshold / 2.0
        ) or (has_demand and lead_days > 0 and coverage < lead_days):
            return "critical"
        if stock <= threshold:
            return "attention"
        return "normal"

    @api.model
    def _sr_parameters(self):
        params = self.env["ir.config_parameter"].sudo()
        return {
            "analysis_days": max(int(params.get_param("smart_replenishment.analysis_days", 60)), 1),
            "safety_days": max(float(params.get_param("smart_replenishment.safety_days", 3.0)), 0.0),
            "target_days": max(float(params.get_param("smart_replenishment.target_days", 30.0)), 0.0),
            "auto_rfq": params.get_param("smart_replenishment.auto_rfq", "False").lower() in ("1", "true", "yes"),
        }

    @api.model
    def _cron_recompute_indicators(self):
        """Recalcule en lots les produits stockables à partir des livraisons terminées."""
        params = self._sr_parameters()
        start = fields.Datetime.now() - timedelta(days=params["analysis_days"])
        templates = self.search([("is_storable", "=", True)])
        if not templates:
            return True

        moves = self.env["stock.move"].sudo()._read_group(
            [
                ("state", "=", "done"),
                ("picking_type_id.code", "=", "outgoing"),
                ("location_dest_id.usage", "=", "customer"),
                ("date", ">=", start),
                ("product_id.product_tmpl_id", "in", templates.ids),
            ],
            ["product_id"],
            ["quantity:sum"],
        )
        shipped_by_template = defaultdict(float)
        for product, quantity in moves:
            if product:
                shipped_by_template[product.product_tmpl_id.id] += quantity or 0.0

        partners = templates.mapped("seller_ids.partner_id")
        partners._compute_sr_supplier_scores()
        score_by_partner = {partner.id: partner.sr_supplier_score for partner in partners}
        now = fields.Datetime.now()
        critical = self.browse()

        for template in templates:
            shipped = shipped_by_template.get(template.id, 0.0)
            daily_demand = shipped / params["analysis_days"]
            variants = template.product_variant_ids
            free_stock = sum(variants.mapped("free_qty"))
            forecast_stock = sum(variants.mapped("virtual_available"))

            sellers = template.seller_ids.filtered(lambda seller: seller.partner_id)
            best_seller = sellers.sorted(
                key=lambda seller: (
                    -score_by_partner.get(seller.partner_id.id, 50.0),
                    seller.delay,
                    seller.sequence,
                )
            )[:1]
            lead_days = best_seller.delay if best_seller else 0.0
            safety_days = params["safety_days"]
            target_days = params["target_days"]

            threshold = (
                daily_demand * (lead_days + safety_days)
                if daily_demand > 0
                else max(template.sr_manual_threshold, 0.0)
            )
            coverage = free_stock / daily_demand if daily_demand > 0 else 0.0
            if daily_demand > 0:
                suggested = max(
                    ceil(
                        daily_demand * (lead_days + safety_days + target_days)
                        - forecast_stock
                    ),
                    0,
                )
            else:
                # Sans historique, le seuil manuel sert également de cible de secours.
                suggested = max(ceil(template.sr_manual_threshold - forecast_stock), 0)

            level = self._sr_alert_level(
                free_stock,
                threshold,
                coverage,
                lead_days,
                has_demand=daily_demand > 0,
            )
            old_level = template.sr_alert_level
            template.write({
                "sr_average_daily_demand": daily_demand,
                "sr_alert_threshold": threshold,
                "sr_stock_coverage_days": coverage,
                "sr_suggested_qty": suggested,
                "sr_alert_level": level,
                "sr_best_supplier_id": best_seller.partner_id.id if best_seller else False,
                "sr_last_recomputed": now,
            })
            if old_level != level:
                template._sr_schedule_level_activity(level)
                if level == "critical":
                    template.message_post(
                        body=_(
                            "Alerte critique de réapprovisionnement : stock disponible %(stock)s, "
                            "seuil %(threshold)s et quantité suggérée %(qty)s.",
                            stock=free_stock,
                            threshold=threshold,
                            qty=suggested,
                        ),
                        subtype_xmlid="mail.mt_note",
                    )
            if level == "critical":
                critical |= template

        if params["auto_rfq"] and critical:
            self._sr_create_auto_rfqs(critical)
        return True

    def _sr_schedule_level_activity(self, level):
        self.ensure_one()
        labels = dict(self._fields["sr_alert_level"].selection)
        summaries = {key: _("Réapprovisionnement : %s", labels[key]) for key in ("attention", "critical")}
        # An activity of the previous level no longer applies once the level has changed.
        outdated = self.env["mail.activity"].search([
            ("res_model", "=", self._name),
            ("res_id", "=", self.id),
            ("summary", "in", [text for key, text in summaries.items() if key != level]),
        ])
        if outdated:
            outdated.action_feedback(feedback=_("Niveau de réapprovisionnement passé à : %s", labels[level]))
        if level == "normal":
            return
        summary = summaries[level]
        activity = self.env["mail.activity"].search([
            ("res_model", "=", self._name),
            ("res_id", "=", self.id),
            ("summary", "=", summary),
        ], limit=1)
        if not activity:
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                summary=summary,
                note=_("Stock disponible : %(stock)s; seuil : %(threshold)s; quantité suggérée : %(qty)s.",
                       stock=sum(self.product_variant_ids.mapped("free_qty")),
                       threshold=self.sr_alert_threshold,
                       qty=self.sr_suggested_qty),
                user_id=self.responsible_id.id or self.env.user.id,
            )

    @api.model
    def _sr_create_auto_rfqs(self, products):
        open_lines = self.env["purchase.order.line"].search([
            ("product_id.product_tmpl_id", "in", products.ids),
            ("order_id.state", "in", ("draft", "sent", "to approve")),
        ])
        already_requested = open_lines.mapped("product_id.product_tmpl_id")
        products = products - already_requested
        products = products.filtered(lambda product: product.sr_suggested_qty > 0)
        if products:
            wizard = self.env["smart.replenishment.rfq.wizard"].create({
                "product_tmpl_ids": [(6, 0, products.ids)],
            })
            wizard.action_create_rfqs()
