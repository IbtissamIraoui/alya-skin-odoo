{
    "name": "Alya Skin - Alerte retour en stock",
    "summary": "Permet aux visiteurs de demander une notification de disponibilité",
    "version": "19.0.1.5.0",
    "category": "Website/eCommerce",
    "author": "Alya Skin - projet universitaire",
    "license": "LGPL-3",
    "depends": [
        "website_sale",
        "stock",
        "mail",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/stock_notify_views.xml",
        "views/product_notify_templates.xml",
        "views/website_homepage.xml",
        "views/routine_guide_templates.xml",
        "views/dermiq_settings.xml",
        "data/cron.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "stock_notify_website/static/src/css/alyaskin.css",
            "stock_notify_website/static/src/js/routine_guide.js",
        ],
    },
    "installable": True,
    "application": True,
}
