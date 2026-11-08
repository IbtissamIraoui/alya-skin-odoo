from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    alya_analysis_service = fields.Boolean(string="Service d’analyse Alya", copy=False)
    alya_skin_type_ids = fields.Many2many(
        "alyaskin.skin.profile", "alya_product_skin_profile_rel", "product_id", "profile_id",
        string="Types de peau indicatifs",
    )
    alya_concern_ids = fields.Many2many(
        "alyaskin.skin.concern", "alya_product_skin_concern_rel", "product_id", "concern_id",
        string="Préoccupations cosmétiques indicatives",
    )
    alya_active_ids = fields.Many2many(
        "alyaskin.skin.active", "alya_product_skin_active_rel", "product_id", "active_id",
        string="Actifs documentés",
    )
    alya_routine_step = fields.Selection([
        ("remove", "Démaquiller"), ("cleanse", "Nettoyer"), ("serum", "Sérum"), ("hydrate", "Hydrater"),
        ("spf", "Protection solaire"), ("other", "Autre"),
    ], string="Étape de routine", index=True)
    alya_use_morning = fields.Boolean(string="Utilisable le matin")
    alya_use_evening = fields.Boolean(string="Utilisable le soir")
    alya_inci_actives = fields.Char(string="Actifs INCI documentés / à confirmer")
    alya_sensitive_avoid = fields.Boolean(string="À éviter pour une peau sensible")
    alya_metadata_demo_only = fields.Boolean(string="Métadonnées de démonstration", default=False)
    alya_catalog_placeholder = fields.Boolean(
        string="Produit générique de démonstration",
        help="Référence générique « Alya Skin … de démonstration » : la routine ne la propose "
             "que si aucun produit de marque ne convient à l’étape.",
    )



class ProductProduct(models.Model):
    _inherit = "product.product"

    def _is_add_to_cart_allowed(self):
        # Analyse retirée de la vente si l'IA n'est pas prête (clé absente, démo en production…).
        if self.product_tmpl_id.alya_analysis_service and not self.env["alyaskin.ai.service"].sudo().ai_status()["sellable"]:
            return False
        return super()._is_add_to_cart_allowed()
