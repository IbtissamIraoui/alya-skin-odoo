# Plan de tests et recette

## Règle de preuve

Un scénario est marqué réussi seulement après son exécution sur la base Alya dédiée et l’enregistrement d’un résultat observable. La dernière exécution sur Alya vérifie 12 tests : 0 échec et 0 erreur; voir `data/odoo-runtime/pdf-route-tests.log`. Les contrôles couvrent les niveaux d’alerte, les activités, la RFQ, le score fournisseur, les classes ABC et les droits en lecture seule.

## Tests automatiques requis — smart_replenishment

| ID | Contrôle | Résultat attendu |
|---|---|---|
| SR-01 | Les quantités font passer le produit de normal à attention puis critique | Niveau et champs calculés cohérents avec les règles |
| SR-02 | Une activité est créée lors du changement de niveau | Une seule activité tant que le niveau reste identique |
| SR-03 | L’assistant crée une RFQ avec fournisseur choisi et quantité calculée | Fournisseur correspondant au meilleur score; quantité correcte |
| SR-04 | Fournisseur sans historique | Score de 50/100 sur chaque critère |

## Scénarios manuels du cahier des charges

| ID | Scénario | Résultat attendu |
|---|---|---|
| E2E-01 | Opportunité, devis, commande, livraison, facture, paiement | Réussi : opportunité liée à DEMO-ALYA-01; facture `FAC/2026/00001` payée |
| E2E-02 | Recalcul sur produit à faible stock | Réussi partiellement : niveaux, seuils et suggestions visibles sur le produit ALY-007; onglet de réapprovisionnement personnalisé contrôlé avec stock 4, seuil 10, suggestion 6 et niveau critique |
| E2E-03 | Exécution de la tâche planifiée | Réussi partiellement : cron appelé et valeurs enregistrées; activité « Réapprovisionnement : Critique » visible sur ALY-007; la répétition réelle de la planification horaire n’a pas été attendue |
| E2E-04 | Liste de réapprovisionnement | Réussi : menu, liste et vue produit ouverts; 37 références et indicateurs visibles; modes liste et graphique contrôlés |
| E2E-05 | Assistant de RFQ | Réussi : test auto contrôle fournisseur/quantité; RFQ ALY-006 créée par le wizard |
| E2E-06 | Confirmer achat et réception | Réussi : réception de 5 unités, facture fournisseur payée; alerte critique → attention |
| E2E-07 | Commande eCommerce en navigation privée | Réussi avec réserve : panier, adresse fictive, livraison gratuite, paiement `payment_demo`; transaction `done`, commande S00009 `sale`, compte portail voit la commande sur `/my/orders` (HTTP 200). Courriel différé; aucun débit ni SMTP réel. |
| E2E-08 | Demande de retour en stock puis réapprovisionnement | Réussi : fiche épuisée HTTP 200, POST CSRF succès, puis demande `notified` et mail `outgoing`; livraison SMTP non vérifiée |
| E2E-09 | Analyse ABC et rapport PDF | 37 produits classés A/B/C (18/9/10; produits sans vente en C); liste triée par cumul avec test de cohérence, pivot total 8 901 DH et graphique ouverts; contenu HTML rendu (19 Ko, titre et référence présents). PDF ReportLab intégré testé HTTP 200; QWeb natif limité par absence de `wkhtmltopdf` |

Les indicateurs reposent sur six commandes fictives confirmées et 33 références livrées. Vente/achat sont terminés. S00009 est confirmée par le post-traitement Odoo standard et visible dans le portail client, HTTP 200.

## Vérifications transverses

- Syntaxe Python, manifestes et XML.
- Access rights et règles d’accès aux données.
- Installation de chaque module sur la base Alya.
- Planification horaire des indicateurs et 15 minutes pour les notifications.
- E-mail non envoyé si SMTP absent : examiner la file Odoo.
- Sauvegarde exportée et indexée; restaurer sur une base distincte avant de déclarer la reprise vérifiée.
- Le rapport QWeb est installé et son HTML rendu; `wkhtmltopdf` manque et aucune compatibilité Apple Silicon native n’est confirmée. Le bouton PDF ReportLab du module est opérationnel; cela ne valide pas le rendu QWeb natif.

