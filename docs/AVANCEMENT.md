# Avancement — Alya Skin

**Mise à jour :** 28 octobre 2026 — **Jour :** 1/7 — **Cible :** Odoo 19 Community natif sur macOS Apple Silicon.

**État :** l’installation Odoo préexistante démarre; les applications standard, les deux modules Alya et les données de démonstration sont présents sur la base dédiée `alya_skin_dev`.

**Mise à jour du 2 novembre 2026 :** plateforme alignée sur le cahier des charges v1.0; 44 tests, 0 échec; parcours achat → rapport vérifié dans le navigateur. Voir `CONFORMITE_CAHIER_DES_CHARGES.md`. Restent à fournir : clés Anthropic et Google Places, passerelle de paiement réelle, SMTP, `wkhtmltopdf` en production et revue juridique.

## Réalisé et vérifié

- Cahier des charges PDF lu (12 pages) et consignes récentes arbitrées : Odoo 19 et installation native priment sur la version 20 et Docker mentionnés dans le PDF.
- Sources Odoo 19 déjà présentes dans `/Users/safaaouard/odoo19/odoo`, branche 19.0; virtualenv Python 3.12.15.
- `odoo-bin --version` retourne Odoo Server 19.0; `--help` termine avec le code 0.
- PostgreSQL 15.19 est accessible sur 127.0.0.1:5432; cette version satisfait Odoo 19 (minimum PostgreSQL 13 selon la documentation officielle).
- Démarrage local vérifié : GET `/web/login` a répondu HTTP 200.
- Base séparée `alya_skin_dev` créée; `tp_odoo` n’est pas la base Alya et n’a pas été supprimée.
- Applications installées : `account`, `crm`, `purchase`, `sale_management`, `stock`, `website_sale`, `l10n_ma` et `payment_demo` (prestataire de paiement factice en mode test, activé uniquement sur la base Alya).
- `smart_replenishment` et `stock_notify_website` installés; onze tests Odoo passent (8 méthodes smart sélectionnées et 3 notifications).
- Données fictives chargées : 8 CSV, 7 catégories, 5 fournisseurs, 20 clients, 37 produits Alya illustrés, 53 références fournisseur et stocks initiaux. Six commandes ont livré 33 produits distincts; l’ABC classe les 37 produits (18 A, 9 B, 10 C).
- Société Alya Skin configurée à Fès en MAD; interface française; inventaire du plan marocain : 51 comptes et quatre taxes.

## État des livrables

| Élément | État | Prochaine vérification |
|---|---|---|
| Installation Odoo 19 | Démarrage vérifié | Relancer pour la recette métier |
| Base `alya_skin_dev` | Créée et isolée | Continuer exclusivement sur cette base |
| Applications standard | Installées | Exercices ventes, achats, facturation et web |
| `smart_replenishment` | Installé; suite personnalisée : 12 tests, 0 échec/erreur dans le dernier résultat | Historique, recalcul, classes A/B/C, RFQ, achat et réapprovisionnement vérifiés; route PDF ReportLab authentifiée HTTP 200; action QWeb-PDF native toujours dépendante de wkhtmltopdf |
| `stock_notify_website` | Installé; 3 tests réussis | Fiche épuisée, POST CSRF, mise en file et erreur/réessai vérifiés |
| Données de démonstration | Importées | Six commandes livrées, dont 33 références distinctes |
| Documentation | Créée | Mettre à jour les preuves et commandes au fil de la recette |
| SMTP | Non confirmé | Ne pas déclarer de réception e-mail sans preuve |
| `wkhtmltopdf` | Absent du PATH | Action PDF QWeb d’Odoo bloquée; wkhtmltopdf absent, aucune installation système effectuée. Fiche PDF alternative générée avec ReportLab déjà présent dans le virtualenv. |

## Fiscalité de démonstration

La localisation `l10n_ma` effectivement installée fournit des taxes à 15 % (vente/achat) et des taxes d’exportation/importation à 0 %. Des taxes Alya à 20 %, nommées « simulation Alya Skin », ont été ajoutées et liées au catalogue sans remplacer les taxes de localisation. Ce réglage suit le cahier pédagogique et n’est pas un avis fiscal.

