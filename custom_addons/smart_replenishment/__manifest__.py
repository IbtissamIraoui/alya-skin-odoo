{
    "name": "Alya Skin - Réapprovisionnement intelligent",
    "summary": "Analyse de la demande, alertes de stock et demandes de prix",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "author": "Alya Skin - projet universitaire",
    "license": "LGPL-3",
    "depends": [
        "stock",
        "purchase",
        "purchase_stock",
        "sale_management",
        "mail",
    ],
    "data": [
        "security/ir.model.access.csv",
        "wizard/rfq_wizard_views.xml",
        "views/replenishment_views.xml",
        "views/res_partner_views.xml",
        "views/settings_views.xml",
        "data/cron.xml",
        "report/replenishment_report.xml",
        "report/replenishment_report_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "smart_replenishment/static/src/scss/replenishment_backend.scss",
        ],
    },
    "installable": True,
    "application": True,
}