## Journal des résultats

| Date | Test | Résultat | Preuve |
|---|---|---|---|
| 2026-10-28 | Odoo 19 --version / --help | Réussi | Odoo Server 19.0; code de sortie --help 0 |
| 2026-10-28 | GET /web/login | Réussi | HTTP 200 |
| 2026-10-28 | `smart_replenishment` | Réussi | Six méthodes finales (dont quatre exigences); 0 échec, 0 erreur |
| 2026-10-28 | `stock_notify_website` | Réussi | Trois méthodes finales; 0 échec, 0 erreur |
| 2026-10-28 | Import des données de démo | Réussi | 7 catégories, 5 fournisseurs, 20 clients, 37 produits Alya, 53 fournisseurs-produit |
| 2026-10-28 | Cohérence MAD / stock / localisation | Réussi | MAD actif; stocks initiaux des 37 produits contrôlés; 51 comptes et 4 taxes de `l10n_ma` |
| 2026-10-28 | Six ventes / mouvements terminés | Réussi | Six commandes Alya, 33 produits distincts livrés; valeurs quotidiennes calculées |
| 2026-10-28 | Analyse ABC | Réussi | 37 lignes; 18 A, 9 B, 10 C; produits sans vente inclus en C |
| 2026-10-28 | Boutique | Réussi partiellement | GET `/shop` 200; fiche épuisée 200 après correctif; POST CSRF et message de succès vérifiés |
| 2026-10-28 | Notification retour en stock | Réussi | Cron : demande `notified`, mail id 1 en état `outgoing`; réception SMTP inconnue |
| 2026-10-28 | Sauvegarde PostgreSQL + filestore | Réussi | Dump/filestore horodatés 14:15, index lu; copie restaurée dans `alya_skin_restore_check_20261028`, contenu Odoo contrôlé |
| 2026-10-28 | Action PDF QWeb Odoo | Bloqué | `wkhtmltopdf` absent du PATH; aucune installation système autorisée/lancée |
| 2026-10-28 | Vente, CRM, facture et paiement | Réussi | `DEMO-ALYA-01`; opportunité reliée; facture `FAC/2026/00001` réglée via journal Banque |
| 2026-10-28 | RFQ, achat, réception et paiement fournisseur | Réussi | `DEMO-ALYA-BUY-01`; facture `FACTU/2026/10/0001` réglée; stock ALY-006 5→10; alerte critique→attention |
| 2026-10-28 | Suite personnalisée après améliorations | Réussi (historique) | Une exécution intermédiaire avait 8 méthodes; la suite avant correctif ABC en comptait 9 |
| 2026-10-28 | Images et jeu CSV | Réussi | 8 CSV et 37 images chargées dans les fiches produits Alya |
| 2026-10-28 | Paiement de boutique | Réussi avec réserve | Transaction S00009 `done`, commande `sale`; mode `payment_demo`; courriel reporté; pas de débit ni SMTP |

| 2026-10-28 | Portail client | Réussi | Authentification du compte fictif et commande S00009 visible dans `/my/orders`, HTTP 200 |
| 2026-10-28 | Lots et péremption | Réussi | `product_expiry` installé; lot ALY-007 créé, quantité 4 conservée |
| 2026-10-28 | Comptes par rôle | Réussi | Deux comptes internes, un portail; accès vérifiés, rapport ABC en lecture seule pour stock |
| 2026-10-28 | Restauration PostgreSQL + filestore | Réussi | Base `alya_skin_restore_check_20261028`: 37 produits/images, lot, vente/payments, portail et 37 lignes ABC |
| 2026-10-28 | Suite Odoo après correctif ABC et tri de cumul | Réussi | 11 tests au total, 0 échec, 0 erreur; log `data/odoo-runtime/abc-cumulative-order-tests.log` |
| 2026-10-28 | Modèle rapport HTML | Réussi | `_render_qweb_html` a rendu 19 311 octets avec le titre et ALY-007; l’export PDF Odoo demeure bloqué par le moteur absent |