## Données et incidents à connaître

- `tp_odoo` existait avant le projet et doit rester distincte. Une première instance lancée sans base explicite a sélectionné cette base et son entretien automatique Odoo a purgé des lignes internes temporaires `ir.cron.progress`; aucune donnée métier n’a été volontairement modifiée. Tous les lancements suivants doivent spécifier `--database=alya_skin_dev`.
- Une archive partielle Odoo 20 (~174 Mo) et un virtualenv du premier cadrage sont conservés, non utilisés et ignorés par Git; ils ne sont pas supprimés conformément à la consigne de préservation.
- `scripts/odoo_cli_sandbox.py` adapte uniquement l’énumération de processus pour les commandes d’administration mono-processus lorsque macOS interdit `psutil` dans ce bac à sable. Pour une consultation UI seule, ajouter `--max-cron-threads=0`; un démarrage Odoo standard exécute aussi les tâches de maintenance et leur nettoyage interne.

## À terminer

Le parcours web S00009 est maintenant confirmé (`sale`) et visible par le compte portail depuis `/my/orders` (HTTP 200); le paiement est `payment_demo`, sans débit, et le courriel demeure différé. Les scénarios d’achat/vente, lots/péremption, notifications et ABC sont vérifiés. La paire dump/filestore a été restaurée avec succès dans la base distincte `alya_skin_restore_check_20261028`, qui est conservée. Le 28 octobre, la boutique et le formulaire de connexion ont aussi été observés visuellement; les vues internes principales des deux modules ont été contrôlées visuellement, y compris produit, fournisseur, assistant RFQ, liste/pivot/graphe ABC et notifications. L’accès à Paramètres est refusé au rôle responsable de stock; aucune élévation de droits n’a été faite. Restent le moteur QWeb-PDF natif (wkhtmltopdf absent), la livraison SMTP réelle et la finalisation de la soutenance. La fiche PDF est utilisable depuis le bouton produit via une route authentifiée ReportLab; sa réponse HTTP 200 a été vérifiée.

### Parcours eCommerce et sauvegarde — 28 octobre

- Installation de l’application standard `payment_demo` sur `alya_skin_dev` uniquement; fournisseur test publié, aucune transaction réelle ni débit. Le transport standard gratuit est publié pour la démonstration.
- Parcours web HTTP anonyme avec panier ALY-001, adresse fictive `.example.invalid`, livraison gratuite et paiement test. La transaction S00009 est `done`, et le post-traitement standard a confirmé la commande en état `sale` avec un courriel différé.
- L’authentification HTTP du compte client portail a réussi; S00009 apparaît dans `/my/orders` (HTTP 200). Les brouillons S00007 et S00008 sont conservés comme traces d’essais.
- Sauvegarde cohérente `data/backups/alya_skin_dev-20261028-1415.dump` + `data/backups/alya_skin_dev-filestore-20261028-1415.tar.gz`; restauration vérifiée dans `alya_skin_restore_check_20261028` avec 37 produits et 37 images, commande S00009, lot d’expiration, 37 lignes ABC et trois utilisateurs. Cette base copie est conservée, jamais supprimée.


### Compléments vérifiés — 28 octobre 2026

