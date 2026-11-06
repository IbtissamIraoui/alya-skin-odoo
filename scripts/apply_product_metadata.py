"""Applique les métadonnées de routine Alya (types de peau, étapes, actifs) aux produits importés.

À lancer dans Odoo shell après load_demo_data.py : à l'installation du module, les produits
n'existaient pas encore.
"""

env["alyaskin.ai.settings"].sudo().apply_product_metadata()
# Avec alya_admin, les rayons de la boutique 3D reprennent les catégories qui viennent d'être importées.
if "alya.shop3d.config" in env:
    env["alya.shop3d.config"]._alya_default_config().action_load_default_mapping()
env.cr.commit()
count = env["product.template"].search_count([("alya_routine_step", "!=", False)])
print("Métadonnées Alya appliquées : %s produits ont une étape de routine." % count)
