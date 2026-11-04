import json
from pathlib import Path

from markupsafe import Markup

from odoo.http import Controller, request, route
from odoo.tools.misc import format_amount


# Rayons du magasin : code, titre, catégories internes rangées dans ce rayon.
AISLES = [
    {"code": "01", "name": "Nettoyants", "categories": ["Nettoyants et toniques"]},
    {"code": "02", "name": "Sérums", "categories": ["Sérums et essences"]},
    {"code": "03", "name": "Crèmes", "categories": ["Hydratants et crèmes"]},
    {"code": "04", "name": "Protection solaire", "categories": ["Solaire"]},
    {"code": "05", "name": "Guide routine", "categories": [], "url": "/guide-routine"},
    {"code": "06", "name": "Analyse de peau IA", "categories": [], "url": "/guide-routine-premium"},
    {"code": "07", "name": "Corps, cheveux et coffrets", "categories": ["Corps et mains", "Cheveux", "Coffrets"]},
]
# Rayon des catégories non prévues ci-dessus
DEFAULT_AISLE = "07"
# Au-delà, le stock est affiché « 10+ » pour ne pas exposer la quantité exacte
STOCK_DISPLAY_CAP = 10
PRODUCT_LIMIT = 300
# Les fichiers statiques sont en cache 7 jours : chaque module ES est versionné (date du fichier)
# dans l'import map, pour qu'une mise à jour soit prise en compte tout de suite.
MODULE_DIR = Path(__file__).resolve().parent.parent
JS_FILES = [
    "static/src/js/alya-main.js", "static/src/js/api.js", "static/src/js/controls.js",
    "static/src/js/scene.js", "static/src/js/shelves.js", "static/src/js/stations.js",
    "static/src/js/store-builder.js",
    "static/src/js/ui.js", "static/lib/three/three.module.min.js",
]


def _import_map():
    imports = {}
    for relative in JS_FILES:
        url = f"/alya_shop_3d/{relative}"
        imports[url] = f"{url}?v={int((MODULE_DIR / relative).stat().st_mtime)}"
    return imports


class AlyaShop3D(Controller):

    @route("/boutique-3d", type="http", auth="public", website=True, sitemap=False)
    def shop_3d(self, **kwargs):
        if not request.website.has_ecommerce_access():
            return request.redirect("/web/login?redirect=/boutique-3d")
        imports = _import_map()
        return request.render("alya_shop_3d.alya_shop_3d_page", {
            "aisles": AISLES,
            "force": kwargs.get("forcer") == "1",
            "import_map": Markup(json.dumps({"imports": imports})),
            "main_url": imports["/alya_shop_3d/static/src/js/alya-main.js"],
        })

    @route("/boutique-3d/products", type="http", auth="public", website=True,
           methods=["GET"], sitemap=False, readonly=True)
    def shop_3d_products(self, **kwargs):
        if not request.website.has_ecommerce_access():
            return request.make_json_response({"error": "access"}, status=403)
        return request.make_json_response({
            "aisles": [{key: value for key, value in aisle.items() if key != "categories"}
                       for aisle in AISLES],
            "products": self._alya_products_payload(),
            "services": self._alya_services_payload(),
        })

    @route("/boutique-3d/panier", type="http", auth="public", website=True,
           methods=["GET"], sitemap=False, readonly=True)
    def shop_3d_cart(self, **kwargs):
        # Lecture seule du panier courant, pour le comptoir et le HUD
        order = request.cart
        website = request.website
        amount = order.amount_total if order else 0.0
        return request.make_json_response({
            "quantity": int(order.cart_quantity) if order else 0,
            "amount_total": amount,
            "amount_label": format_amount(request.env, amount, website.currency_id),
        })

    def _alya_services_payload(self):
        # Prix de l'analyse IA affiché sur la cabine du rayon 06 (le parcours reste /guide-routine-premium)
        service = request.env.ref("alyaskin_ai_advisor.analysis_service_product", raise_if_not_found=False)
        if not service:
            return {}
        service = service.sudo()
        website = request.website
        return {"analysis": {
            "name": service.name,
            "price": service.list_price,
            "price_label": format_amount(request.env, service.list_price, website.currency_id),
        }}

    def _alya_products_payload(self):
        website = request.website
        aisle_by_category = {
            category: aisle["code"] for aisle in AISLES for category in aisle["categories"]
        }
        products = request.env["product.template"].search(
            website.sale_product_domain() + [("alya_analysis_service", "=", False)],
            order="website_sequence asc, id asc",
            limit=PRODUCT_LIMIT,
        )
        prices = products._get_sales_prices(website)
        payload = []
        for product in products:
            variant = product.product_variant_id
            if not variant:
                continue
            stock_variant = variant.sudo()
            if stock_variant.is_storable:
                quantity = max(int(stock_variant.free_qty), 0)
            else:
                quantity = STOCK_DISPLAY_CAP
            price = prices.get(product.id, {}).get("price_reduce", product.list_price)
            category = product.categ_id.name or ""
            payload.append({
                "template_id": product.id,
                "variant_id": variant.id,
                "name": product.name,
                "price": price,
                "price_label": format_amount(request.env, price, website.currency_id),
                "category": category,
                "aisle": aisle_by_category.get(category, DEFAULT_AISLE),
                "image_url": website.image_url(product, "image_256"),
                "in_stock": quantity > 0,
                "quantity": min(quantity, STOCK_DISPLAY_CAP),
                "quantity_label": f"{STOCK_DISPLAY_CAP}+" if quantity >= STOCK_DISPLAY_CAP else str(quantity),
                "url": product.website_url,
                "description": product.description_sale or "",
                "skin_types": product.sudo().alya_skin_type_ids.mapped("name"),
                "concerns": product.sudo().alya_concern_ids.mapped("name"),
                "variant_count": product.product_variant_count,
            })
        return payload