- Les 37 images génériques sont chargées en pièces jointes Odoo; les illustrations ne reproduisent aucun emballage de marque. Le jeu comporte huit CSV et `replenishment_settings.csv` définit les seuils manuels.
- `product_expiry` et son extension de dépendance ont été installés sur la base Alya. ALY-007 est suivi par lot `DEMO-ALY-007-LOT-001`; les 4 unités ont été reclassées sans variation nette de stock.
- Trois comptes de démonstration sont présents : Saffa/logistique (stock manager, gestion des lots, achats), Ibtissam/commercial (CRM, ventes, facturation, site web), et client portail du checkout. Les mots de passe aléatoires sont conservés dans `data/demo/DEMO_CREDENTIALS.txt` (ignoré par Git, mode 0600).
- Authentification HTTP du client portail réussie et commande S00009 visible dans `/my/orders`, HTTP 200.
- Suite précédente : 9 tests, zéro échec; suite après correctif ABC et contrôle ACL : 11 tests, zéro échec ni erreur; log `data/odoo-runtime/abc-access-tests.log`.
- Première exécution de tests avait exposé une erreur d’ordre de chargement; les tests smart utilisent le tag Odoo `post_install`, puis passent avec la suite complète.
- Contrôle final de la source : 33 fichiers Python analysés syntaxiquement, 10 XML et 2 manifestes valides; 8 CSV structurellement cohérents, 37 PNG présents; scripts compilés sans erreur. PostgreSQL confirme les deux modules installés, les 37 références `ALY-*`, la vente S00009 en `sale` et sa transaction `payment_demo` post-traitée. Le port 8069 était arrêté au dernier contrôle.
- Correctif ABC ajouté : lorsque le chiffre d’affaires de toute la période est nul, les produits sont désormais classés C; tests de frontières 80 % et 95 % ajoutés. Résultat Odoo après mise à jour des deux modules : `0 failed, 0 error(s) of 11 tests` (8 méthodes smart sélectionnées et 3 notifications), preuve historique `data/odoo-runtime/final-backoffice-tests.log`; la dernière suite est dans `data/odoo-runtime/pdf-route-tests.log` (12 tests, 0 échec/erreur).
- Le HTML QWeb est rendu (19 311 octets, titre et ALY-007 présents). `wkhtmltopdf` reste absent; son installateur macOS amont ne confirme pas Apple Silicon. En complément, `scripts/generate_replenishment_pdf.sh ALY-007` a généré `reports/Fiche-reapprovisionnement-ALY-007.pdf` avec ReportLab déjà installé dans le virtualenv Odoo. Le PDF alternatif fait une page et reprend les données live (stock 4, seuil 10, suggestion 6, critique); il ne transforme pas l’action QWeb-PDF native en action fonctionnelle.


### Revue visuelle back-office et correctif du cumul ABC — 28 octobre

Connexion vérifiée avec le compte local de démonstration Saffa; aucun identifiant n’est recopié dans ce document. Les menus Inventaire > Réapprovisionnement, la liste des produits et l’analyse ABC s’ouvrent. La liste présente 37 produits et les colonnes de demande, seuil, couverture, quantité suggérée, fournisseur et alerte. La vue ABC montre les 37 lignes et les vues liste, pivot et graphique. Cette inspection a montré un écart entre le tri des lignes à revenu égal et l’ordre de cumul calculé. Le modèle et la vue liste affichent désormais les lignes par cumul croissant (`cumulative_revenue asc, id`), ce qui aligne le tableau sur le rang calculé. La vérification visuelle confirme les cumuls monotones, y compris pour les revenus égaux; le test d’intégration compare chaque cumul à la somme courante. Mise à jour et suite Odoo historique : 11 tests, 0 échec, 0 erreur; la suite la plus récente inclut PDF : 12 tests, 0 échec/erreur.


### Fiche PDF locale — 28 octobre 2026

Le module `smart_replenishment/report/pdf_generator.py` compose le PDF depuis l’ORM. Le bouton de fiche produit appelle une route HTTP `auth="user"`; le script `scripts/generate_replenishment_pdf.sh` utilise le même générateur sans écriture métier. La commande `sh scripts/generate_replenishment_pdf.sh ALY-007` a produit un PDF A4 d’une page pour ALY-007. Les données extraites du flux PDF confirment le titre, la référence, le stock 4,00, le seuil 10,00, la suggestion 6,00, l’alerte Critique et le fournisseur Import K-beauty; la ponctuation est française. La route sert directement le document depuis l’interface Odoo; le moteur QWeb PDF reste distinct et indisponible faute de `wkhtmltopdf`. L’ouverture de l’aperçu graphique n’était pas disponible dans le bac à sable, donc le contrôle de mise en page est fondé sur le contenu PDF, la page A4 unique et la géométrie ReportLab.


