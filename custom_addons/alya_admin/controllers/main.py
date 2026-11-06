from odoo.http import request, route

from odoo.addons.alya_shop_3d.controllers.main import AlyaShop3D, DEFAULT_AISLE


class AlyaShop3DAdmin(AlyaShop3D):
    """Applique les réglages de l'administration Alya ; les routes restent celles de alya_shop_3d."""

    @staticmethod
    def _alya_config():
        return request.env.ref("alya_admin.shop3d_config", raise_if_not_found=False)

    @route()
    def shop_3d(self, **kwargs):
        config = self._alya_config()
        if config and not config.sudo().enabled:
            return request.redirect("/shop")
        return super().shop_3d(**kwargs)

    @route()
    def shop_3d_products(self, **kwargs):
        config = self._alya_config()
        if config and not config.sudo().enabled:
            return request.make_json_response({"error": "disabled"}, status=404)
        return super().shop_3d_products(**kwargs)

    def _alya_products_payload(self):
        payload = super()._alya_products_payload()
        config = self._alya_config()
        if not config:
            return payload
        config = config.sudo()
        hidden = set(config.hidden_product_ids.ids)
        aisle_by_category = {
            category.id: aisle.code for aisle in config.aisle_ids for category in aisle.category_ids
        }
        payload = [item for item in payload if item["template_id"] not in hidden]
        if aisle_by_category:
            categories = {
                product.id: product.categ_id.id
                for product in request.env["product.template"].sudo().browse([item["template_id"] for item in payload])
            }
            for item in payload:
                item["aisle"] = aisle_by_category.get(categories.get(item["template_id"]), DEFAULT_AISLE)
        return payload
