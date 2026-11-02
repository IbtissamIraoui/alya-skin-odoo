# Cahier de réalisation et d’explication pédagogique

Document vivant : il décrit les opérations réellement exécutées et marque séparément les validations à venir. Projet Alya Skin, Odoo 19 Community natif, macOS Apple Silicon.

## 1. Comprendre le besoin

Alya Skin est une entreprise fictive de produits de soin basée à Fès. Elle vend à des professionnels et des particuliers. Les applications standard relient CRM, Ventes, Achats, Inventaire, Facturation et eCommerce. Deux addons personnalisés ajoutent la prévision de réapprovisionnement et les notifications de retour en stock.

Parcours de vente cible : prospect → opportunité → devis → commande → livraison → facture → paiement. Parcours d’achat : alerte → demande de prix (RFQ) → commande fournisseur → réception → facture. La vente et l’achat de démonstration ont été exécutés jusqu’au paiement. La commande eCommerce test est confirmée dans Odoo après paiement fictif; le compte client la voit dans le portail.

## 2. Architecture locale

- Odoo source : `/Users/safaaouard/odoo19/odoo`, branche 19.0, Python 3.12.15 dans son virtualenv.
- PostgreSQL 15.19 : service local, port 5432.
- Addons Alya : `custom_addons/`; base de démonstration : `alya_skin_dev`.
- Données d’état et journaux runtime : `data/odoo-runtime/`.
- Lancement lié à `127.0.0.1:8069`, un seul processus (`--workers=0`) et base explicitement imposée (`--database=alya_skin_dev`).

Odoo est un serveur Python, PostgreSQL conserve les données relationnelles, les addons déclarent les fonctionnalités, et le navigateur échange avec Odoo en HTTP. Les tâches planifiées exécutent des traitements périodiques. La file `mail.mail` atteste qu’un message est mis en attente; elle ne prouve pas sa livraison SMTP.

## 3. Diagnostic et création d’une base sûre

La vérification réelle de `odoo-bin --version` donne Odoo Server 19.0. La documentation officielle de la version exige Python 3.10+ et PostgreSQL 13+; Python 3.12.15 et PostgreSQL 15.19 conviennent. La page `/web/login` a répondu HTTP 200. Aucune installation système n’a été nécessaire.

La base préexistante `tp_odoo` a été repérée. Le projet a sa propre base `alya_skin_dev`; les commandes doivent toujours contenir `--database=alya_skin_dev`. Un démarrage précoce sans base explicite a utilisé `tp_odoo`; le cron d’entretien Odoo a purgé des lignes temporaires `ir.cron.progress`. Aucun enregistrement métier n’a été volontairement modifié. Cette anomalie est conservée dans le journal pour transparence.

Le dossier Alya est un dépôt Git local. L’archive partielle Odoo 20 et le virtualenv créé pendant le premier cadrage Odoo 20 sont conservés, ignorés par Git et non utilisés. Aucun fichier n’a été supprimé.

## 4. Applications standard et données de démonstration

Installées dans la base dédiée : `account`, `crm`, `purchase`, `sale_management`, `stock`, `website_sale`, `l10n_ma` et le module standard `payment_demo` en mode test. Les six applications fonctionnelles demandées sont présentes; `payment_demo` est un fournisseur de paiement fictif d’Odoo, sans débit réel. Interface française, société Alya Skin à Fès et monnaie MAD.

`scripts/generate_demo_csv.py` génère les CSV fictifs dans `data/demo/`. `scripts/load_demo_data.py` les importe de façon répétable via Odoo shell et des identifiants externes. Résultat contrôlé : 7 catégories, 5 fournisseurs, 20 clients, 37 produits Alya, 53 relations fournisseur-produit et quantités de stock initiales. Le jeu comprend désormais huit CSV et 37 illustrations originales génériques, générées avec Pillow et chargées dans `image_1920`; elles ne reproduisent pas les emballages des marques citées. Les seuils manuels sont définis dans un CSV séparé. Les adresses se terminent par `.example.invalid`.

Le plan marocain installé comprend 51 comptes et les taxes de localisation à 15 %/0 % observées dans cette base. Le cahier de démonstration demande aussi 20 %. Le script `scripts/prepare_demo_scenario.py` ajoute des taxes distinctes « simulation Alya Skin » à 20 %, sans remplacer celles du plan marocain, et les associe aux produits Alya. Ce taux est un paramètre pédagogique du cahier, à faire valider par l’encadrant; ne pas le présenter comme conseil fiscal.