### Bouton PDF intégré au produit — 28 octobre 2026

- Le bouton « Fiche PDF » est ajouté à la fiche produit stockable dans `custom_addons/smart_replenishment/views/replenishment_views.xml`. Il est visible aux utilisateurs stock et ouvre la route `/smart_replenishment/replenishment-pdf/<id>`.
- Le contrôleur `custom_addons/smart_replenishment/controllers/main.py` exige une session utilisateur (`auth="user"`), refuse les produits absents/non stockables et vérifie le droit de lecture sur la fiche avant génération. Le générateur commun est `custom_addons/smart_replenishment/report/pdf_generator.py`.
- Test direct sur `alya_skin_dev` : connexion du compte local logistique, recherche de ALY-007 puis GET de la route. Résultat observé : HTTP 200, `application/pdf`, 2 662 octets, signature `%PDF-` et terminaison `%%EOF`. Une copie de preuve est `reports/Fiche-reapprovisionnement-ALY-007-route.pdf`. Aucun secret n'est consigné dans le log.
- Le bouton utilise ReportLab déjà installé dans le virtualenv Odoo. Le rapport QWeb PDF natif demeure séparé et requiert `wkhtmltopdf`, absent de cet environnement; aucune installation de paquet système n'a été faite.
- Suite Odoo après mise à jour des deux modules : `0 failed, 0 error(s) of 12 tests`; preuve `data/odoo-runtime/pdf-route-tests.log`. Contrôle statique : 38 fichiers Python analysés AST, 10 XML et 2 manifestes validés, `sh -n` réussi.


### Refonte de la boutique Alya Skin — 28 octobre 2026

- Constat observé : la page d’accueil `/` contenait une structure vide (`oe_empty`), le site s’appelait « My Website » et le pied de page affichait le contenu générique Odoo.
- Le module existant `stock_notify_website` porte désormais une personnalisation du site, sans ajouter un troisième module : accueil français responsive, identité Alya Skin, produit phare ALY-007, quatre produits publiés, navigation vers `/shop`, pied de page français et métadonnées d’accueil. La grille et les images sont alimentées par les produits publiés de la base.
- Fichiers : `custom_addons/stock_notify_website/views/website_homepage.xml`, `static/src/css/alyaskin.css`, `models/website.py`, manifeste version `19.0.1.1.0`. Le petit modèle `website.py` attache la vue à la page d’accueil spécifique déjà créée par l’assistant de configuration Odoo, renomme le site et remplace seulement les métadonnées encore génériques.
- Mise à jour du module et tests : 3 tests `stock_notify_website`, 0 échec, 0 erreur; log `/private/tmp/alya-site-refresh-tests.log`. Vérification HTTP de la nouvelle instance locale sur le port 8072 : accueil 200, titre SEO Alya Skin, bloc hero présent, quatre fiches produits, footer de marque, bundle CSS 200 avec règles Alya Skin, image produit 200; `/shop` 200 avec la même feuille CSS.
- **Redémarrage requis sur le port habituel :** le processus déjà ouvert sur 8069 a été lancé avant la modification du manifeste et sert encore l’ancien hash CSS. Il faut l’arrêter dans le terminal qui l’a lancé (`Ctrl+C`), puis relancer Odoo avec la commande du `GUIDE_INSTALLATION_MAC.md`; ensuite recharger la boutique avec `⌘⇧R`. La version mise à jour est actuellement vérifiée sur `http://localhost:8072/`.


### Coordonnées El Jadida, logo et guide de choix — 28 octobre 2026

À la demande de l’utilisatrice, l’adresse affichée passe de Fès à **El Jadida, Maroc** (aucune rue n’a été donnée) et le téléphone de la société est **06 56 04 27 32**. Ces valeurs sont enregistrées sur la fiche société, reprises dans le footer et la page de contact; le téléphone est cliquable sur mobile. Le site utilise le logo vectoriel Alya Skin dans son en-tête.

