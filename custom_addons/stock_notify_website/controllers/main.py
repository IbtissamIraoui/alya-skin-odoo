import time

from psycopg2 import IntegrityError
from werkzeug.exceptions import NotFound

from odoo import _
from odoo.http import Controller, request, route


SUBSCRIPTIONS_PER_10_MINUTES = 5


class StockNotifyController(Controller):

    @route(
        "/shop/stock-notify",
        type="http",
        auth="public",
        website=True,
        methods=["POST"],
        csrf=True,
    )
    def subscribe(self, product_tmpl_id=None, email=None, **post):
        try:
            product_id = int(product_tmpl_id or 0)
        except (TypeError, ValueError):
            raise NotFound()

        product = request.env["product.template"].sudo().browse(product_id).exists()
        if not product or not product.is_published:
            raise NotFound()
        if not product.is_storable:
            return request.redirect(f"{product.website_url}?stock_notify=unavailable")

        normalized_email = request.env["stock.notify.request"]._normalize_email(email)
        if not normalized_email:
            return request.redirect(f"{product.website_url}?stock_notify=invalid")

        if sum(product.product_variant_ids.mapped("free_qty")) > 0:
            return request.redirect(f"{product.website_url}?stock_notify=available")

        if not self._allow_subscription():
            return request.redirect(f"{product.website_url}?stock_notify=throttled")

        Notification = request.env["stock.notify.request"].sudo()
        existing = Notification.search([
            ("product_tmpl_id", "=", product.id),
            ("email_normalized", "=", normalized_email),
        ], limit=1)
        # A duplicate answers like a new request, so the form does not reveal who is subscribed.
        if not existing:
            try:
                with request.env.cr.savepoint():
                    Notification.create({
                        "product_tmpl_id": product.id,
                        "email": email,
                    })
            except IntegrityError:
                pass

        return request.redirect(f"{product.website_url}?stock_notify=success")

    @staticmethod
    def _allow_subscription():
        now = time.time()
        recent = [stamp for stamp in request.session.get("alya_notify_attempts", []) if now - stamp < 600]
        if len(recent) >= SUBSCRIPTIONS_PER_10_MINUTES:
            return False
        request.session["alya_notify_attempts"] = recent + [now]
        return True