Le même script crée deux listes de prix : B2C au tarif catalogue; B2B avec une remise globale de 10 %, modifiable dans Odoo. Il fixe des seuils de secours sur quatre produits à faible stock puis crée six commandes fictives et livre 33 produits distincts. Ces mouvements alimentent réellement la demande moyenne et l’ABC; les quatre produits en alerte sont préservés sans historique.

## 5. Addon `smart_replenishment`

### Rôle du module

Le manifeste déclare les dépendances `stock`, `purchase`, `purchase_stock`, `sale_management` et `mail`. Le modèle `product.template` porte seuil manuel, demande moyenne, seuil dynamique, couverture, quantité suggérée, meilleur fournisseur, niveau d’alerte et date du dernier recalcul. Les paramètres sont réglables dans `res.config.settings`.

### Calcul et lecture pédagogique

`_cron_recompute_indicators` lit en groupe les mouvements terminés sortants vers un client sur la période (60 jours par défaut). Demande quotidienne = unités livrées ÷ jours d’analyse. Le seuil dynamique applique demande quotidienne × (délai du fournisseur retenu + jours de sécurité). Sans historique, le seuil manuel sert de repli. La couverture est le stock libre divisé par la demande quotidienne. La suggestion couvre délai + sécurité + cible (30 jours) en retranchant le stock virtuel, puis arrondit à l’entier supérieur et borne à zéro.

Le niveau critique est déclenché par stock nul, stock inférieur/égal à la moitié du seuil, ou couverture inférieure au délai fournisseur; sinon le niveau attention est déclenché sous le seuil. Un changement de niveau programme une activité Odoo sans doublon identique. Le meilleur vendeur s’appuie sur le score de ponctualité, quantité et prix, avec 50/100 par défaut sans historique. Le wizard génère des RFQ par fournisseur. Le modèle ABC calcule le chiffre d’affaires sur 12 mois et l’action de rapport génère la fiche PDF.

### Comment reproduire et tester

Les fichiers à lire dans l’ordre : `models/product_template.py`, `models/res_partner.py`, `models/abc_report.py`, `wizard/rfq_wizard.py`, puis XML et CSV d’accès. Les quatre tests de `tests/test_replenishment.py` contrôlent seuils, unicité d’activité, fournisseur/quantité RFQ et score initial. Ils ont été exécutés sur `alya_skin_dev` : 4/4 réussis.

Le script de préparation crée des historiques à l’aide du modèle standard `sale.order`, confirme les commandes et valide leurs transferts; le recalcul produit des demandes quotidiennes observables pour 33 références. La première version de l’action ABC ne montrait que les 33 produits vendus (A=18, B=9, C=6). Le code a été corrigé pour conserver les 37 produits stockables; les quatre produits sans vente sont classés C. Au dernier recalcul : A=18, B=9, C=10. ALY-006/007/008/032 utilisent leur seuil manuel de repli (10, 10, 12, 10); après le réassort d’ALY-006, son stock libre est 10 et son niveau est attention. Le passage de produits en niveau critique crée une activité et un message de chatter.

## 6. Addon `stock_notify_website`

### Parcours

Le contrôleur public `/shop/stock-notify` accepte un POST avec CSRF, vérifie que le produit est publié et stockable, normalise l’adresse et refuse les doublons produit/e-mail. Une contrainte SQL protège aussi contre une double soumission concurrente. Les demandes sont visibles sous Inventaire. Toutes les 15 minutes, `_cron_notify_back_in_stock` crée un `mail.mail` quand le produit est de nouveau disponible.

Le formulaire emploie un calcul de quantité en lecture élevée uniquement pour éviter l’erreur d’accès du visiteur public au modèle `stock.warehouse` pendant le rendu de la fiche produit; le contrôleur reste limité aux champs publics nécessaires et crée les demandes par `sudo` après validation.

### Preuve web réalisée

La fiche Laneige épuisée a répondu HTTP 200 et affiché le formulaire. Le POST a conservé le cookie de session et son jeton CSRF, puis a redirigé vers `?stock_notify=success`; le message de confirmation était présent. Après remise en stock à 5 unités et exécution du cron, la demande est passée à `notified` et un courriel `outgoing` a été créé dans la file. SMTP n’étant pas configuré/vérifié, aucune réception réelle n’est revendiquée. Trois tests notif couvrent la normalisation, le refus d’adresse invalide et l’erreur/réessai.

## 7. Tests et recette

