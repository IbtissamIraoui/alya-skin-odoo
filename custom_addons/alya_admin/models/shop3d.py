from odoo import api, fields, models

from odoo.addons.alya_shop_3d.controllers.main import AISLES


class AlyaShop3DConfig(models.Model):
    """Réglages de la visite 3D (fiche unique). Sans correspondance saisie, alya_shop_3d s'applique tel quel."""

    _name = "alya.shop3d.config"
    _description = "Réglages de la boutique 3D Alya"

    name = fields.Char(default="Boutique 3D", readonly=True)
    enabled = fields.Boolean(string="Visite 3D activée", default=True,
                             help="Désactivée : /boutique-3d redirige vers /shop et l'entrée du menu du site est masquée.")
    hidden_product_ids = fields.Many2many(
        "product.template", "alya_shop3d_hidden_product_rel", "config_id", "product_id",
        string="Produits masqués de la visite", domain=[("sale_ok", "=", True)],
    )
    aisle_ids = fields.One2many("alya.shop3d.aisle", "config_id", string="Rayons")

    @api.model
    def _alya_default_config(self):
        return self.env.ref("alya_admin.shop3d_config").sudo()

    def write(self, vals):
        result = super().write(vals)
        if "enabled" in vals:
            self._sync_website_menu()
        return result

    def _sync_website_menu(self):
        # Le menu « Visite 3D » est dupliqué pour chaque site : on masque toutes les copies.
        menus = self.env["website.menu"].sudo().search([("url", "=", "/boutique-3d")])
        hidden = [(6, 0, self.env.ref("base.group_system").ids)]
        menus.write({"group_ids": [(5, 0, 0)] if self._alya_default_config().enabled else hidden})

    def action_load_default_mapping(self):
        """Reprend la correspondance d'origine de alya_shop_3d (catégories trouvées par leur nom)."""
        Category = self.env["product.category"].sudo()
        for aisle in self.aisle_ids:
            names = next((item["categories"] for item in AISLES if item["code"] == aisle.code), [])
            aisle.category_ids = [(6, 0, Category.search([("name", "in", names)]).ids)]
        return True


class AlyaShop3DAisle(models.Model):
    _name = "alya.shop3d.aisle"
    _description = "Rayon de la boutique 3D Alya"
    _order = "code"

    config_id = fields.Many2one("alya.shop3d.config", required=True, ondelete="cascade")
    code = fields.Char(string="Rayon", required=True, readonly=True)
    name = fields.Char(string="Nom", required=True, readonly=True)
    category_ids = fields.Many2many(
        "product.category", "alya_shop3d_aisle_category_rel", "aisle_id", "category_id",
        string="Catégories",
    )
    product_count = fields.Integer(string="Produits", compute="_compute_product_count")

    _code_unique = models.Constraint("unique(config_id, code)", "Chaque rayon n'apparaît qu'une fois.")

    @api.depends("category_ids")
    def _compute_product_count(self):
        Product = self.env["product.template"].sudo()
        for aisle in self:
            aisle.product_count = Product.search_count([
                ("categ_id", "in", aisle.category_ids.ids), ("sale_ok", "=", True), ("is_published", "=", True),
            ]) if aisle.category_ids else 0
