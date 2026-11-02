"""Exécute un checkout web HTTP fictif avec le fournisseur Odoo Demo (aucun débit réel)."""

import json
import re
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener

BASE = "http://127.0.0.1:8069"
PRODUCT_TEMPLATE_ID = 8  # ALY-001, IDs vérifiés dans alya_skin_dev.
PRODUCT_VARIANT_ID = 8


class PageData(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs = {}
        self.selected = {}
        self.payment_form = {}
        self.payment_options = []
        self._select = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name"):
            self.inputs.setdefault(attrs["name"], attrs.get("value", ""))
            if attrs.get("name") == "o_payment_radio":
                self.payment_options.append(attrs)
        if tag == "select" and attrs.get("name"):
            self._select = attrs["name"]
        if tag == "option" and self._select:
            if self._select == "country_id" and attrs.get("code") == "MA":
                self.selected[self._select] = attrs.get("value", "")
            elif "selected" in attrs:
                self.selected[self._select] = attrs.get("value", "")
        if tag == "form" and attrs.get("id") == "o_payment_form":
            self.payment_form = attrs

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


def read(opener, url):
    response = opener.open(url, timeout=20)
    return response.status, response.url, response.read().decode("utf-8", "replace")


def jsonrpc(opener, route, params):
    payload = json.dumps({"jsonrpc": "2.0", "method": "call", "params": params, "id": 1}).encode()
    request = Request(BASE + route, data=payload, headers={"Content-Type": "application/json"})
    response = opener.open(request, timeout=20)
    body = json.loads(response.read().decode())
    if body.get("error"):
        raise RuntimeError(f"Erreur JSON-RPC sur {route}: {body['error']}")
    return body.get("result")


opener = build_opener(HTTPCookieProcessor())
status, _, _ = read(opener, BASE + "/shop")
if status != 200:
    raise RuntimeError(f"Boutique inaccessible, HTTP {status}.")

cart = jsonrpc(opener, "/shop/cart/add", {
    "product_template_id": PRODUCT_TEMPLATE_ID,
    "product_id": PRODUCT_VARIANT_ID,
    "quantity": 1,
})
if cart.get("quantity") != 1:
    raise RuntimeError(f"Produit non ajouté au panier: {cart}")

status, checkout_url, checkout = read(opener, BASE + "/shop/checkout")
if status != 200:
    raise RuntimeError(f"Étape checkout inaccessible, HTTP {status}.")
if "/shop/address" in checkout_url:
    address_url, address_html = checkout_url, checkout
else:
    status, address_url, address_html = read(opener, BASE + "/shop/address")
parser = PageData(); parser.feed(address_html)
country_id = parser.selected.get("country_id")
form = dict(parser.inputs)
form.update({
    "name": "Client Web Alya - Démo",
    "email": "checkout.web@example.invalid",
    "phone": "0600000000",
    "street": "Adresse fictive de démonstration",
    "city": "Fès",
    "zip": "30000",
    "country_id": country_id or "",
    "required_fields": "name,email",
    "address_type": form.get("address_type", "billing"),
    "use_delivery_as_billing": "true",
})
submit = Request(BASE + "/shop/address/submit", data=urlencode(form).encode(),
                 headers={"Content-Type": "application/x-www-form-urlencoded"})
feedback = json.loads(opener.open(submit, timeout=20).read().decode())
if feedback.get("invalid_fields"):
    raise RuntimeError(f"Adresse de démonstration refusée: {feedback}")

# Choisit la livraison gratuite du checkout Alya, quel que soit le saut d'étape configuré.
methods_html = jsonrpc(opener, "/shop/delivery_methods", {})
carrier = re.search(r'data-dm-id="(\d+)"', methods_html)
if carrier:
    jsonrpc(opener, "/shop/set_delivery_method", {"dm_id": carrier.group(1)})

next_url = urljoin(BASE, feedback.get("redirectUrl", "/shop/checkout?try_skip_step=true"))
status, page_url, page_html = read(opener, next_url)

if "/shop/delivery" in page_url or "delivery_form" in page_html:
    methods_html = jsonrpc(opener, "/shop/delivery_methods", {})
    carrier = re.search(r'data-dm-id="(\d+)"', methods_html)
    if carrier:
        jsonrpc(opener, "/shop/set_delivery_method", {"dm_id": carrier.group(1)})
    status, page_url, page_html = read(opener, BASE + "/shop/checkout?try_skip_step=true")

if "/shop/payment" not in page_url:
    status, page_url, page_html = read(opener, BASE + "/shop/payment")
parser = PageData(); parser.feed(page_html)
payment_form = parser.payment_form
if not payment_form or not parser.payment_options:
    raise RuntimeError(f"Aucun moyen de paiement de test sur {page_url}; vérifiez livraison et publication du fournisseur.")

option = next((item for item in parser.payment_options if item.get("data-provider-code") == "demo"), None)
if not option:
    raise RuntimeError("Le fournisseur fictif Odoo Demo n'est pas présenté à la boutique.")
route = payment_form.get("data-transaction-route")
order_match = re.search(r"/(\d+)$", route or "")
if not order_match:
    raise RuntimeError(f"Route de transaction de panier introuvable: {route}")
order_id = int(order_match.group(1))

processing = jsonrpc(opener, route, {
    "provider_id": int(option["data-provider-id"]),
    "payment_method_id": int(option["data-payment-option-id"]),
    "token_id": None,
    "amount": float(payment_form["data-amount"]),
    "flow": "direct",
    "tokenization_requested": False,
    "landing_route": payment_form.get("data-landing-route", "/shop/payment/validate"),
    "is_validation": False,
    "access_token": payment_form["data-access-token"],
})
jsonrpc(opener, "/payment/demo/simulate_payment", {
    "reference": processing["reference"],
    "payment_details": "TEST-ALYA-AUCUN-DEBIT",
    "simulated_state": "done",
})
status, final_url, _ = read(opener, BASE + "/payment/status")
print(f"Checkout eCommerce HTTP réussi : produit ALY-001, commande web id={order_id}, "
      f"fournisseur demo/test, transaction {processing['reference']} simulée en done, "
      f"page finale HTTP {status} ({final_url}). Aucun débit réel.")