Lors de l’exécution précédente après le correctif du formulaire, le log `data/odoo-runtime/final-custom-tests.log` indiquait `0 failed, 0 error(s) of 9 tests` (six smart, trois notification). La dernière exécution, après le cas sans revenu ABC et le contrôle des droits, compte 11 tests et figure dans `data/odoo-runtime/abc-access-tests.log`. Les preuves de démarrage, GET `/shop` (200), GET fiche produit épuisé (200), POST CSRF et file e-mail figurent dans `PLAN_DE_TESTS.md` et `AVANCEMENT.md`.

La suite finale annonce 12 tests et 0 échec/erreur; voir `data/odoo-runtime/pdf-route-tests.log`. Les tests de réapprovisionnement sont tagués `post_install`, car le catalogue dépend du champ eCommerce `base_unit_count` fourni par `website_sale`. Le panier web a utilisé le fournisseur `payment_demo`; transaction `done`, commande S00009 `sale`, sans débit réel. Le post-traitement différé standard a confirmé la commande; le courriel de confirmation reste en attente. La boutique, la connexion et les vues internes principales ont été vérifiées visuellement; l’écran Paramètres exige un compte Administrateur. Le PDF alternatif ReportLab est généré; le moteur QWeb-PDF natif reste bloqué par `wkhtmltopdf` absent; le bouton ReportLab de fiche produit fonctionne et sa route a été testée HTTP 200.

## 8. Reproduire et administrer l’instance

Consulter `GUIDE_INSTALLATION_MAC.md` avant lancement. Le helper `scripts/odoo_cli_sandbox.py` ne change rien globalement; il ne neutralise que les erreurs PermissionError d’énumération des processus de ce bac à sable, et doit rester utilisé avec `--workers=0`. Les commandes shell et serveur doivent fournir explicitement addons, data-dir, base et interface. Vérifier d’abord le port 8069. La base `tp_odoo` ne doit pas être choisie.

## 9. Soutenance et questions de compréhension

Présentation suggérée : architecture et version; société/MAD/localisation; catalogue et listes B2C/B2B; six commandes livrées (33 références); indicateurs et alertes; classes ABC; formulaire de rupture et file courriel; limites SMTP/PDF et configuration fiscale de démonstration.

À savoir expliquer : rôle de PostgreSQL et du virtualenv; manifeste d’addon et dépendances; raison de la base séparée; livraison terminée comme mesure de demande; différence entre stock physique/libre/virtuel; règle d’unicité SQL; différence entre mise en file et réception SMTP; distinction entre le taux de localisation chargé et la simulation demandée.


## 10. Fiches de réalisation au format de reproduction

Les chapitres précédents expliquent les concepts; les fiches ci-dessous suivent le format demandé pour reproduire les étapes importantes. Tous les chemins sont ceux de ce Mac. Les journaux et données appartiennent à `alya_skin_dev`.

### Fiche A — Diagnostiquer et démarrer Odoo

1. **Objectif** — utiliser l’installation Odoo 19 déjà présente et isoler le projet dans une base dédiée.
2. **Pourquoi ?** — éviter toute réinstallation et toute confusion avec une base personnelle préexistante.
3. **Prérequis** — PostgreSQL 15 local, source Odoo 19 et virtualenv déjà installés.
4. **Fichiers concernés** — `/Users/safaaouard/odoo19/odoo/odoo-bin`, `/Users/safaaouard/odoo19/odoo/.venv/`, `scripts/odoo_cli_sandbox.py` et `docs/GUIDE_INSTALLATION_MAC.md`.
5. **Réalisation** — le diagnostic réel a confirmé Odoo Server 19.0, Python 3.12.15, PostgreSQL 15.19 et le port local 8069. La commande de lancement exacte figure dans le guide; elle impose `--database=alya_skin_dev`, `--no-database-list`, `--http-interface=127.0.0.1` et `--workers=0`.
6. **Explication du code** — le wrapper local capture un `PermissionError` de `psutil.Process.children` dans cet environnement sandboxé; il ne remplace pas le binaire Odoo et ne modifie pas son installation. `--workers=0` garde un seul processus.
7. **Vérification** — `/web/login` a renvoyé HTTP 200; le lancement et l’arrêt mono-processus ont été vérifiés.
8. **Erreurs et solutions** — un premier lancement sans base a sélectionné `tp_odoo` et exécuté une maintenance interne. Le journal signale la purge de lignes temporaires `ir.cron.progress`; ne pas écrire « aucune écriture ». Depuis, chaque commande nomme la base Alya.
9. **Résultat final** — l’environnement Odoo 19 existant sert la base isolée Alya; aucune réinstallation du cœur n’a été effectuée.
10. **À retenir pour la soutenance** — Odoo et la base sont deux composants séparés; le nom explicite de base est une mesure de sécurité opérationnelle.

