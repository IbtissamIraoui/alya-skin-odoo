# Scripts locaux

- `generate_demo_csv.py` régénère les huit CSV fictifs dans `data/demo/`.
- `generate_demo_images.py` crée les 37 illustrations génériques PNG d’origine dans `data/demo/images/` (Pillow dans le virtualenv Odoo).
- `load_demo_data.py` charge catégories, fournisseurs, clients, produits, images, seuils et stocks via les identifiants externes Alya.
- `apply_product_metadata.py` applique les types de peau, étapes de routine et actifs Alya aux produits importés (à lancer après `load_demo_data.py`).
- `prepare_demo_scenario.py` ajoute les taxes de simulation, tarifs et ventes/livraisons reproductibles.
- `prepare_demo_lot_expiry.py` reclassifie le stock d’ALY-007 sous un lot à expiration sans variation nette de quantité.
- `setup_demo_users.py` crée les deux comptes internes par rôle et le compte portail du checkout. Il protège les mots de passe dans `data/demo/DEMO_CREDENTIALS.txt`, fichier ignoré par Git, mode `0600`.
- `test_demo_website_checkout.py` exécute un panier anonyme et un paiement fictif via HTTP; chaque exécution crée une commande de test.
- `complete_demo_website_order.py` finalise par le post-traitement standard la transaction demo réussie de la dernière commande web en brouillon. Exécuter uniquement dans `alya_skin_dev`.
- `test_demo_portal_access.py` authentifie le client fictif et vérifie que sa commande apparaît dans `/my/orders`.
- `import_product_photos.py` importe les vraies photos validées de `design/product_photos_candidates/` (carré 1024×1024, sauvegarde des anciennes images dans `design/backup_images/`, relance sans doublon). Dry-run par défaut ; `ALYA_APPLY=1` pour écrire. À lancer via `odoo shell` comme les autres scripts. À relancer après `load_demo_data.py`, qui remet les illustrations.
- `odoo_cli_sandbox.py` lance une commande Odoo 19 en contournant uniquement le refus d’énumération des processus rencontré à l’arrêt dans l’environnement Codex. Il ne modifie aucun fichier Odoo. Utiliser `--workers=0`. Dans un Terminal macOS normal, le lancement direct avec `odoo-bin` reste préférable.
- `generate_replenishment_pdf.sh [RÉFÉRENCE]` exécute le générateur ReportLab via l’ORM de `alya_skin_dev`; sans argument, il produit la fiche ALY-007 dans `reports/`. Cela fournit un PDF local de démonstration, distinct de l’action QWeb-PDF Odoo qui reste dépendante de wkhtmltopdf.
- `test_ai_real.py` teste l'analyse de peau IA réelle sur les photos de `design/test_photos/` (voir `docs/IA_ANALYSE_REELLE.md`).

Les scripts Odoo shell lisent les fichiers du projet depuis `ALYA_PROJECT_ROOT`, ou à défaut depuis le dossier courant : lancez-les depuis la racine du dépôt. L'ordre d'installation complet est dans le `README.md` à la racine.