| 2026-10-28 | Revue visuelle back-office | Réussi partiellement | Réapprovisionnement, ABC liste/pivot/graphe, assistant RFQ, onglet produit, score fournisseur, liste/formulaire des notifications vérifiés; Paramètres refusés au rôle stock (groupe Administrateur). |


### Génération alternative de la fiche PDF — 28 octobre 2026, 16:17

Le virtualenv Odoo contient ReportLab. Pour livrer une fiche utilisable sans installer de paquet système, `scripts/generate_replenishment_pdf.py` interroge le produit choisi dans l’ORM; le wrapper `sh scripts/generate_replenishment_pdf.sh ALY-007` lance ce script sur la seule base Alya. Le PDF `reports/Fiche-reapprovisionnement-ALY-007.pdf` est au format A4, une page, 2 759 octets. En-tête, valeurs et pied de page ont été contrôlés dans le contenu décompressé du PDF : ALY-007, stock 4,00, seuil 10,00, suggestion 6,00, alerte Critique, fournisseur Import K-beauty et page 1. La table est dans les marges A4 selon ses dimensions ReportLab. Le bac à sable a refusé `qlmanage` et Chrome headless s’est terminé en erreur, donc aucune inspection graphique finale n’a été obtenue. Cette fiche est un export alternatif; l’action de rapport QWeb-PDF Odoo a toujours besoin de wkhtmltopdf et n’est pas déclarée résolue. La commande lit seulement les données et ne crée aucun changement métier.


## 28 octobre 2026 — Intégration et vérification de la fiche PDF

**Objectif.** Rendre la fiche de réapprovisionnement accessible depuis l'interface Odoo, avec le même contenu que le générateur local.

**Modifications.** Ajout de `report/pdf_generator.py` et `controllers/main.py`, imports du module, méthode d'action sur `product.template`, bouton `Fiche PDF` dans la fiche produit. Le premier essai d'héritage XML ciblait `//header`, absent de la vue parente; Odoo a rejeté cette vue. Correction : insertion avant le bouton existant `action_open_documents`, puis mise à jour des modules réussie.

**Vérification.** Authentification HTTP avec un compte local stock, sélection d'ALY-007 par XML-RPC, GET de `/smart_replenishment/replenishment-pdf/<id>` : HTTP 200, `application/pdf`, 2 662 octets et marqueurs PDF valides. Test Odoo : 12 tests annoncés, 0 échec et 0 erreur. Analyse statique : 38 Python, 10 XML, 2 manifestes valides; shell `sh -n` réussi.

**Limite.** Ceci est un PDF ReportLab fourni par une route sécurisée du module; l'impression PDF QWeb native continue d'exiger `wkhtmltopdf`. Aucun serveur SMTP ou paquet système n'a été configuré.


## 28 octobre 2026 — Refonte de l’accueil et de l’identité du site

**Objectif.** Transformer la page d’accueil vide et le thème générique en vitrine Alya Skin soignée, avec un chemin évident vers les produits.

**Fichiers.** `custom_addons/stock_notify_website/views/website_homepage.xml` définit le hero, les quatre produits publiés, le pied de page et le nom de site. `static/src/css/alyaskin.css` fournit la palette prune, rose poudré et sable avec adaptations mobile. `models/website.py` met à jour l’identité et les métadonnées et attache la vue au véritable enregistrement de page d’accueil propre au site. Le manifeste référence les assets frontend et passe en `19.0.1.1.0`.

**Décisions.** L’accueil est construit dans l’addon website déjà autorisé afin de conserver les deux modules personnalisés. Les produits et leurs images proviennent des fiches déjà publiées, sans dupliquer des données. Le texte ne promet pas de livraison ou de service qui ne serait pas configuré.

**Vérification.** Upgrade `stock_notify_website` sur `alya_skin_dev` : 3 tests, 0 échec, 0 erreur. Instance HTTP fraîche au port 8072 : accueil 200, titre « Parapharmacie et soins beauté à Fès | Alya Skin », hero présent, quatre cartes, footer français, CSS 200 contenant les règles Alya Skin, image produit 200; `/shop` 200. Le copyright générique Odoo est absent du rendu.

