# Guide d’installation et de démarrage Mac — Alya Skin / Odoo 19

## 1. Environnement actuellement validé

- Mac Apple Silicon, macOS 15.8.1.
- Sources Odoo 19 déjà installées : `/Users/safaaouard/odoo19/odoo` (branche 19.0).
- Python Odoo : `/Users/safaaouard/odoo19/odoo/.venv/bin/python`, Python 3.12.15.
- PostgreSQL 15.19 répond à `127.0.0.1:5432`; Odoo 19 exige PostgreSQL 13+.
- Base projet : `alya_skin_dev`, société fictive Alya Skin. `tp_odoo` est une base préexistante et ne doit jamais être choisie pour ce projet.
- Modules personnalisés : `/Users/safaaouard/Desktop/alya-skin-odoo/custom_addons`.

## 2. Démarrer l’instance locale

Depuis Terminal, commencer par vérifier si le port est libre :

```sh
curl --max-time 2 -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8069/web/login
```

Si la commande indique qu’un serveur répond déjà, réutiliser cette instance. Si la connexion est refusée, démarrer une seule instance :

```sh
cd /Users/safaaouard/Desktop/alya-skin-odoo
/Users/safaaouard/odoo19/odoo/.venv/bin/python scripts/odoo_cli_sandbox.py server \
  --config=/dev/null \
  --addons-path=/Users/safaaouard/odoo19/odoo/addons,/Users/safaaouard/odoo19/odoo/odoo/addons,/Users/safaaouard/Desktop/alya-skin-odoo/custom_addons \
  --data-dir=/Users/safaaouard/Desktop/alya-skin-odoo/data/odoo-runtime \
  --database=alya_skin_dev --no-database-list \
  --http-interface=127.0.0.1 --http-port=8069 --workers=0
```

Ouvrir `http://127.0.0.1:8069/web/login`. Arrêter avec Ctrl+C dans le terminal de lancement. `scripts/odoo_cli_sandbox.py` est un utilitaire local pour une restriction `psutil` du bac à sable; conserver `--workers=0`. Ne pas utiliser de configuration globale, Docker, VM ou le virtualenv temporaire du premier cadrage Odoo 20.

## 3. Vérifier et mettre à jour les modules

Avant d’exécuter les commandes de test ou d’administration, le serveur doit être arrêté. Garder la base explicitement spécifiée :

```sh
cd /Users/safaaouard/Desktop/alya-skin-odoo
/Users/safaaouard/odoo19/odoo/.venv/bin/python scripts/odoo_cli_sandbox.py server \
  --config=/dev/null \
  --addons-path=/Users/safaaouard/odoo19/odoo/addons,/Users/safaaouard/odoo19/odoo/odoo/addons,/Users/safaaouard/Desktop/alya-skin-odoo/custom_addons \
  --data-dir=/Users/safaaouard/Desktop/alya-skin-odoo/data/odoo-runtime \
  --database=alya_skin_dev --http-interface=127.0.0.1 --workers=0 \
  --stop-after-init --update=smart_replenishment,stock_notify_website \
  --test-enable --test-tags=/smart_replenishment,/stock_notify_website --without-demo
```

Le dernier test observé le 28 octobre 2026 exécute 12 tests : 0 échec et 0 erreur. Le journal `data/odoo-runtime/pdf-route-tests.log` inclut la mise à jour des modules et le résultat de route HTTP 200. Les tests smart sont exécutés au tag `post_install` après chargement de `website_sale`; les exécutions antérieures sont conservées dans le même dossier.

## 4. Import des données fictives

Les huit fichiers CSV sont sous `data/demo/`; `scripts/generate_demo_csv.py` les régénère. `scripts/generate_demo_images.py` fabrique les 37 illustrations génériques PNG dans `data/demo/images/`. `scripts/load_demo_data.py` et `scripts/prepare_demo_scenario.py` sont des scripts Odoo shell à utiliser exclusivement sur `alya_skin_dev`; ils créent/importent des données et valident explicitement la transaction.

La base actuelle contient 37 produits Alya, 5 fournisseurs, 20 clients, 7 catégories, 53 références fournisseur et 6 ventes/livraisons de démonstration portant sur 33 références. Le jeu est fictif. Le taux Alya à 20 % est balisé « simulation » selon le cahier de démonstration et ne remplace pas les taxes de la localisation marocaine.

## 5. Sauvegarde existante