Le lien « Trouver ma routine » ouvre `/guide-routine`. Le guide demande un objectif cosmétique et un budget, puis filtre les produits publiés par catégorie Odoo et prix. Analyse du catalogue : 37 articles publiés, catégories Nettoyants et toniques (8), Sérums et essences (6), Hydratants et crèmes (10), Solaire (5), Corps et mains (6), Cheveux (1), Coffrets (1). Le catalogue n’a pas de données d’ingrédients structurées; le guide n’affirme donc pas qu’un produit convient à une peau sensible ou à une pathologie. Les réponses ne sont pas conservées et aucun service d’IA externe n’est appelé. C’est un prototype explicable à règles, pas un chatbot génératif.

Module `stock_notify_website` version `19.0.1.2.0`; mise à jour avec 4 tests, 0 échec, 0 erreur. Test HTTP sur l’instance fraîche `http://localhost:8073/` : accueil, boutique, contact et guide renvoient 200; logo SVG 200; CSS 200; POST CSRF du guide avec objectif hydratation et budget 250 DH renvoie 200 et trois produits; El Jadida et le téléphone apparaissent. Preuve `data/odoo-runtime/guide-logo-tests.log`.

Le processus antérieur sur 8069 ne peut pas être arrêté depuis le bac à sable; l’ancien processus de 8072 ne charge pas le nouveau contrôleur. Aperçu vérifié sur 8073. Pour revenir au port habituel, fermer les processus Odoo depuis leurs terminaux, puis relancer une seule instance 8069 selon le guide Mac et recharger avec `⌘⇧R`.

### Identité complète et questionnaire approfondi — 28 octobre 2026

La société et son partenaire sont désormais « Alya Skin »; coordonnées société : El Jadida, Maroc, 06 56 04 27 32, alyaskin@gmail.com. Le texte de rue universitaire/fictif et son complément sont retirés. Aucune rue n’a été inventée. Le footer, l’en-tête, la page Contact et la confirmation de contact utilisent les coordonnées de la société avec liens téléphone et e-mail.

Le questionnaire `/guide-routine` demande maintenant un profil auto-déclaré (sec, gras, mixte, normal, sensible/réactif, incertain), une à trois catégories d’intérêt et un budget. Il affiche jusqu’à quatre produits publiés, triés par prix, en croisant les catégories et le plafond. Le profil cutané est affiché mais ne prétend pas calculer une compatibilité individuelle : aucune donnée INCI ou critère d’adéquation n’existe dans le catalogue. Pas d’API générative et pas de stockage des réponses. Module `stock_notify_website` version `19.0.1.3.0`.

Le formulaire affiche aussi un compteur dynamique des choix, désactive les cases restantes après trois sélections et le serveur refuse tout POST qui dépasse la limite.

**Vérifications effectuées** : upgrade du module dans `alya_skin_dev`; 5 tests Odoo, 0 échec, 0 erreur; GET accueil, boutique, contact, confirmation et guide HTTP 200 sur instance fraîche 8074; les trois coordonnées génériques ont disparu de ces pages. GET+POST CSRF avec profil mixte, hydratation+solaire et budget 250 DH HTTP 200, 4 cartes rendues; un POST à quatre thèmes est refusé. Données société relues directement dans PostgreSQL. Preuves : `data/odoo-runtime/alyaskin-final-identity-guide-tests.log` et `alyaskin-final-identity-guide-http.log`. L’instance à jour de prévisualisation répond sur `http://localhost:8074/`.


## Nouvelle étape — Guide photo premium et catalogue enrichi (1er novembre 2026)

Le module `stock_notify_website` est maintenant en version `19.0.1.4.0`. Une page `/guide-routine-premium` complète le guide gratuit : import JPEG/PNG jusqu’à 10 Mo, accord explicite d’envoi, analyse côté serveur par DermIQ, affichage des métriques renvoyées et suggestion de catégories par règles simples (scores inférieurs à 70 pour quelques indicateurs documentés par le fournisseur, plus les catégories choisies). La photo n’est pas enregistrée dans Odoo. L’interface marque le résultat comme estimatif, non médical; le tarif « 50 DH » est une étiquette de démonstration, sans encaissement ni facture réelle.