**Incident d’environnement.** Le processus Odoo préexistant au port 8069 ne peut pas être arrêté depuis ce bac à sable (signal système refusé), et il conserve l’ancien bundle CSS malgré le nouvel HTML. L’instance fraîche du port 8072 valide le résultat complet; redémarrer le processus 8069 depuis le terminal qui l’a lancé, puis faire un rechargement forcé, pour voir la refonte à l’adresse habituelle.


## 28 octobre 2026 — Coordonnées, logo et guide intelligent

**Analyse du catalogue.** Les 37 produits publiés sont classés dans sept catégories : nettoyants/toniques 8, sérums/essences 6, hydratants/crèmes 10, solaire 5, corps/mains 6, cheveux 1 et coffrets 1. Les fiches fournissent catégories et prix, mais aucune donnée d’ingrédients structurée.

**Modifications.** `models/website.py` définit El Jadida et le numéro `06 56 04 27 32` sur la société et installe le logo SVG d’après `static/img/alyaskin-logo.svg`. Les métadonnées de la page d’accueil abandonnent Fès. Le hero et le footer exposent adresse et téléphone; le lien téléphone est utilisable sur mobile. `models/routine_guide.py` filtre le catalogue publié par objectif/catégorie et plafond de prix; `controllers/routine_guide.py` valide les valeurs permises et sert le formulaire CSRF `/guide-routine`; `views/routine_guide_templates.xml` rend la sélection et les limites; JS fait défiler vers les résultats. Le manifeste devient `19.0.1.2.0`.

**Nature de l’assistant.** Il s’agit d’un prototype de recommandation explicable à règles, et non d’un modèle génératif externe : priorité choisie → catégorie correspondante; budget → filtre des prix. Les réponses restent dans la requête et ne sont pas enregistrées. Le texte précise que l’outil n’analyse ni les ingrédients ni les allergies, et ne remplace pas un professionnel de santé. Une connexion à un vrai modèle LLM demanderait une API et une décision de confidentialité/coût séparée.

**Vérification.** Mise à jour du module : 4 tests, 0 échec, 0 erreur, dont test catégorie/budget. Sur l’instance fraîche 8073 : accueil, `/shop`, `/contactus`, `/guide-routine` tous HTTP 200; logo SVG et CSS HTTP 200; test réel GET formulaire puis POST avec CSRF, objectif hydratation/budget 250 DH : HTTP 200, recommandations rendues; numéro et El Jadida observables. Voir `data/odoo-runtime/guide-logo-tests.log`.

## 28 octobre 2026 — Personnalisation contact et guide élargi

**Demande utilisateur.** Remplacer les données génériques de l’entreprise par Alya Skin, El Jadida, le téléphone marocain et l’adresse réelle confirmée `alyaskin@gmail.com`; enrichir le guide de choix avec type de peau et préoccupations.

**Réalisation.** Le hook d’identité assure société/partenaire « Alya Skin », pays Maroc, ville, téléphone et e-mail. Il vide uniquement la rue explicitement fictive connue et le complément; aucune adresse de rue n’est créée. Footer, en-tête, page Contact et confirmation de contact rendent les coordonnées personnalisées. Le questionnaire recueille un profil parmi six réponses, une à trois catégories parmi cinq, et un budget; sélectionne jusqu’à quatre produits publiés dans ces catégories et indique le profil avec les limites de compatibilité. `stock_notify_website` passe en version `19.0.1.3.0`.

**Pourquoi ces limites ?** Le profil auto-déclaré répond à la demande de personnalisation, mais le catalogue ne contient ni liste INCI ni attributs de peau. Le code n’utilise donc pas le profil pour déclarer qu’un article convient à une peau sensible, ni n’émet de diagnostic. Le conseil d’essai prudent et d’avis professionnel en cas de réaction est cohérent avec les informations de l’American Academy of Dermatology : https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products/ .

