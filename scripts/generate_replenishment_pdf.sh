#!/bin/sh
# Read one product from the Alya database and create a local ReportLab PDF.
set -eu

PROJECT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
ODOO_DIR="/Users/safaaouard/odoo19/odoo"
PRODUCT_CODE="${1:-ALY-007}"

cd "$PROJECT_DIR"
ALYA_PRODUCT_CODE="$PRODUCT_CODE" \
  "$ODOO_DIR/.venv/bin/python" "$PROJECT_DIR/scripts/odoo_cli_sandbox.py" shell \
  --config=/dev/null \
  --addons-path="$ODOO_DIR/addons,$ODOO_DIR/odoo/addons,$PROJECT_DIR/custom_addons" \
  --data-dir="$PROJECT_DIR/data/odoo-runtime" \
  --database=alya_skin_dev \
  --db_host=127.0.0.1 --db_port=5432 --db_user=safaaouard \
  --no-http < "$PROJECT_DIR/scripts/generate_replenishment_pdf.py"
