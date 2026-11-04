{
    "name": "Alya Skin - Boutique 3D",
    "summary": "Visite virtuelle de la parapharmacie à la première personne",
    "version": "19.0.1.0.0",
    "category": "Website/eCommerce",
    "author": "Alya Skin - projet universitaire",
    "license": "LGPL-3",
    "depends": [
        "website_sale",
        "stock_notify_website",
        "alyaskin_ai_advisor",
    ],
    "data": [
        "views/alya_shop_3d_templates.xml",
        "data/website_menu.xml",
    ],
    "assets": {
        # Styles de la page 3D ; le JS 3D est chargé en module ES natif sur /boutique-3d seulement.
        "web.assets_frontend": [
            "alya_shop_3d/static/src/scss/alya_shop_3d.scss",
        ],
    },
    "installable": True,
    "application": False,
}