**Vérification.** Upgrade Odoo et 5 tests : 0 échec / 0 erreur. GET `/`, `/shop`, `/contactus`, `/contactus-thank-you`, `/guide-routine` : 200 sur 8074; les données génériques sont absentes de tous les rendus. POST CSRF profil mixte + hydratation/solaire + 250 DH : 200 et 4 cartes; POST à quatre thèmes rejeté. SQL : Alya Skin, rue vide, El Jadida, 06 56 04 27 32, alyaskin@gmail.com, pays MA. Preuves dans `data/odoo-runtime/alyaskin-final-identity-guide-tests.log` et `alyaskin-final-identity-guide-http.log`.

**Incident corrigé.** Le premier rendu public du footer lisait directement `res.partner` et provoquait AccessError. Le QWeb utilise maintenant `sudo()` uniquement pour afficher la ville et le téléphone de la société publique.


## Nouvelle étape — Guide photo premium et catalogue enrichi (1er novembre 2026)

Le module `stock_notify_website` est maintenant en version `19.0.1.4.0`. Une page `/guide-routine-premium` complète le guide gratuit : import JPEG/PNG jusqu’à 10 Mo, accord explicite d’envoi, analyse côté serveur par DermIQ, affichage des métriques renvoyées et suggestion de catégories par règles simples (scores inférieurs à 70 pour quelques indicateurs documentés par le fournisseur, plus les catégories choisies). La photo n’est pas enregistrée dans Odoo. L’interface marque le résultat comme estimatif, non médical; le tarif « 50 DH » est une étiquette de démonstration, sans encaissement ni facture réelle.

La clé se configure en administrateur dans Paramètres > Alya Skin. Elle est conservée dans `ir.config_parameter`, jamais dans le dépôt ou les journaux. Une clé fournie dans le chat a été utilisée pour vérifier l’authentification; elle doit être révoquée puis remplacée par une clé neuve dans Odoo. La requête d’authentification de contrôle a renvoyé HTTP 404 pour un identifiant de résultat volontairement inexistant (attendu si la clé est valide); aucun crédit d’analyse n’a été consommé. L’analyse de bout en bout d’une vraie photo reste à faire avec une image de test et consomme un crédit.

Le catalogue de démonstration passe de 37 à 49 produits avec 12 références Alya Skin fictives, leurs 12 illustrations originales, prix en DH, coûts, fournisseurs et stocks initiaux. Toutes sont explicitement nommées « de démonstration ». `scripts/load_demo_data.py` préserve maintenant l’adresse société configurée au lieu de réimposer Fès et une rue fictive lors d’un import répété.

**Recette** : 6 tests du module, 0 échec/erreur; pages `/`, `/guide-routine` et `/guide-routine-premium` HTTP 200 sur l’instance fraîche 8075; auth DermIQ vérifiée sans analyse; SQL catalogue = 49. Aucun paiement réel n’est activé.


## Correctif timeout DermIQ — 1er novembre 2026

Après retour d’erreur utilisateur (timeout lecture à 30 s pendant `POST /v1/analyze`), le journal HTTP a montré une requête premium de 30,103 s, cohérente avec le délai configuré avant l’ID d’analyse. Le fournisseur documente aussi `POST /v1/analyze/quick` pour les scores seuls. Le service utilise maintenant cet endpoint, accepte une réponse immédiate ou une tâche 202, allonge le délai d’envoi à 90 s et interroge l’ID jusqu’à 90 s. En cas de timeout ambigu après l’envoi, l’interface dit de vérifier le tableau de bord DermIQ avant de recommencer, afin d’éviter une seconde consommation de crédit. Aucun nouvel appel photo n’a été lancé pendant le correctif.

Upgrade et tests : 6 tests, 0 échec/erreur; accueil et guide premium HTTP 200 sur 8075. Sources à jour : documentation API DermIQ décrit `analyze/quick` et `results/:id`; preuve locale `data/odoo-runtime/dermiq-timeout-fix-tests.log`. Une analyse réelle reste à vérifier avec une photo, car le timeout antérieur peut déjà avoir créé une tâche côté fournisseur.


