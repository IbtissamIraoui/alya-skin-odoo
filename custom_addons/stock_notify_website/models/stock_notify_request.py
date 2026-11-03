from datetime import timedelta
import re

from markupsafe import escape

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockNotifyRequest(models.Model):
    _name = "stock.notify.request"
    _description = "Demande de notification de disponibilité Alya Skin"
    _order = "create_date desc, id desc"

    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Produit",
        required=True,
        ondelete="cascade",
        index=True,
    )
    email = fields.Char(string="Adresse e-mail", required=True)
    email_normalized = fields.Char(
        string="E-mail normalisé",
        required=True,
        index=True,
        copy=False,
    )
    state = fields.Selection(
        [
            ("pending", "En attente"),
            ("notified", "Notifié"),
            ("error", "Erreur"),
        ],
        string="État",
        required=True,
        default="pending",
        index=True,
    )
    mail_id = fields.Many2one(
        "mail.mail",
        string="Courriel Odoo",
        readonly=True,
        copy=False,
        ondelete="set null",
    )
    mail_state = fields.Selection(related="mail_id.state", string="État du courriel")
    notified_at = fields.Datetime(string="Ajout à la file d'e-mails", readonly=True)
    error_message = fields.Text(string="Détail de l'erreur", readonly=True)

    _unique_product_email = models.Constraint(
        "UNIQUE(product_tmpl_id, email_normalized)",
        "Une demande existe déjà pour cette adresse et ce produit.",
    )

    @api.model
    def _normalize_email(self, email):
        value = (email or "").strip().lower()
        if len(value) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            return False
        return value

    @api.model_create_multi
    def create(self, vals_list):
        normalized_vals = []
        for values in vals_list:
            values = dict(values)
            normalized = self._normalize_email(values.get("email"))
            if not normalized:
                raise ValidationError(_("Veuillez saisir une adresse e-mail valide."))
            values["email"] = values["email"].strip()
            values["email_normalized"] = normalized
            normalized_vals.append(values)
        return super().create(normalized_vals)

    def action_retry(self):
        self.filtered(lambda request: request.state == "error").write({
            "state": "pending",
            "error_message": False,
        })
        return True

    @api.model
    def _cron_notify_back_in_stock(self):
        # Une erreur SMTP après l'ajout à la file n'est pas confondue avec la mise en file.
        failed_mail = self.search([
            ("state", "=", "notified"),
            ("mail_id.state", "=", "exception"),
        ])
        failed_mail.write({
            "state": "error",
            "error_message": _("L'envoi du courriel a échoué. Vérifier le serveur sortant et réessayer."),
        })

        # Filter on stock before the batch limit: requests on products still out of stock must
        # not fill the batch and starve the ones that can be sent.
        pending = self.search([("state", "=", "pending")], order="id").filtered(
            lambda notification: notification.product_tmpl_id.sudo().is_storable
            and sum(notification.product_tmpl_id.sudo().product_variant_ids.mapped("free_qty")) > 0
        )[:500]
        for notification in pending:
            product = notification.product_tmpl_id.sudo()

            try:
                with self.env.cr.savepoint():
                    base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url", "")
                    product_url = f"{base_url}{product.website_url}"
                    sender = (
                        self.env.company.email_formatted
                        or self.env.user.email_formatted
                        or "Alya Skin <noreply@example.invalid>"
                    )
                    body = _(
                        "<p>Bonjour,</p><p>Le produit <strong>%(product)s</strong> est de nouveau disponible.</p>"
                        "<p><a href=\"%(url)s\">Voir le produit</a></p>",
                        product=escape(product.display_name),
                        url=escape(product_url),
                    )
                    mail = self.env["mail.mail"].sudo().create({
                        "email_from": sender,
                        "email_to": notification.email,
                        "subject": _("Alya Skin : produit de nouveau disponible"),
                        "body_html": body,
                        "auto_delete": False,
                    })
                    notification.write({
                        "state": "notified",
                        "mail_id": mail.id,
                        "notified_at": fields.Datetime.now(),
                        "error_message": False,
                    })
            except Exception as error:
                notification.write({
                    "state": "error",
                    "error_message": str(error)[:2000],
                })
        return True