### Fiche B — Construire et importer le catalogue

1. **Objectif** — créer les données fictives, le stock d’ouverture et les illustrations du catalogue.
2. **Pourquoi ?** — les calculs de demande et les démonstrations nécessitent un catalogue cohérent et reproductible.
3. **Prérequis** — modules standard, modules Alya installés et base `alya_skin_dev` sélectionnée.
4. **Fichiers concernés** — `scripts/generate_demo_csv.py`, `scripts/generate_demo_images.py`, `scripts/load_demo_data.py`, `data/demo/*.csv` et `data/demo/images/`.
5. **Réalisation** — `python scripts/generate_demo_csv.py` génère huit CSV; `python scripts/generate_demo_images.py` crée 37 PNG; le script Odoo shell importe partenaires, catégories, références fournisseurs, images, seuils et quantités initiales.
6. **Explication du code** — chaque identifiant CSV devient un identifiant externe `alyaskin_demo.*`; `ensure_xmlid` met à jour l’enregistrement existant au lieu de le dupliquer. Le réimport ne réinitialise pas les quants déjà existants. Les illustrations sont dessinées en Pillow avec des formes génériques, libellées ALYA SKIN et le code produit.
7. **Vérification** — après import : 37 fiches ont une image `image_1920`, 53 relations fournisseur-produit, 20 clients, 5 fournisseurs; les quantités et seuils sont lisibles sur les produits.
8. **Erreurs et solutions** — le premier import d’images a visé le filestore global du fichier `.odoorc` et a été refusé par le sandbox. Relancer avec `--config=/dev/null --data-dir=/.../data/odoo-runtime` place les pièces jointes dans le projet.
9. **Résultat final** — les fichiers CSV sont la source de données; les PNG et le filestore sont requis pour retrouver les images en base.
10. **À retenir pour la soutenance** — une image Odoo est une pièce jointe stockée en filestore, reliée à une valeur binaire en base; sauvegarder PostgreSQL seul ne suffit donc pas.

### Fiche C — Calculer le réapprovisionnement et l’ABC

1. **Objectif** — transformer les livraisons terminées en niveaux de stock, suggestions, alertes et classement des ventes.
2. **Pourquoi ?** — distinguer un seuil fondé sur l’historique d’un seuil manuel de secours et prioriser le stock par chiffre d’affaires.
3. **Prérequis** — produits stockables, fournisseurs et lignes de commande livrées.
4. **Fichiers concernés** — `custom_addons/smart_replenishment/models/product_template.py`, `models/res_partner.py`, `models/abc_report.py`, `wizard/rfq_wizard.py`, vues XML, ACL et tests.
5. **Réalisation** — la tâche horaire agrège les mouvements clients des 60 derniers jours en un `_read_group`; paramètres par défaut : sécurité 3 jours, cible 30 jours. L’analyse ABC lit les ventes des 365 derniers jours et comprend aussi les articles à revenu nul.
6. **Explication du code** — demande/jour = quantité livrée / période; seuil = demande/jour × (délai fournisseur + sécurité); couverture = stock libre / demande/jour; suggestion = plafond de la cible délai + sécurité + couverture, moins stock prévisionnel, plancher à zéro. Les poids du score sont normalisés s’ils ne totalisent pas 1. Une transition en critique crée une activité et un message de chatter.
7. **Vérification** — la suite actuelle sélectionne huit méthodes smart et passe; sur les ventes de démonstration, 37 lignes ABC donnent 18 A, 9 B et 10 C. Le score sans historique est 50/100 par critère. Un contrôle additionnel confirme que sans aucune vente, le classement total retombe en C.
8. **Erreurs et solutions** — les tests au tag `at_install` s’exécutaient avant l’extension de modèle `website_sale`; l’erreur SQL concernait son champ non nul `base_unit_count`. Le marquage `post_install` exécute ces tests après le chargement complet des modules.
9. **Résultat final** — calcul par lot, activités, RFQ manuelle et auto-RFQ sans doublon ouvert sont installés; le rapport QWeb est déclaré et son HTML ALY-007 (19 311 octets) est vérifié. L’action PDF Odoo attend toujours `wkhtmltopdf`; en attendant, `scripts/generate_replenishment_pdf.sh ALY-007` produit localement une fiche A4 d’une page avec ReportLab déjà présent dans le virtualenv, sans écrire dans la base.
10. **À retenir pour la soutenance** — expliquer la différence entre stock libre et stock prévisionnel, et justifier que les références sans vente restent visibles dans la classe C.