## Diagnostic photo DermIQ — 1er novembre 2026

Le message générique provenait d’un statut `failed` retourné par l’API. Le modèle récupère désormais un motif fournisseur (`error`, `message` ou `detail`) nettoyé et tronqué, sans enregistrer les octets photo ni la clé. Avant l’envoi, le contrôleur vérifie les dimensions, applique l’orientation EXIF, convertit en JPEG RGB et retire ainsi les métadonnées. La page explique les conditions de prise de vue utiles (visage de face, net, bien éclairé, sans filtre).

Upgrade/tests : 6 tests Odoo, 0 échec/erreur; serveur frais sur 8075; GET accueil et page premium 200. Aucun appel API n’a été relancé afin de ne pas risquer de débiter un autre crédit. Au prochain essai, le message DermIQ devrait donner le motif retourné, s’il en fournit un.


## Capture photo depuis la caméra (1er novembre 2026)

Ajout d’une option « Ouvrir la caméra » au guide premium : le visiteur accorde l’accès depuis le navigateur, prévisualise le flux vidéo puis capture une image JPEG qui est sélectionnée dans le formulaire existant. L’import manuel reste disponible. Le flux est coupé après capture, fermeture de la caméra ou départ de la page. La caméra navigateur nécessite une origine sécurisée, ce qui inclut `localhost`, et le consentement utilisateur. Aucun flux n’est envoyé avant la soumission du formulaire avec le consentement DermIQ.

**Résultat modèle.** Développer un moteur de routine Alya est réaliste et peut combiner les métriques renvoyées par l’API, le questionnaire et le catalogue, avec des règles transparentes. Entraîner un classifieur fiable de maladies/affections cutanées à partir de zéro demande des données représentatives annotées et une validation spécialisée; cette version ne présente donc pas ses scores comme un diagnostic. Voir les recommandations de l’AAD sur les applications de diagnostic cutané : https://www.aad.org/public/fad/digital-health/apps .

**Vérification.** Odoo a chargé le module `19.0.1.4.3`; les six tests `stock_notify_website` réussissent (0 échec, 0 erreur). `/guide-routine-premium` et `/shop` répondent HTTP 200 sur le serveur local 8075. La caméra physique n’a pas été testée depuis l’environnement shell; il faut cliquer le bouton dans le navigateur et accepter sa demande d’accès. Aucune analyse DermIQ n’a été déclenchée.


## Remplacement de DermIQ par le conseiller local Alya (1er novembre 2026)

Après le timeout DermIQ signalé par l’utilisatrice, le parcours public `/guide-routine-premium` a été remplacé. Il ne réclame plus de photo, n’appelle aucun fournisseur et n’envoie plus de données. Le questionnaire demande le type de peau auto-déclaré, une à trois préoccupations cosmétiques et le budget. `advise_from_answers()` applique des correspondances lisibles vers les catégories du catalogue, compose des étapes matin/soir avec nettoyage, hydratation et protection solaire, puis recommande les produits publiés disponibles. Pour une peau déclarée sensible, il ajoute une note de prudence. Aucun diagnostic ni compatibilité ingrédients/allergies n’est affirmé.

