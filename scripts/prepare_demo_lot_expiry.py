"""Create one idempotent, fictional expiry-date example without changing total stock."""

from datetime import timedelta

from odoo import fields

company = env.company
if company.name != "Alya Skin":
    raise RuntimeError("Cette démonstration doit être exécutée sur la base Alya Skin.")

product = env["product.template"].search([("default_code", "=", "ALY-007")], limit=1)
if not product or not product.is_storable:
    raise RuntimeError("Le produit stockable ALY-007 est introuvable.")
warehouse = env["stock.warehouse"].search([("company_id", "=", company.id)], limit=1)
location = warehouse.lot_stock_id
if not location:
    raise RuntimeError("L'emplacement de stock interne Alya est introuvable.")

lot_name = "DEMO-ALY-007-LOT-001"
Lot = env["stock.lot"].sudo()
lot = Lot.search([
    ("name", "=", lot_name),
    ("product_id", "=", product.product_variant_id.id),
    ("company_id", "=", company.id),
], limit=1)
Quant = env["stock.quant"].with_company(company).with_context(inventory_mode=True)

if product.tracking == "none":
    source_quants = Quant.search([
        ("product_id", "=", product.product_variant_id.id),
        ("location_id", "=", location.id),
        ("lot_id", "=", False),
        ("package_id", "=", False),
        ("owner_id", "=", False),
    ])
    stock_to_reclassify = sum(source_quants.mapped("quantity"))
    if any(quant.reserved_quantity for quant in source_quants):
        raise RuntimeError("Le stock source est réservé; la reclassification est annulée.")
    for quant in source_quants:
        if quant.quantity:
            quant.inventory_quantity = 0
            quant.action_apply_inventory()
    product.write({
        "tracking": "lot",
        "use_expiration_date": True,
        "expiration_time": 365,
        "use_time": 30,
        "removal_time": 60,
        "alert_time": 90,
    })
else:
    stock_to_reclassify = 0

if not lot:
    lot = Lot.create({
        "name": lot_name,
        "product_id": product.product_variant_id.id,
        "company_id": company.id,
        "expiration_date": fields.Datetime.now() + timedelta(days=365),
    })

lot_quants = Quant.search([
    ("product_id", "=", product.product_variant_id.id),
    ("location_id", "=", location.id),
    ("lot_id", "=", lot.id),
    ("package_id", "=", False),
    ("owner_id", "=", False),
], limit=1)
if stock_to_reclassify and not lot_quants:
    lot_quants = Quant.create({
        "product_id": product.product_variant_id.id,
        "location_id": location.id,
        "lot_id": lot.id,
        "inventory_quantity": stock_to_reclassify,
    })
    lot_quants.action_apply_inventory()

env.cr.commit()
print(
    f"Lot {lot.name}; produit {product.default_code}; "
    f"quantité interne={product.product_variant_id.qty_available}; "
    f"expiration={lot.expiration_date}; retrait={lot.removal_date}; "
    f"alerte={lot.alert_date}"
)