La clé se configure en administrateur dans Paramètres > Alya Skin. Elle est conservée dans `ir.config_parameter`, jamais dans le dépôt ou les journaux. Une clé fournie dans le chat a été utilisée pour vérifier l’authentification; elle doit être révoquée puis remplacée par une clé neuve dans Odoo. La requête d’authentification de contrôle a renvoyé HTTP 404 pour un identifiant de résultat volontairement inexistant (attendu si la clé est valide); aucun crédit d’analyse n’a été consommé. L’analyse de bout en bout d’une vraie photo reste à faire avec une image de test et consomme un crédit.

Le catalogue de démonstration passe de 37 à 49 produits avec 12 références Alya Skin fictives, leurs 12 illustrations originales, prix en DH, coûts, fournisseurs et stocks initiaux. Toutes sont explicitement nommées « de démonstration ». `scripts/load_demo_data.py` préserve maintenant l’adresse société configurée au lieu de réimposer Fès et une rue fictive lors d’un import répété.

**Recette** : 6 tests du module, 0 échec/erreur; pages `/`, `/guide-routine` et `/guide-routine-premium` HTTP 200 sur l’instance fraîche 8075; auth DermIQ vérifiée sans analyse; SQL catalogue = 49. Aucun paiement réel n’est activé.


## Correctif timeout DermIQ — 1er novembre 2026

Après retour d’erreur utilisateur (timeout lecture à 30 s pendant `POST /v1/analyze`), le journal HTTP a montré une requête premium de 30,103 s, cohérente avec le délai configuré avant l’ID d’analyse. Le fournisseur documente aussi `POST /v1/analyze/quick` pour les scores seuls. Le service utilise maintenant cet endpoint, accepte une réponse immédiate ou une tâche 202, allonge le délai d’envoi à 90 s et interroge l’ID jusqu’à 90 s. En cas de timeout ambigu après l’envoi, l’interface dit de vérifier le tableau de bord DermIQ avant de recommencer, afin d’éviter une seconde consommation de crédit. Aucun nouvel appel photo n’a été lancé pendant le correctif.

Upgrade et tests : 6 tests, 0 échec/erreur; accueil et guide premium HTTP 200 sur 8075. Sources à jour : documentation API DermIQ décrit `analyze/quick` et `results/:id`; preuve locale `data/odoo-runtime/dermiq-timeout-fix-tests.log`. Une analyse réelle reste à vérifier avec une photo, car le timeout antérieur peut déjà avoir créé une tâche côté fournisseur.
### Conseiller local indépendant — 1er novembre 2026

- Le parcours `/guide-routine-premium` a été remplacé par un conseiller Alya autonome : profil auto-déclaré, préoccupations (1–3), budget, étapes matin/soir et produits du catalogue. La route n’appelle pas DermIQ et ne reçoit pas de photo.
- Module version 19.0.1.4.5; 8 tests Odoo passent (0 échec, 0 erreur). La page premium et la boutique répondent HTTP 200 sur 8075.
- La routine reste basée sur les préoccupations déclarées; le contrôle photo local mesure le format et la luminosité seulement, sans reconnaître de problème cutané. Une classification d’image réelle reste à développer et valider sur un dataset adapté.

### Caméra locale et recherche dermatologique — 1er novembre 2026

- Capture webcam après autorisation ou import JPG/PNG. Le navigateur contrôle le format et la luminosité moyenne; la photo reste locale et n’est pas envoyée au serveur.
- Recherche de dermatologues par ville/province ou géolocalisation, ouvrant Google Maps. Les fiches et notes viennent de Maps; Alya n’héberge pas d’annuaire et ne valide pas les médecins. La localisation n’est transmise qu’après autorisation et clic sur le lien Maps.
- Vérification de page HTTP 200 avec les commandes caméra/import/GPS/Maps et bundle JavaScript contenant le contrôle de luminosité et le lien Maps. Huit tests Odoo : zéro échec/erreur; preuve `data/odoo-runtime/camera-maps-tests.log`.