L’export custom format le plus récent est `data/backups/alya_skin_dev-20261028-1415.dump` et `data/backups/alya_skin_dev-filestore-20261028-1415.tar.gz`; `pg_restore --list` et restauration de contrôle réussis dans `alya_skin_restore_check_20261028`. La copie de contrôle est conservée. Les deux exports antérieurs sont également conservés. Une sauvegarde cohérente inclut le dump PostgreSQL et le filestore, car les images sont stockées comme pièces jointes externes. Pour refaire la paire :

```sh
pg_dump --host=127.0.0.1 --port=5432 --username=safaaouard \
  --format=custom --no-owner \
  --file=data/backups/alya_skin_dev-$(date +%Y%m%d-%H%M).dump alya_skin_dev
# Remplacer HORODATAGE par le même YYYYMMDD-HHMM que le dump.
tar -czf data/backups/alya_skin_dev-filestore-HORODATAGE.tar.gz \
  -C data/odoo-runtime/filestore alya_skin_dev
```

Avant toute restauration, vérifier la base cible et restaurer uniquement dans une base temporaire distincte. Ne jamais restaurer par-dessus `tp_odoo`.

## 6. Limites et composants non installés

- `wkhtmltopdf` n’est pas trouvé dans le PATH; Odoo 19 s’appuie sur cet exécutable pour imprimer ses rapports QWeb en PDF. La page officielle amont répertorie une installation macOS 64 bits, sans binaire Apple Silicon distinct; le dépôt de packaging amont est archivé depuis 2023. La compatibilité native Apple Silicon n’est donc pas confirmée. Aucun installateur n’a été lancé; il faut choisir une voie compatible avant d’installer un composant système. Références : [documentation Odoo sur les rapports QWeb](https://www.odoo.com/documentation/19.0/fr/developer/howtos/backend.html), [téléchargements wkhtmltopdf](https://wkhtmltopdf.org/downloads), [dépôt de packaging archivé](https://github.com/wkhtmltopdf/packaging).
- `rtlcss` n’a pas été trouvé; le site est en français gauche-à-droite et ce composant RTL n’est pas requis pour cette démonstration.
- SMTP n’est ni configuré ni vérifié. Le scénario crée un message en file `outgoing`; cela ne signifie pas qu’il a été livré.
- Le serveur ne doit pas tourner sur un port déjà occupé. Les commandes CLI doivent toujours inclure `--database=alya_skin_dev` et `--workers=0`.

### Démonstration du paiement web

Le module standard `payment_demo` peut être installé dans la base de démonstration pour tester le paiement sans débit réel. Le transport gratuit est également une configuration de démonstration. Ils ne sont pas des modules personnalisés supplémentaires. Le modèle standard d’e-mail de commande produit une pièce jointe PDF. Le checkout S00009 a été confirmé en différant le courriel dans la base Alya; son compte portail a ensuite montré la commande. Le PDF QWeb natif reste non validé sans `wkhtmltopdf`; une fiche produit ReportLab via le bouton du module Alya a été testée en HTTP 200.


## Données de démonstration et comptes

Après les CSV et illustrations, importer avec Odoo shell comme indiqué dans `scripts/README.md`. `scripts/prepare_demo_lot_expiry.py` crée une trace d’expiration sur ALY-007. `scripts/setup_demo_users.py` met en place les rôles; les secrets de comptes restent dans `data/demo/DEMO_CREDENTIALS.txt`, mode `0600`, non versionné. Le compte de portail a été testé avec `/my/orders`.

### Commande de restauration de contrôle reproductible

Ces commandes créent une nouvelle base avec un nom unique; elles ne suppriment ni ne remplacent aucune base. Choisir un autre suffixe si le nom est déjà utilisé.

```sh
createdb alya_skin_restore_check_YYYYMMDD
pg_restore --no-owner --dbname=alya_skin_restore_check_YYYYMMDD \
  data/backups/alya_skin_dev-20261028-1415.dump
mkdir -p /private/tmp/alya-filestore-restore
tar -xzf data/backups/alya_skin_dev-filestore-20261028-1415.tar.gz \
  -C /private/tmp/alya-filestore-restore
mkdir -p data/odoo-runtime/filestore/alya_skin_restore_check_YYYYMMDD
cp -R /private/tmp/alya-filestore-restore/alya_skin_dev/. \
  data/odoo-runtime/filestore/alya_skin_restore_check_YYYYMMDD/
```

Ouvrir ensuite cette base de contrôle avec les arguments Odoo du guide, en remplaçant `--database` par son nom, puis lire quelques fiches produits et images. La restauration déjà exécutée le 28 octobre utilise `alya_skin_restore_check_20261028`; elle a retrouvé 37 produits illustrés, 37 lignes ABC, le lot ALY-007, trois comptes et la vente S00009 payée. La copie reste conservée conformément à la consigne de ne rien supprimer.