### Fiche D — Alerter le client du retour en stock

1. **Objectif** — recueillir un courriel lorsqu’un produit est épuisé et le prévenir quand du stock libre revient.
2. **Pourquoi ?** — relier le site eCommerce au stock et rendre l’inscription idempotente.
3. **Prérequis** — produit stockable publié, route web et CSRF actifs; SMTP facultatif pour la file, nécessaire à la livraison réelle.
4. **Fichiers concernés** — `custom_addons/stock_notify_website/controllers/main.py`, `models/stock_notify_request.py`, template QWeb, vues, cron et tests.
5. **Réalisation** — POST `/shop/stock-notify` vérifie le jeton CSRF et le produit publié; le cron s’exécute toutes les 15 minutes et traite au plus 500 demandes en attente par lot.
6. **Explication du code** — l’adresse est normalisée en minuscules; une contrainte SQL UNIQUE sur produit + e-mail normalisé protège les courses concurrentes. Une erreur de création est isolée par savepoint; un mail qui passe ensuite à `exception` change la demande de `notified` à `error`, puis un responsable peut relancer.
7. **Vérification** — GET produit épuisé HTTP 200; POST CSRF renvoie succès; le cron a créé un courriel `outgoing`, puis demande `notified`. Deux tests automatiques passent.
8. **Erreurs et solutions** — la première page produit avait HTTP 403 car le visiteur ne pouvait pas lire `stock.warehouse`; la template lit `free_qty` avec `sudo()` limité au rendu public de la fiche produit.
9. **Résultat final** — la demande s’inscrit et entre dans la file Odoo; aucune réception SMTP n’est revendiquée.
10. **À retenir pour la soutenance** — « courriel mis en file » et « courriel reçu » sont deux états différents; montrer l’état du message dans Odoo.

### Fiche E — Tester, sauvegarder et présenter

1. **Objectif** — conserver une preuve reproductible et préparer une démonstration honnête.
2. **Pourquoi ?** — un code installé n’est pas une preuve que les flux complets et les sauvegardes fonctionnent.
3. **Prérequis** — serveur arrêté pour les commandes CLI; données fictives et test provider uniquement.
4. **Fichiers concernés** — `docs/PLAN_DE_TESTS.md`, scripts de vente/achat/eCommerce, logs `data/odoo-runtime/` et fichiers sous `data/backups/`.
5. **Réalisation** — les six tests smart et trois tests notification passent. Vente/facture/paiement, achat/réception/facture/paiement, retour en stock et panier/paiement de test ont été exercés. Les dumps et tarballs filestore sont horodatés par étape.
6. **Explication du code** — `--test-tags=/smart_replenishment,/stock_notify_website` filtre les tests; `--workers=0` désactive les workers multiprocessus. `pg_dump -Fc` sauvegarde PostgreSQL et `tar` capture les images attachées dans le filestore correspondant.
7. **Vérification** — vérifier `pg_restore --list` sur le dump et la présence des 37 PNG; la restauration dans `alya_skin_restore_check_20261028` est exécutée et vérifiée sans supprimer la copie.
8. **Erreurs et solutions** — `wkhtmltopdf` absent empêche l’impression PDF et l’e-mail immédiat avec pièce jointe; le flux de paiement de test a été finalisé via post-traitement asynchrone Odoo dans la base Alya, sans débit ni envoi réel.
9. **Résultat final** — les parcours documentés, le jeu de données, les tests et la sauvegarde sont disponibles; la restauration dump+filestore et le login portail ont été vérifiés.
10. **À retenir pour la soutenance** — annoncer chaque limite clairement et ne pas confondre une transaction de démonstration, un paiement réel ou une livraison SMTP.


### Lots et dates de péremption

Le module standard `product_expiry` a été installé uniquement dans `alya_skin_dev`. Le script `scripts/prepare_demo_lot_expiry.py` déplace les quatre unités d’ALY-007 de leur quant sans lot vers le lot `DEMO-ALY-007-LOT-001`, avec expiration calculée à 365 jours, date de retrait à 60 jours avant, et alerte à 90 jours avant. La quantité interne reste quatre; aucun article de catalogue n’a été ajouté. Le rôle logistique reçoit le groupe Odoo standard `stock.group_production_lot`.

### Comptes et sauvegarde restaurée

