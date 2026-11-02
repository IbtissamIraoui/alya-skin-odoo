"""Active un paiement simulé Odoo et une livraison gratuite dans la base Alya."""

if env.company.name != "Alya Skin":
    raise RuntimeError("Base active incorrecte; scénario arrêté.")

# payment_demo ne traite aucun paiement réel : il reste impérativement en mode test.
provider = env.ref("payment.payment_provider_demo")
provider.write({
    "state": "test",
    "is_published": True,
    "company_id": env.company.id,
})

# Le transporteur standard de démonstration est gratuit et publié pour la boutique.
carrier = env["delivery.carrier"].search([("name", "=", "Livraison standard")], limit=1)
if not carrier:
    raise RuntimeError("Le transporteur standard de livraison n'est pas disponible.")
carrier.write({
    "active": True,
    "fixed_price": 0,
    "website_published": True,
})

env.cr.commit()
print(f"Checkout démo configuré pour Alya : paiement {provider.code}/{provider.state}; "
      f"livraison {carrier.name} à {carrier.fixed_price} MAD.")
