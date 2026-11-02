from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    sr_analysis_days = fields.Integer(
        string="Période d'analyse des ventes (jours)",
        default=60,
        config_parameter="smart_replenishment.analysis_days",
    )
    sr_safety_days = fields.Float(
        string="Stock de sécurité (jours)",
        default=3.0,
        config_parameter="smart_replenishment.safety_days",
    )
    sr_target_days = fields.Float(
        string="Couverture cible (jours)",
        default=30.0,
        config_parameter="smart_replenishment.target_days",
    )
    sr_weight_punctuality = fields.Float(
        string="Poids de la ponctualité",
        default=0.5,
        config_parameter="smart_replenishment.weight_punctuality",
    )
    sr_weight_quantity = fields.Float(
        string="Poids de la conformité des quantités",
        default=0.3,
        config_parameter="smart_replenishment.weight_quantity",
    )
    sr_weight_price = fields.Float(
        string="Poids de la stabilité des prix",
        default=0.2,
        config_parameter="smart_replenishment.weight_price",
    )
    sr_auto_rfq = fields.Boolean(
        string="Créer automatiquement les demandes de prix pour les produits critiques",
        default=False,
        config_parameter="smart_replenishment.auto_rfq",
    )
