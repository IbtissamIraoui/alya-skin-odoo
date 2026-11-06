{
    "name": "Alya Skin - Administration",
    "summary": "Back-office Alya : tableau de bord, analyses IA, boutique 3D, alertes et réapprovisionnement",
    "version": "19.0.1.0.0",
    "category": "Website/eCommerce",
    "author": "Alya Skin - projet universitaire",
    "license": "LGPL-3",
    "depends": [
        "stock_notify_website",
        "smart_replenishment",
        "alyaskin_ai_advisor",
        "alya_shop_3d",
    ],
    "data": [
        "security/alya_admin_security.xml",
        "security/ir.model.access.csv",
        "data/alya_admin_data.xml",
        "views/dashboard_views.xml",
        "views/ai_views.xml",
        "views/shop3d_views.xml",
        "views/stock_notify_views.xml",
        "views/replenishment_views.xml",
        "views/website_templates.xml",
        "views/menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "alya_admin/static/src/scss/alya_admin.scss",
        ],
    },
    "post_init_hook": "post_init_hook",
    "installable": True,
    "application": True,
}