Le nouveau conseiller est indépendant mais déterministe : ce n’est pas encore un réseau neuronal entraîné sur des photos. La future brique de vision nécessiterait un jeu de photos de visage adapté, des annotations fiables, une évaluation de données non vues et des résultats mesurés sur différentes carnations. Les jeux de dermoscopie tels que HAM10000 ciblent des lésions pigmentées photographiées en dermoscopie; ils ne constituent pas directement des selfies de peau pour une routine cosmétique ([description du jeu HAM10000](https://pmc.ncbi.nlm.nih.gov/articles/PMC6091241/)). Le transfer learning permet d’adapter un modèle pré-entraîné, mais ne remplace pas les données et la validation propres au besoin ([tutoriel officiel PyTorch](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html)). Les différences de performance selon la carnation sont documentées en dermatologie IA ([étude sur des images cliniques diverses](https://pmc.ncbi.nlm.nih.gov/articles/9374341/)).

**Vérification.** Upgrade `stock_notify_website` v19.0.1.4.4; huit tests sélectionnés, 0 échec/erreur. GET `/guide-routine-premium` et `/shop` = HTTP 200 sur le serveur frais `127.0.0.1:8075`. POST réel avec session et jeton CSRF = HTTP 200; résultat vérifié pour étapes matin/soir, nettoyant, SPF 30+ et produits catalogue. Preuve : `data/odoo-runtime/independent-advisor-tests.log`. L’ancien processus Odoo a été arrêté puis redémarré sur 8075 avec le module mis à jour.


## Caméra locale et recherche de dermatologues (1er novembre 2026)

Suite à la précision de l’utilisatrice, le formulaire autonome inclut à nouveau l’accès webcam après clic/autorisation et l’import JPG/PNG. JavaScript calcule dans le navigateur la luminosité moyenne et affiche l’aperçu. L’image n’est pas jointe au formulaire ni transmise à Odoo. Ce contrôle de qualité d’image n’identifie pas l’acné, les taches ou une maladie; le moteur de routine continue d’utiliser les préoccupations auto-déclarées.

Ajout d’une recherche de dermatologues par ville/province et par géolocalisation navigateur. La recherche ouvre une URL Google Maps; les fiches, avis et notes affichés sont fournis par Maps, pas vérifiés ou classés par Alya. Le navigateur demande l’autorisation de position, et le lien ne transmet la localisation qu’après clic explicite.

**Vérification.** Module v19.0.1.4.5; 8 tests, 0 échec/erreur. `/guide-routine-premium` HTTP 200 sur 8075; réponse HTML contient les actions caméra/import et recherche GPS; bundle front contient `getUserMedia`, contrôle local de luminosité et Maps. Preuve : `data/odoo-runtime/camera-maps-tests.log`. Test physique de caméra et géolocalisation non réalisable dans l’environnement shell; leur demande d’autorisation doit être acceptée dans le navigateur.


## Conseiller premium indépendant « Alya » — 2 novembre 2026

À la demande de l’utilisatrice, l’ancien conseiller premium DermIQ est remplacé par `custom_addons/alyaskin_ai_advisor`; le guide classique gratuit `/guide-routine` reste accessible. La page premium porte désormais le nom **Alya** et propose une analyse photo vendue 50 DH, accès après commande payée, lien à durée limitée, capture caméra/import, consentement explicite, cinq questions, routine issue du catalogue et du stock disponible, PDF et recherche facultative de dermatologues par Google Places (ou Maps sans clé).

Le nouveau module est indépendant de DermIQ. Son fournisseur par défaut est `Mock` et est clairement étiqueté comme démonstration; il ne prétend pas avoir analysé l’image. L’administrateur peut configurer Anthropic et Google Places dans Paramètres. La photo est validée et redimensionnée en mémoire, puis n’est pas attachée à Odoo. Les règles bloquent toute routine lorsque le résultat indique un signal d’orientation médicale. Les métadonnées cosmétiques des références sont explicitement marquées comme données de démonstration.

**Installation et correction.** L’installation a d’abord rencontré l’API Odoo 19 de localisation de fichiers modifiée; passage à `odoo.tools.file_path`. Ajout des ACL de lecture des taxonomies et du générateur PDF ReportLab.

**Vérification observée.** Mise à jour du module sur `alya_skin_dev`, puis 6 tests Odoo: 0 échec, 0 erreur (mock/schéma, rejet du diagnostic, images invalide/valide, achat non payé/expiration, classement des avis et PDF). HTTP 200 observé pour `/guide-routine-premium`, `/guide-routine` et `/shop` sur 8075; l’intitulé du conseiller gratuit renvoie vers l’analyse IA Alya Premium.

**À configurer et à vérifier.** Le paiement `payment_demo` de bout en bout suivi de la facture et du jeton n’a pas encore été simulé; les clés Anthropic et Places ne sont pas configurées; caméra et géolocalisation n’ont pas été testées avec consentement du navigateur. Le mode Mock fonctionne sans clé mais livre uniquement une réponse de démonstration, pas une analyse de la photo. L’usage d’Anthropic/Google Places dépend de clés administrateur et peut entraîner des frais fournisseur; ce chemin n’a pas été appelé pendant cette recette.


## Erreur 500 au clic d’achat Alya — 2 novembre 2026

Le journal Odoo de 8075 a identifié `AttributeError: 'website' object has no attribute 'sale_get_order'` dans `buy_analysis`. La méthode appartenait à une ancienne interface website_sale. Le contrôleur utilise désormais l’API d’Odoo 19 : `request.cart` ou `request.website._create_cart()`, puis ajoute la ligne avec `_cart_add`. Le même accès panier a été corrigé pour le bouton d’ajout de routine.

**Vérification.** Nouveau test `HttpCase` récupère le jeton CSRF de la page premium, envoie le formulaire d’achat, suit la redirection, et vérifie la page panier avec le service Alya. POST 303 puis GET panier 200. Suite module: 7 tests, 0 échec/erreur. Odoo a été redémarré sur `http://127.0.0.1:8075`; GET page premium répond HTTP 200.


## Mise en conformité avec le cahier des charges v1.0 — 2 novembre 2026

Le cahier des charges Alya Skin v1.0 (plateforme e-commerce et guide intelligent) a été comparé au code, exigence par exigence. La matrice complète est dans `docs/CONFORMITE_CAHIER_DES_CHARGES.md`. Le cahier cite Odoo 17 : le projet reste sur Odoo 19, déjà installé et recetté.

**Défauts corrigés, invisibles dans les tests précédents.**

- Un paiement confirmé ne donnait aucun accès : `_invoice_sale_orders` laisse la facture en brouillon et l’attribution exigeait une facture validée. L’accès ne dépend plus de la facturation.
- La confirmation de commande échouait sans `wkhtmltopdf`, car l’e-mail joint un PDF; S00009 n’avait réussi que grâce à un réglage temporaire d’un script. `sale.async_emails` et son cron sont désormais activés par le module. Les tests Odoo neutralisent le rendu PDF et ne pouvaient pas le voir.
- La capture caméra échouait : le script cherchait le champ fichier dans le mauvais bloc.
- Les contraintes `_sql_constraints` sont ignorées par Odoo 19 : remplacées par `models.Constraint`, présence vérifiée dans PostgreSQL.
- Une peau sensible ou incertaine n’obtenait aucun nettoyant ni sérum, et 12 produits n’avaient aucune métadonnée. Les eaux et toniques ne servent plus de nettoyant.
- Le guide gratuit proposait des produits épuisés.

**Ajouts.** Acceptation des conditions avant paiement et page `/alya/conditions`; une seule analyse par commande et redirection vers une analyse déjà payée; informations complémentaires (âge, routine, maquillage, ingrédients à éviter, ville); routine matin/soir conforme au cahier; fiches produit avec photo, description, disponibilité et ajout au panier; prix et stock relus à l’affichage; dermatologues par ville, avec distance, téléphone et source; rapport complet en ligne et en PDF; historique `/my/analyses-alya`, menu back-office et onglet produit; suppression des données et purge après 90 jours; questionnaire gratuit du cahier. DermIQ est retiré, y compris sa clé stockée.

**Vérification.** 44 tests Odoo, 0 échec, 0 erreur (`data/odoo-runtime/cahier-premium-tests.log`). Parcours réel dans le navigateur sur 8075 : guide gratuit; achat S00044 avec `payment_demo`; facture validée; second achat redirigé; photo, questionnaire et rapport; PDF de 2 pages; panier; recherche par ville avec repli Maps; affichage 375 px sans débordement; suppression puis lien fermé. La capture caméra a été testée avec un flux vidéo simulé, pas avec une webcam physique.

**Non vérifié.** Analyse par une vraie IA de vision et Google Places (aucune clé; appels testés avec réponses simulées pour la vision seulement), passerelle de paiement réelle, envoi réel d’e-mails, géolocalisation physique.