`setup_demo_users.py` crée les deux comptes internes selon leurs rôles et un compte portail pour le checkout. Les mots de passe sont aléatoires, stockés localement dans un fichier en mode `0600`, exclu de Git. Ils ne sont pas imprimés dans les journaux. La commande de sauvegarde PostgreSQL et l’archive du filestore ont été restaurées dans `alya_skin_restore_check_20261028`; un shell Odoo a confirmé 37 produits, 37 images, le lot, les trois comptes, 37 lignes ABC et S00009 en état `sale` avec transaction `done`. Cette base de vérification est conservée.


## Fiche technique — Télécharger une fiche PDF depuis Odoo (28 octobre)

1. **Objectif** — obtenir le PDF de réapprovisionnement depuis la fiche d'un produit stockable.
2. **Pourquoi ?** — la génération PDF QWeb du cœur Odoo dépend de `wkhtmltopdf`, absent sur ce Mac. ReportLab est déjà fourni dans le virtualenv Odoo et ne requiert pas d'installation système supplémentaire.
3. **Prérequis** — module `smart_replenishment` mis à jour, utilisateur connecté autorisé à lire le produit, produit stockable.
4. **Fichiers concernés** — `custom_addons/smart_replenishment/models/product_template.py` (action URL), `views/replenishment_views.xml` (bouton), `controllers/main.py` (route HTTP), `report/pdf_generator.py` (construction), `tests/test_replenishment.py` (test action/contenu).
5. **Réalisation** — la fiche produit montre le bouton « Fiche PDF » aux utilisateurs stock; il ouvre `/smart_replenishment/replenishment-pdf/<id>`. La commande locale demeure `sh scripts/generate_replenishment_pdf.sh ALY-007`.
6. **Explication du code** — `auth="user"` exige une session Odoo. Le contrôleur vérifie que le produit existe et est stockable, puis appelle `check_access("read")`. `build_replenishment_pdf` construit les paragraphes, le tableau A4 et le pied de page dans un `BytesIO`, puis renvoie les octets au navigateur avec le type `application/pdf`.
7. **Vérification** — la route a été appelée par HTTP après authentification sur la base locale : HTTP 200, 2 662 octets, en-tête PDF et `%%EOF`; fichier de preuve `reports/Fiche-reapprovisionnement-ALY-007-route.pdf`. Suite modules après mise à jour : 12 tests annoncés, 0 échec, 0 erreur.
8. **Erreurs et solutions** — le premier XPath `//header` n'existait pas dans la vue héritée. L'upgrade a échoué sans invalider la base; le bouton a été déplacé avant `action_open_documents`, nœud réellement présent.
9. **Résultat final** — génération PDF ReportLab directement depuis Odoo et depuis le script local; rapport QWeb PDF natif toujours non vérifié, car `wkhtmltopdf` manque. L'aperçu graphique n'a pas pu être ouvert dans le bac à sable; contenu et marqueurs ont été vérifiés automatiquement.
10. **À retenir pour la soutenance** — distinguer le moteur PDF QWeb du rendu ReportLab personnalisé; expliquer pourquoi une route réservée aux utilisateurs connectés et le contrôle de lecture protègent les données produit.


## Fiche technique — Construire une vraie vitrine pour Alya Skin

