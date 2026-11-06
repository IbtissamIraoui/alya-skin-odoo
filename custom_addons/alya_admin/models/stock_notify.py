from odoo import models


class StockNotifyRequest(models.Model):
    _inherit = "stock.notify.request"

    def action_alya_relaunch(self):
        """Relance manuelle : remet les erreurs en attente puis lance tout de suite l'envoi habituel."""
        self.action_retry()
        self.env.ref("stock_notify_website.ir_cron_stock_notify_back_in_stock").sudo()._trigger()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Relance programmée",
                "message": "Les demandes sélectionnées seront traitées par l'envoi automatique dans un instant.",
                "type": "success",
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }
