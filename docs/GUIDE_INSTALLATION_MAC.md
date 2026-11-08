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

- `wkhtmltopdf` n’est pas installé : les factures, devis et bons de livraison Odoo ne s’impriment pas en PDF (« Wkhtmltopdf est introuvable »). La solution proposée est décrite à la section 8 ; rien n’a été installé. Le rapport PDF de l’analyse premium et la fiche de réapprovisionnement n’en dépendent pas (ReportLab).
- `rtlcss` n’a pas été trouvé; le site est en français gauche-à-droite et ce composant RTL n’est pas requis pour cette démonstration.
- Aucun serveur SMTP réel n’est configuré. Sans serveur, les alertes de retour en stock finissent en « Échec de l’envoi ». Pour la démonstration, utiliser le serveur de capture local décrit à la section 7 : il reçoit les e-mails sans jamais les envoyer.
- Le serveur ne doit pas tourner sur un port déjà occupé. Les commandes CLI doivent toujours inclure `--database=alya_skin_dev` et `--workers=0`.

## 7. E-mails en démonstration : serveur SMTP de capture local

Pour montrer un e-mail reçu (alerte de retour en stock, confirmation de commande) sans rien envoyer sur Internet, on fait pointer Odoo vers **Mailpit**, un serveur SMTP de développement. Il accepte tous les messages sur `127.0.0.1:1025`, ne les relaie à personne et les affiche dans une boîte de réception web sur `http://127.0.0.1:8025`.

### 7.1 Installer et lancer Mailpit

```sh
brew install mailpit
mailpit --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025
```

Laisser ce terminal ouvert pendant la démonstration (Ctrl+C pour arrêter). Les deux adresses restent sur `127.0.0.1` : rien n’est exposé sur le réseau. Les messages capturés sont gardés en mémoire et disparaissent à l’arrêt. Variante sans Homebrew : `docker run --rm -p 127.0.0.1:1025:1025 -p 127.0.0.1:8025:8025 axllent/mailpit`.

### 7.2 Brancher Odoo sur Mailpit

Choisir **une** des deux méthodes.

**Méthode A, depuis le back-office (conseillée, elle reste dans la base).** Activer le mode développeur (`http://127.0.0.1:8069/odoo?debug=1`), puis **Paramètres → Technique → Serveurs de messagerie sortants → Nouveau** :

| Champ | Valeur |
|---|---|
| Nom | Mailpit (démo locale) |
| Priorité | 1 |
| Authentifier avec | Nom d’utilisateur |
| Serveur SMTP | `127.0.0.1` |
| Port SMTP | `1025` |
| Sécurité de la connexion | Aucune |
| Nom d’utilisateur / mot de passe | vides |

Cliquer **Tester la connexion** : Odoo doit indiquer que la connexion a réussi. Avant de passer en production, archiver ce serveur et en créer un vrai.

**Méthode B, en option de lancement (rien n’est écrit dans la base).** Ajouter ces options à la commande de la section 2 :

```sh
  --smtp=127.0.0.1 --smtp-port=1025 --email-from=boutique@alya-skin.test
```

Elles ne servent que si aucun serveur sortant n’est défini dans la base : la méthode A est prioritaire.

Dans les deux cas, la société doit avoir une adresse e-mail (**Paramètres → Sociétés**) : l’expéditeur des alertes est l’adresse de la société.

### 7.3 Montrer un e-mail reçu pendant la démo

1. Sur le site, inscrire une adresse fictive (par exemple `cliente@example.test`) à l’alerte « Me prévenir » d’un produit en rupture.
2. Dans **Alya Skin → Catalogue → Stock**, remettre une quantité positive sur ce produit et l’appliquer.
3. Lancer l’envoi sans attendre les tâches planifiées : **Paramètres → Technique → Actions planifiées**, ouvrir « Alya Skin : notifications de retour en stock » puis **Exécuter manuellement**, ensuite la tâche **Mail : gestionnaire de la file d’e-mails** (*Mail: Email Queue Manager*).
4. Ouvrir `http://127.0.0.1:8025` : l’e-mail apparaît, avec son objet, son HTML et le lien vers le produit.

Pour montrer **l’e-mail du bon d’achat** (programme « Bon pour la deuxième commande ») :

1. Sur le site, connecté avec un compte client qui n’a encore aucune commande payée, commander au moins 100 DH de produits (l’analyse premium ne compte pas) et payer avec le paiement de démonstration.
2. La page de confirmation affiche le code du bon. Odoo envoie au même moment l’e-mail du bon (modèle « Alya Skin : bon pour la deuxième commande » : code, remise de 10 %, date limite, sans pièce jointe) ; il part immédiatement et apparaît tout de suite dans Mailpit. L’e-mail de confirmation de commande arrive aussi, mais sans le code : le code est dans l’e-mail du bon, envoyé séparément.
3. Le code reste visible dans l’espace client (`/my`) et sur la page de la commande, tant qu’il n’a pas servi.

