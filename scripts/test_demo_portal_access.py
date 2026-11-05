"""Verify that the demo portal account can view its paid website order."""

import json
from http.cookiejar import CookieJar
import os
from pathlib import Path
from urllib.request import HTTPCookieProcessor, Request, build_opener

# Racine du projet : ALYA_PROJECT_ROOT, sinon le dossier courant (lancer depuis la racine du dépôt).
ROOT = Path(os.environ.get("ALYA_PROJECT_ROOT") or Path.cwd())
credentials = json.loads((ROOT / "data/demo/DEMO_CREDENTIALS.txt").read_text())
login = "checkout.web@example.invalid"
opener = build_opener(HTTPCookieProcessor(CookieJar()))
auth_request = Request(
    "http://127.0.0.1:8069/web/session/authenticate",
    data=json.dumps({
        "jsonrpc": "2.0",
        "method": "call",
        "params": {
            "db": "alya_skin_dev",
            "login": login,
            "password": credentials[login],
        },
        "id": 1,
    }).encode(),
    headers={"Content-Type": "application/json"},
)
with opener.open(auth_request, timeout=15) as response:
    authenticated = json.load(response)["result"]
if not authenticated or not authenticated.get("uid"):
    raise SystemExit("Échec d'authentification du compte portail Alya.")

with opener.open("http://127.0.0.1:8069/my/orders", timeout=15) as response:
    page = response.read().decode("utf-8", "replace")
    status = response.status
if status != 200 or "S00009" not in page:
    raise SystemExit("Le portail ne montre pas la commande S00009.")
print("Authentification portail réussie; commande S00009 visible sur /my/orders (HTTP 200).")
