from odoo import models


class ProductWishlist(models.Model):
    _inherit = "product.wishlist"

    def current(self):
        # Le service d'analyse n'a pas sa place parmi les favoris (ajout éventuel par l'URL produit).
        return super().current().filtered(
            lambda wish: not wish.sudo().product_id.product_tmpl_id.alya_analysis_service
        )