Les alertes déjà en « Échec de l’envoi » se relancent depuis **Alya Skin → Boutique → Alertes retour en stock**, bouton **Relancer**, puis les étapes 3 et 4. Les e-mails Odoo restés en échec (**Paramètres → Technique → E-mails**, filtre « Échec ») peuvent aussi être renvoyés avec **Réessayer**.

### 7.4 Dépannage

- **Connexion refusée** : Mailpit n’est pas lancé, ou un autre programme occupe le port 1025 (`lsof -i :1025`).
- **Rien dans Mailpit, e-mail resté « Sortant »** : la file d’e-mails n’a pas tourné ; relancer l’étape 3.
- **« Échec de l’envoi » malgré Mailpit** : vérifier que le serveur sortant a la sécurité « Aucune » (Mailpit n’utilise ni TLS ni mot de passe) et qu’aucun autre serveur sortant ne passe avant lui (priorité plus basse = utilisé en premier).

## 8. PDF Odoo standard (wkhtmltopdf) sur Mac Apple Silicon

Odoo 19 imprime ses rapports QWeb (devis, factures, bons de livraison) avec l’exécutable `wkhtmltopdf`, de préférence la version **0.12.6 « with patched qt »**. État de ce Mac au 7 novembre 2026 : processeur `arm64`, macOS 15.8.1, `wkhtmltopdf` absent, **Rosetta 2 absent**, et Homebrew ne propose plus de cask `wkhtmltopdf` (le projet amont est archivé).

### 8.1 Solution proposée (à valider avant toute installation)

Le seul paquet macOS officiel est le paquet Intel `wkhtmltox-0.12.6-2.macos-cocoa.pkg`. Sur Apple Silicon, il fonctionne par la traduction Rosetta 2. Deux installations système, qui demandent le mot de passe administrateur du Mac :

1. Installer Rosetta 2 (composant Apple) :

   ```sh
   softwareupdate --install-rosetta --agree-to-license
   ```

2. Télécharger `wkhtmltox-0.12.6-2.macos-cocoa.pkg` depuis la page des versions du dépôt officiel (`https://github.com/wkhtmltopdf/packaging/releases`, version 0.12.6-2), vérifier que le fichier vient bien de ce dépôt, puis l’ouvrir et suivre l’installateur. Il dépose `wkhtmltopdf` dans `/usr/local/bin`.

3. Vérifier, puis redémarrer Odoo depuis un Terminal (le `PATH` doit contenir `/usr/local/bin`) :

   ```sh
   /usr/local/bin/wkhtmltopdf --version   # attendu : wkhtmltopdf 0.12.6 (with patched qt)
   ```

4. Dans Odoo, mode développeur, **Paramètres → Technique → Paramètres système** : créer `report.url` = `http://127.0.0.1:8069`, pour que wkhtmltopdf récupère les feuilles de style en local. Imprimer ensuite un devis : le PDF doit avoir l’en-tête et la mise en page de la société.

Pour revenir en arrière : supprimer `/usr/local/bin/wkhtmltopdf` et `/usr/local/bin/wkhtmltoimage` ; Rosetta peut rester installé sans effet sur le reste.

### 8.2 Alternatives écartées

- **Binaire Homebrew ou compilation native arm64** : plus de cask maintenu, et une compilation de Qt 4 patché n’est pas raisonnable pour le projet.
- **wkhtmltopdf « unpatched qt »** (paquets tiers) : Odoo l’accepte, mais en-têtes et pieds de page sont mal placés.
- **Odoo dans Docker** (image officielle avec wkhtmltopdf) : fonctionne, mais change toute l’installation validée (base, filestore, addons) ; à garder pour un futur déploiement, pas pour la démo.

### 8.3 Ce qui marche déjà sans wkhtmltopdf

- Le **rapport PDF de l’analyse premium** (`/guide-routine-premium/analyse/<jeton>/pdf`) est produit par ReportLab : il a été vérifié le 7 novembre 2026 (réponse HTTP 200, type `application/pdf`, routine, total et dépassement de budget présents).
- La **fiche de réapprovisionnement** (bouton « Fiche PDF » et `scripts/generate_replenishment_pdf.sh`) est aussi produite par ReportLab.
- Les e-mails de commande joignent un PDF : sans wkhtmltopdf, l’envoi reste différé (`sale.async_emails`) et ne bloque jamais le paiement.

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
