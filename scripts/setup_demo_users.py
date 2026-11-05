"""Create the two project users and the eCommerce portal test user on Alya only."""

import json
import secrets
import os
from pathlib import Path

from odoo import Command

# Racine du projet : ALYA_PROJECT_ROOT, sinon le dossier courant (lancer depuis la racine du dépôt).
ROOT = Path(os.environ.get("ALYA_PROJECT_ROOT") or Path.cwd())
CREDENTIALS = ROOT / "data" / "demo" / "DEMO_CREDENTIALS.txt"
if env.company.name != "Alya Skin":
    raise RuntimeError("Refus de créer les comptes hors de la base Alya Skin.")

saved = json.loads(CREDENTIALS.read_text()) if CREDENTIALS.exists() else {}
company = env.company
Group = env.ref
roles = [
    {
        "name": "Saffa Ouard - Logistique Alya",
        "login": "saffa.ouard@example.invalid",
        "groups": [
            "base.group_user",
            "stock.group_stock_manager",
            "stock.group_production_lot",
            "purchase.group_purchase_user",
        ],
    },
    {
        "name": "Ibtissam Iraoui - Commerce Alya",
        "login": "ibtissam.iraoui@example.invalid",
        "groups": [
            "base.group_user",
            "sales_team.group_sale_salesman_all_leads",
            "crm.group_use_lead",
            "account.group_account_invoice",
            "website.group_website_designer",
        ],
    },
]

portal_order = env["sale.order"].search([("name", "=", "S00009")], limit=1)
if portal_order and portal_order.state == "sale":
    roles.append({
        "name": "Client web de démonstration Alya",
        "login": portal_order.partner_id.email,
        "partner_id": portal_order.partner_id.id,
        "groups": ["base.group_portal"],
    })

credentials = dict(saved)
Users = env["res.users"].sudo()
for role in roles:
    groups = [Group(xmlid).id for xmlid in role["groups"]]
    user = Users.search([("login", "=", role["login"])], limit=1)
    values = {
        "name": role["name"],
        "login": role["login"],
        "email": role["login"],
        "company_id": company.id,
        "company_ids": [Command.set([company.id])],
        "group_ids": [Command.set(groups)],
    }
    if role.get("partner_id"):
        values["partner_id"] = role["partner_id"]
    if not user:
        password = secrets.token_urlsafe(18)
        values["password"] = password
        user = Users.create(values)
        credentials[role["login"]] = password
    else:
        # Do not reset passwords on re-run; only reconcile names, company and access groups.
        user.write(values)

env.cr.commit()
CREDENTIALS.write_text(json.dumps(credentials, indent=2, ensure_ascii=False) + "\n")
CREDENTIALS.chmod(0o600)
print("Comptes Alya créés/mis à jour :")
for role in roles:
    print(f"- {role['name']} ({role['login']})")
print(f"Identifiants de démonstration enregistrés en local avec droits 0600 : {CREDENTIALS}")
