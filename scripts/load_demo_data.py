"""Import the fictional Alya Skin catalogue into the dedicated development database.

Run only with Odoo shell connected to alya_skin_dev. It never touches tp_odoo.
"""

import csv
import base64
import os
from pathlib import Path

from odoo import _

# Racine du projet : ALYA_PROJECT_ROOT, sinon le dossier courant (lancer depuis la racine du dépôt).
ROOT = Path(os.environ.get("ALYA_PROJECT_ROOT") or Path.cwd())
DATA = ROOT / "data" / "demo"
XMLID_MODULE = "alyaskin_demo"


def rows(filename):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def ensure_xmlid(model_name, external_id, values):
    ModelData = env["ir.model.data"].sudo()
    xmlid = ModelData.search([
        ("module", "=", XMLID_MODULE),
        ("name", "=", external_id),
    ], limit=1)
    if xmlid:
        record = env[model_name].sudo().browse(xmlid.res_id).exists()
        if record:
            record.write(values)
            return record
        xmlid.unlink()
    record = env[model_name].sudo().create(values)
    ModelData.create({
        "module": XMLID_MODULE,
        "name": external_id,
        "model": model_name,
        "res_id": record.id,
        "noupdate": True,
    })
    return record


company = env.company
morocco = env["res.country"].search([("code", "=", "MA")], limit=1)
mad = env["res.currency"].with_context(active_test=False).search([("name", "=", "MAD")], limit=1)
if not morocco or not mad:
    raise RuntimeError("Le pays Maroc et la devise MAD doivent exister dans les données de base.")

if not mad.active:
    mad.active = True

company.write({
    "name": "Alya Skin",
    "country_id": morocco.id,
    "currency_id": mad.id,
})

category_ids = {}
for row in rows("categories.csv"):
    category = ensure_xmlid("product.category", row["id"], {"name": row["name"]})
    category_ids[row["id"]] = category.id

origin_tags = {}
for origin in ["Corée", "Japon", "France", "Europe", "États-Unis", "Maroc"]:
    tag = ensure_xmlid("product.tag", "origin_" + str(len(origin_tags) + 1), {"name": origin})
    origin_tags[origin] = tag.id

supplier_ids = {}
for row in rows("suppliers.csv"):
    country = env["res.country"].search([("code", "=", row["country_code"])], limit=1)
    supplier = ensure_xmlid("res.partner", row["id"], {
        "name": row["name"],
        "is_company": True,
        "supplier_rank": 1,
        "customer_rank": 0,
        "city": row["city"],
        "country_id": country.id if country else morocco.id,
        "email": row["email"],
    })
    supplier_ids[row["id"]] = supplier.id

customer_ids = {}
for row in rows("customers.csv"):
    is_company = row["customer_type"] == "professionnel"
    customer = ensure_xmlid("res.partner", row["id"], {
        "name": row["name"],
        "is_company": is_company,
        "customer_rank": 1,
        "supplier_rank": 0,
        "city": row["city"],
        "country_id": morocco.id,
        "email": row["email"],
    })
    customer_ids[row["id"]] = customer.id

product_ids = {}
image_paths = {row["product_id"]: row["image_path"] for row in rows("product_images.csv")}
for row in rows("products.csv"):
    image_path = DATA / image_paths[row["id"]]
    product = ensure_xmlid("product.template", row["id"], {
        "name": row["name"],
        "default_code": row["default_code"],
        "type": row["type"],
        "is_storable": row["is_storable"] == "1",
        "list_price": float(row["list_price"]),
        "standard_price": float(row["standard_price"]),
        "barcode": row["barcode"],
        "categ_id": category_ids[row["categ_id"]],
        "sale_ok": row["sale_ok"] == "1",
        "purchase_ok": row["purchase_ok"] == "1",
        "is_published": row["is_published"] == "1",
        "product_tag_ids": [(6, 0, [origin_tags[row["origin"]]])],
        "image_1920": base64.b64encode(image_path.read_bytes()),
    })
    product_ids[row["id"]] = product.id

for row in rows("replenishment_settings.csv"):
    product = env["product.template"].sudo().search([
        ("default_code", "=", row["default_code"]),
    ], limit=1)
    if not product:
        raise RuntimeError(f"Produit absent pour le seuil: {row['default_code']}")
    product.sr_manual_threshold = float(row["manual_threshold"])

for row in rows("product_suppliers.csv"):
    ensure_xmlid("product.supplierinfo", row["id"], {
        "product_tmpl_id": product_ids[row["product_id"]],
        "partner_id": supplier_ids[row["supplier_id"]],
        "min_qty": float(row["min_qty"]),
        "price": float(row["price"]),
        "delay": int(row["delay"]),
        "company_id": company.id,
    })

warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
if not warehouse or not warehouse.lot_stock_id:
    raise RuntimeError("Aucun emplacement de stock interne n'est disponible pour Alya Skin.")

Quant = env["stock.quant"].with_company(company).with_context(inventory_mode=True)
quants_to_apply = env["stock.quant"]
for row in rows("initial_stock.csv"):
    product_id = next(
        product_id
        for product_id, template_id in product_ids.items()
        if env["product.template"].browse(template_id).default_code == row["default_code"]
    )
    product = env["product.template"].browse(product_ids[product_id]).product_variant_id
    quant = Quant.search([
        ("product_id", "=", product.id),
        ("location_id", "=", warehouse.lot_stock_id.id),
        ("lot_id", "=", False),
        ("package_id", "=", False),
        ("owner_id", "=", False),
    ], limit=1)
    values = {
        "product_id": product.id,
        "location_id": warehouse.lot_stock_id.id,
        "inventory_quantity": float(row["initial_quantity"]),
    }
    if quant:
        # Un réimport de la fiche catalogue ne doit pas écraser le stock évolué par
        # les ventes/réceptions; l'inventaire initial ne s'applique qu'à la première création.
        continue
    quant = Quant.create(values)
    quants_to_apply |= quant
if quants_to_apply:
    quants_to_apply.action_apply_inventory()

# Le shell Odoo annule les écritures non validées à la fermeture; valider explicitement la démo.
env.cr.commit()

print(
    "Import Alya Skin terminé : "
    f"{len(category_ids)} catégories, {len(supplier_ids)} fournisseurs, "
    f"{len(customer_ids)} clients et {len(product_ids)} produits; "
    f"{len(rows('product_suppliers.csv'))} références fournisseurs."
)
