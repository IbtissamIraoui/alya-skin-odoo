"""Applique les métadonnées de routine Alya (types de peau, étapes, actifs) aux produits importés.

À lancer dans Odoo shell après load_demo_data.py : à l'installation du module, les produits
n'existaient pas encore.
"""

env["alyaskin.ai.settings"].sudo().apply_product_metadata()
env.cr.commit()
count = env["product.template"].search_count([("alya_routine_step", "!=", False)])
print("Métadonnées Alya appliquées : %s produits ont une étape de routine." % count)
