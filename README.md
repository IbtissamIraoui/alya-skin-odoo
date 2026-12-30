# Alya Skin — parapharmacie en ligne sous Odoo 19

Projet universitaire. Ce dépôt contient le site e-commerce d'une parapharmacie fictive d'El
Jadida, construit sur Odoo 19 et PostgreSQL 15. Il ajoute cinq modules personnalisés :

| Module | Rôle |
|---|---|
| `stock_notify_website` | Design du site, alerte de retour en stock, guide de routine gratuit |
| `smart_replenishment` | Réapprovisionnement intelligent, analyse ABC, demandes de prix fournisseurs |
| `alyaskin_ai_advisor` | Analyse de peau premium à 50 DH, routine personnalisée et rapport PDF |
| `alya_shop_3d` | Visite 3D du magasin à l'adresse `/boutique-3d` |
| `alya_admin` | Application « Alya Skin » du back-office : tableau de bord, analyses IA, configuration |

## Aperçu

### Visite 3D du magasin

![Entrée du magasin en 3D](docs/captures/magasin-3d.jpg)

| Dans les rayons | Cabine d'analyse de peau |
|---|---|
| ![Rayon des nettoyants en 3D](docs/captures/rayon-3d.jpg) | ![Cabine d'analyse de peau en 3D](docs/captures/cabine-analyse-3d.jpg) |

Un clic sur un produit ouvre sa fiche, avec le stock réel d'Odoo et l'ajout au panier :

![Fiche produit ouverte dans la visite 3D](docs/captures/fiche-produit-3d.jpg)

### Site e-commerce

| Accueil | Boutique |
|---|---|
| ![Page d'accueil](docs/captures/accueil.jpg) | ![Catalogue de la boutique](docs/captures/boutique.jpg) |
| **Guide de routine gratuit** | **Analyse de peau premium** |
| ![Guide de routine en six questions](docs/captures/guide-routine.jpg) | ![Page d'achat de l'analyse de peau](docs/captures/analyse-premium.jpg) |

### Back-office

Tableau de bord Alya Skin :

![Tableau de bord du back-office](docs/captures/tableau-de-bord.jpg)

Produits critiques à réapprovisionner, avec le meilleur fournisseur :

![Liste des produits critiques](docs/captures/produits-critiques.jpg)

Toutes les données affichées (clients, ventes, stocks) sont fictives.

---

Ce guide explique comment installer le projet sur **Windows**, de zéro, en une trentaine de
minutes. Pour un Mac, voir `docs/GUIDE_INSTALLATION_MAC.md`.

Dans tout le guide, remplacez `VOTRE_NOM` par votre nom d'utilisateur Windows. Si vous
installez ailleurs, adaptez aussi les chemins `C:\odoo19` et `Desktop\alya-skin-odoo`.

---

## 1. Prérequis

Installez ces logiciels, si ce n'est pas déjà fait :

| Logiciel | Version | Où le trouver |
|---|---|---|
| Git | récente | https://git-scm.com/download/win |
| Python | **3.12**, 64 bits | https://www.python.org/downloads/ (cochez « Add python.exe to PATH ») |
| PostgreSQL | **15** | https://www.postgresql.org/download/windows/ (notez le mot de passe de l'utilisateur `postgres`) |

Les commandes de ce guide se tapent dans **PowerShell**, sauf indication contraire.

## 2. Récupérer le projet

```bash
cd $HOME\Desktop
```

```bash
git clone https://github.com/IbtissamIraoui/alya-skin-odoo.git
```

La branche `main` contient la version la plus récente.

## 3. Installer Odoo 19

1. Téléchargez les sources d'Odoo 19, soit environ 300 Mo :
   https://nightly.odoo.com/19.0/nightly/src/odoo_19.0.latest.tar.gz
2. Créez le dossier `C:\odoo19` :

```bash
mkdir C:\odoo19
```

3. Décompressez l'archive dans ce dossier. Le fichier téléchargé est dans `Downloads` :

```bash
tar -xzf $HOME\Downloads\odoo_19.0.latest.tar.gz -C C:\odoo19
```

4. L'archive crée un dossier nommé `odoo-19.0.postAAAAMMJJ`. Renommez-le en `odoo`, pour obtenir
   `C:\odoo19\odoo\setup\odoo`.
5. Créez un environnement Python dédié :

```bash
py -3.12 -m venv C:\odoo19\venv
```

6. Installez les dépendances d'Odoo dans cet environnement. Cette étape prend quelques minutes :

```bash
C:\odoo19\venv\Scripts\python.exe -m pip install -r C:\odoo19\odoo\requirements.txt
```

```bash
C:\odoo19\venv\Scripts\python.exe -m pip install -e C:\odoo19\odoo
```

## 4. Préparer PostgreSQL

Créez l'utilisateur `odoo`, avec un mot de passe de votre choix. Gardez-le, il servira à
l'étape 5. PostgreSQL vous demandera d'abord le mot de passe de `postgres`.

```bash
& "C:\Program Files\PostgreSQL\15\bin\psql.exe" -U postgres -c "CREATE ROLE odoo WITH LOGIN CREATEDB PASSWORD 'choisissez-un-mot-de-passe';"
```

## 5. Configurer Odoo

1. Copiez le fichier d'exemple :

```bash
Copy-Item $HOME\Desktop\alya-skin-odoo\odoo-alya.conf.example C:\odoo19\odoo-alya.conf
```

2. Ouvrez `C:\odoo19\odoo-alya.conf` dans le Bloc-notes, puis :
   - remplacez `VOTRE_NOM` par votre nom d'utilisateur Windows, dans `addons_path` et dans
     `data_dir` ;
   - remplacez `MOT_DE_PASSE_DU_ROLE_ODOO` par le mot de passe choisi à l'étape 4.

Ce fichier n'est jamais envoyé sur GitHub : il contient un mot de passe.

## 6. Créer la base et installer les modules

Placez-vous à la racine du projet, puis installez les modules dans une base neuve. Comptez
environ 2 minutes :

```bash
cd $HOME\Desktop\alya-skin-odoo
```

```bash
C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo server -c C:\odoo19\odoo-alya.conf -d alya_skin_dev -i alya_admin,product_expiry,crm,contacts,l10n_ma --without-demo=all --load-language=fr_FR --stop-after-init
```

`alya_admin` dépend des quatre autres modules du projet : ils sont installés avec lui. La
commande installe aussi automatiquement les modules standard dont ils dépendent : site web,
e-commerce, stock, achats, facturation et paiement démo. `product_expiry` (dates
d'expiration), `crm` et `contacts` (comptes de démonstration) et `l10n_ma` (comptabilité
marocaine) sont des modules standard d'Odoo utilisés par les scripts de l'étape 7.

## 7. Charger les données de démonstration

Ces scripts créent la société Alya Skin, ses 49 produits avec leurs photos, les fournisseurs,
les clients, les ventes d'exemple et un lot avec date d'expiration. Ils sont fictifs et peuvent
être relancés sans créer de doublons.

Lancez-les **dans cet ordre**, depuis la racine du projet. La forme `cmd /c "… < fichier"` est
nécessaire, car PowerShell ne sait pas rediriger un fichier vers une commande.

```bash
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\load_demo_data.py"
```

```bash
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\apply_product_metadata.py"
```

```bash
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\prepare_demo_scenario.py"
```

```bash
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\prepare_demo_lot_expiry.py"
```

```bash
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\configure_test_checkout.py"
```

```bash
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\setup_demo_users.py"
```

Chaque script affiche une ligne de résumé, par exemple « Import Alya Skin terminé : 7
catégories, 5 fournisseurs, 20 clients et 49 produits ».

Le dernier script crée les comptes de démonstration : deux employés et une cliente portail. Il
écrit leurs mots de passe dans `data\demo\DEMO_CREDENTIALS.txt`, un fichier local jamais
versionné.

## 8. Lancer le site

```bash
C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo server -c C:\odoo19\odoo-alya.conf
```

Laissez cette fenêtre ouverte, puis ouvrez dans le navigateur :

| Adresse | Contenu |
|---|---|
| http://127.0.0.1:8075/ | Accueil du site |
| http://127.0.0.1:8075/shop | Boutique |
| http://127.0.0.1:8075/boutique-3d | Visite 3D du magasin |
| http://127.0.0.1:8075/guide-routine | Guide de routine gratuit |
| http://127.0.0.1:8075/guide-routine-premium | Analyse de peau premium (50 DH) |
| http://127.0.0.1:8075/odoo | Back-office (application « Alya Skin » : voir `docs/ADMINISTRATION.md`) |

**Connexion au back-office** : identifiant `admin`, mot de passe `admin`. Ce sont les valeurs par
défaut d'une base créée en ligne de commande. Changez ce mot de passe dans votre profil dès la
première connexion.

Pour arrêter Odoo, faites **Ctrl + C** dans la fenêtre PowerShell.

**Paiement** : le fournisseur « Démo » est en mode test, aucun argent réel n'est débité. Au
paiement, choisissez « Démo » et validez.

## 9. Après un `git pull`

Quand vos camarades ont poussé des changements, récupérez-les puis mettez à jour les modules,
avec Odoo arrêté :

```bash
git pull
```

```bash
C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo server -c C:\odoo19\odoo-alya.conf -d alya_skin_dev -u stock_notify_website,smart_replenishment,alyaskin_ai_advisor,alya_shop_3d,alya_admin --stop-after-init
```

Relancez ensuite le site comme à l'étape 8.

## 10. Lancer les tests automatiques

Les tests créent puis utilisent leur propre base, `alya_test_auto`, et ne touchent pas à
`alya_skin_dev`. Odoo doit être arrêté :

```bash
C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo server -c C:\odoo19\odoo-alya.conf -d alya_test_auto --db-filter=alya_test_auto -i alya_admin --without-demo=all --stop-after-init --http-port=8076
```

```bash
C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo server -c C:\odoo19\odoo-alya.conf -d alya_test_auto --db-filter=alya_test_auto -u stock_notify_website,smart_replenishment,alyaskin_ai_advisor,alya_shop_3d,alya_admin --test-enable --test-tags=/stock_notify_website,/smart_replenishment,/alyaskin_ai_advisor,/alya_shop_3d,/alya_admin --stop-after-init --http-port=8076
```

La première commande ne sert qu'une fois, pour créer la base de test. À la fin de la seconde,
la ligne attendue est `0 failed, 0 error(s) of 87 tests`.

## 11. Analyse de peau par IA (facultatif)

Sans configuration, l'analyse premium fonctionne en **mode démo** : le résultat est fictif et
aucune photo n'est envoyée. Pour une vraie analyse par Google Gemini :

1. Créez **votre propre clé** dans Google AI Studio (https://aistudio.google.com/apikey). Ne
   partagez jamais la vôtre, et ne la collez ni dans le code ni dans un chat.
2. Enregistrez-la dans une variable d'environnement, puis ouvrez un **nouveau** PowerShell :

```bash
setx GEMINI_API_KEY "votre-clé"
```

3. Relancez Odoo. Dans le back-office, ouvrez **Paramètres → Conseiller IA Alya**, puis
   choisissez « Google Gemini » et le palier « Gratuit ».

Au palier gratuit, n'envoyez jamais de vraies photos de clientes. Le détail est dans
`docs/IA_ANALYSE_REELLE.md`.

## 12. En cas de problème

| Symptôme | Cause probable et solution |
|---|---|
| `password authentication failed for user "odoo"` | Le mot de passe de `odoo-alya.conf` ne correspond pas à celui de l'étape 4. |
| `role "odoo" does not exist` | L'étape 4 n'a pas été faite. |
| `Address already in use` ou port 8075 occupé | Un Odoo tourne déjà. Fermez l'autre fenêtre, ou changez `http_port` dans `odoo-alya.conf`. |
| `ModuleNotFoundError` au lancement | Les dépendances ne sont pas installées dans le venv. Refaites l'étape 3.6. |
| `module alya_... not found` | `addons_path` ne pointe pas vers le dossier `custom_addons` du projet. |
| Un script de l'étape 7 refuse une base qui « n'est pas Alya Skin » | `load_demo_data.py` n'a pas été lancé en premier. |
| `Invalid field 'use_expiration_date'` ou `External ID not found: crm…` | Un module de l'étape 6 manque : relancez la commande de l'étape 6. |
| Le site s'affiche en anglais | L'option `--load-language=fr_FR` a été oubliée à l'étape 6. Ajoutez le français dans **Paramètres → Langues**. |
| Analyse IA « momentanément indisponible » | Clé absente, ou Gemini saturé au palier gratuit : réessayez quelques minutes plus tard. |

D'autres cas sont décrits dans `docs/DEPANNAGE.md`.

## Pour aller plus loin

- `docs/GUIDE_UTILISATEUR.md` : utilisation du site et du back-office.
- `docs/GUIDE_DE_DEMONSTRATION.md` : déroulé de la démonstration devant le jury.
- `docs/ADMINISTRATION.md` : back-office Alya, rôles et sécurité.
- `docs/BOUTIQUE_3D.md` : fonctionnement de la visite 3D.
- `docs/IA_ANALYSE_REELLE.md` : configuration de l'analyse IA.
- `docs/GUIDE_DEVELOPPEMENT.md` : conventions de code du projet.
- `scripts/README.md` : rôle de chaque script.