1. **Objectif** — remplacer l’accueil vide et le pied de page générique par une vitrine française, responsive et reliée au catalogue eCommerce déjà chargé.
2. **Pourquoi ?** — le site répondait bien, mais son accueil `oe_empty` n’avait aucun contenu et son identité affichait « My Website ». Une première page doit guider immédiatement le visiteur vers les produits.
3. **Prérequis** — Odoo 19, `website_sale`, module `stock_notify_website` et produits publiés dans `alya_skin_dev`. Aucun nouveau module personnalisé ni composant système n’est ajouté.
4. **Fichiers concernés** — `custom_addons/stock_notify_website/views/website_homepage.xml` contient le hero, la sélection, le pied de page et les textes SEO; `static/src/css/alyaskin.css` contient les règles responsives; `models/website.py` adapte le nom du site, les métadonnées génériques et la vue copiée propre à la page d’accueil; `__manifest__.py` déclare la vue et le bundle frontend.
5. **Réalisation** — version du module portée à `19.0.1.1.0`, puis commande réellement exécutée : `python scripts/odoo_cli_sandbox.py server ... --http-port=8070 --stop-after-init --update=stock_notify_website --test-enable --test-tags=/stock_notify_website`. L’instance de développement rafraîchie et vérifiée est sur `http://localhost:8072/`.
6. **Explication du code** — `website.homepage` a été copié par l’assistant de configuration en une page Website spécifique avec son propre `view_id`; hériter uniquement du gabarit générique n’insérait donc rien sur la page réellement servie. `_alyaskin_refresh_site_identity` retrouve la page `/` du site par défaut, attache l’extension à cette vue, change le nom, et remplace seulement les métadonnées qui contiennent encore les textes par défaut. Le QWeb filtre `website_published=True`, rend quatre fiches produits et leurs images depuis la base, avec les véritables URL produit et prix en devise du site. Le manifeste ajoute le CSS au bundle `web.assets_frontend`; ses règles utilisent une palette prune, rose poudré et sable, et se replient en mise en page mobile.
7. **Vérification** — après mise à jour : 3 tests du module, 0 échec, 0 erreur. Contrôle HTTP anonyme sur 8072 : `/` HTTP 200, titre « Parapharmacie et soins beauté à Fès | Alya Skin », bloc hero présent, quatre cartes, pied de page de marque; `/shop` HTTP 200; bundle CSS HTTP 200 contenant `.alya-hero`; image du produit HTTP 200. Preuve : `data/odoo-runtime/site-refresh-tests.log`.
8. **Erreurs et solutions** — la première extension ciblait le gabarit de base, mais la page créée sur le site avait une vue spécifique. La vue personnalisée est maintenant rattachée au `view_id` réel de la page, sans remplacer son contenu directement. Le nom de site était dans un enregistrement Odoo `noupdate`; il est mis à jour par la méthode métier du module plutôt que par une tentative de modifier l’enregistrement protégé.
9. **Résultat final** — page d’accueil et assets validés sur l’instance rafraîchie du port 8072; la boutique et le formulaire de stock existants restent actifs. Le processus déjà présent sur 8069 a conservé l’ancien hash CSS; son arrêt est refusé par les permissions du bac à sable. Pour voir le nouveau bundle sur 8069, arrêter Odoo dans le terminal qui l’a lancé et le redémarrer selon le guide Mac, puis effectuer `⌘⇧R`.
10. **À retenir pour la soutenance** — un thème Website peut créer une copie spécifique d’une vue; vérifier l’enregistrement `website.page.view_id` avant de choisir le parent d’un héritage QWeb. Une recherche QWeb des produits publiés permet d’éviter de dupliquer les données dans la présentation. Les assets CSS ont leur propre bundle et leur cache; après une modification de manifeste, un redémarrage peut être nécessaire.


## Fiche technique — Coordonnées, logo et guide intelligent

1. **Objectif** — afficher la localisation demandée El Jadida, le numéro marocain fourni, donner une identité visuelle propre et aider les visiteuses à repérer des produits par besoin et budget.
2. **Pourquoi ?** — l’ancien footer affichait Fès; l’en-tête n’avait qu’un logo générique. Le catalogue possède des catégories et des prix, mais les compositions détaillées ne sont pas structurées.
3. **Prérequis** — Odoo 19, site eCommerce publié, module `stock_notify_website`; catalogue de 37 produits publié dans MAD.
4. **Fichiers concernés** — `models/website.py` met à jour l’adresse, le téléphone, le logo et les textes SEO génériques; `static/img/alyaskin-logo.svg` est le logo vectoriel; `models/routine_guide.py` contient les règles; `controllers/routine_guide.py` traite GET/POST; `views/routine_guide_templates.xml` affiche le formulaire/résultat; `views/website_homepage.xml` ajoute les liens, coordonnées et emplacement; `static/src/css/alyaskin.css` stylise; `static/src/js/routine_guide.js` fait défiler les résultats; le test est dans `tests/test_stock_notify.py`.
5. **Réalisation** — module mis à `19.0.1.2.0`, puis mise à jour Odoo avec `--update=stock_notify_website --test-enable --test-tags=/stock_notify_website`. La société reçoit ville « El Jadida » et téléphone `06 56 04 27 32`; le numéro cliquable devient `tel:0656042732`. Le SVG est stocké comme logo du site.
6. **Explication du code** — la liste blanche des objectifs mappe nettoyage, hydratation, sérums, solaire et corps vers les catégories du catalogue. `recommend_products` recherche les fiches publiées dans cette catégorie, filtre sur le budget maximum, trie par prix croissant et renvoie jusqu’à trois produits. Si rien ne rentre dans le budget, il explique l’écart et présente les options les moins chères. Le contrôleur valide les valeurs, impose CSRF sur le POST et ne crée aucune ligne de base.
7. **Vérification** — quatre tests Odoo réussissent. Sur l’instance fraîche 8073, `/`, `/shop`, `/contactus` et `/guide-routine` répondent HTTP 200; logo SVG et bundles CSS/JS répondent HTTP 200. GET formulaire puis POST CSRF valide « Hydrater »/250 DH renvoie trois produits. « Solaire »/150 DH montre le cas sans correspondance budget. Ville et numéro sont présents. Preuve : `data/odoo-runtime/guide-logo-tests.log`.
8. **Erreurs et solutions** — un premier accès public au footer a levé `AccessError` en lisant la fiche privée société. Le gabarit ne lit en sudo que les deux champs explicitement publiés : ville et numéro. Une instance Odoo plus ancienne peut garder un vieux routeur et bundle; l’instance 8073 a été relancée avec les dernières sources.
9. **Résultat final** — vitrine et guide fonctionnels, réponses non conservées, aucun prestataire d’IA externe appelé. Ce guide est un prototype de recommandation explicable à règles, pas un grand modèle de langage. Il ne fait aucune correspondance selon sensibilité/allergies car les ingrédients ne sont pas disponibles; aucun diagnostic ou conseil médical n’est affiché.
10. **À retenir pour la soutenance** — distinguer moteur de règles et IA générative; justifier la catégorie/prix comme seuls champs fiables; expliquer validation des entrées, CSRF, données publiques seulement et limitation médicale. Une IA générative nécessiterait une API, des coûts, consentement et politique de confidentialité.


