"""Create a local PDF via Odoo shell using the same renderer as the Odoo route."""

import os
from pathlib import Path

from odoo.addons.smart_replenishment.report.pdf_generator import build_replenishment_pdf


product_code = os.environ.get("ALYA_PRODUCT_CODE", "ALY-007")
output = Path(os.environ.get(
    "ALYA_PDF_OUTPUT",
    Path.cwd() / "reports" / f"Fiche-reapprovisionnement-{product_code}.pdf",
))
product = env["product.template"].search([("default_code", "=", product_code)], limit=1)
if not product:
    raise RuntimeError(f"Produit {product_code} absent de la base sélectionnée.")

output.parent.mkdir(parents=True, exist_ok=True)
payload = build_replenishment_pdf(product)
output.write_bytes(payload)
print(f"PDF créé : {output} ({len(payload)} octets)")