## Fiche technique — Personnaliser les contacts et enrichir le guide (28 octobre)

1. **Objectif** — remplacer l’identité d’exemple par les coordonnées Alya Skin confirmées et donner des recommandations de catalogue contextualisées par les réponses de la visiteuse.
2. **Pourquoi ?** — les coordonnées génériques dégradaient la confiance; le guide à un seul choix ne permettait pas de croiser les intérêts d’une visiteuse.
3. **Prérequis** — addon `stock_notify_website`, base `alya_skin_dev`, catégories et produits publiés. Le catalogue contient noms, catégories, prix et images, mais ni INCI ni compatibilité par type de peau.
4. **Fichiers concernés** — `models/website.py` (identité/contact et rattachement des vues), `models/routine_guide.py` (profils, catégories, recherche), `controllers/routine_guide.py` (validation serveur), `views/routine_guide_templates.xml` (formulaire et résultats), `views/website_homepage.xml` (en-tête, homepage, footer et Contact), `static/src/css/alyaskin.css`, `static/src/js/routine_guide.js` (compteur dynamique), `tests/test_stock_notify.py`.
5. **Réalisation** — la société et son contact sont « Alya Skin », ville El Jadida, pays MA, téléphone 06 56 04 27 32 et courriel alyaskin@gmail.com. Les rues génériques explicitement fictives et le complément sont vidés; aucune rue n’est devinée. Le formulaire demande profil déclaré, une à trois préoccupations/catégories et budget.
6. **Explication du code** — liste blanche pour chaque champ empêche les valeurs arbitraires; le POST passe par CSRF et validation serveur. JavaScript compte les cases, bloque localement le quatrième choix et annonce le nombre à l’écran; le serveur reste l’autorité et refuse un POST qui dépasse trois. Le modèle recherche `website_published=True`, catégories choisies et prix, ordonne par `list_price,id`, puis affiche au plus quatre articles. Un profil ne devient pas un filtre de sûreté sans attributs structurés de compatibilité. Les choix restent dans la requête et ne sont pas conservés.
7. **Vérification** — mise à jour du module v19.0.1.3.0; 5 tests réussis, 0 échec/erreur; GET des quatre pages publiques = 200; POST avec jeton CSRF, peau mixte, hydratation + solaire, plafond 250 DH = 200 et quatre cartes. SQL confirme les coordonnées et l’absence de rue.
8. **Erreurs et solutions** — une instance Odoo restée ouverte sur l’ancien contrôleur pouvait afficher les anciennes routes ou templates. Une nouvelle instance de vérification sur 8074 a chargé le registre et les vues actualisées. L’ancien port 8073 n’est pas utilisé comme preuve finale.
9. **Résultat final** — logo, contacts cohérents et guide de sélection à plusieurs catégories disponibles. Ce n’est pas une IA générative ni une recommandation dermatologique. L’AAD rappelle que même un produit choisi selon le type de peau peut provoquer une réaction; le site recommande de vérifier les informations du produit et d’obtenir un avis professionnel en cas de doute : https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products/ .
10. **À retenir pour la soutenance** — distinguer personnalisation de parcours (profil déclaré + catégories + prix) d’une compatibilité cosmétique documentée (INCI, allergènes, tests). Pour la seconde, enrichir les fiches et obtenir une validation métier avant toute règle.
