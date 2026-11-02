# Plan de tests et recette

## Règle de preuve

Un scénario est marqué réussi seulement après son exécution sur la base Alya dédiée et l’enregistrement d’un résultat observable. La dernière exécution sur Alya vérifie 12 tests : 0 échec et 0 erreur, résultat du log `data/odoo-runtime/pdf-route-tests.log`. Elle inclut le test de l’action et du contenu PDF. Un contrôle HTTP séparé valide la route authentifiée en HTTP 200. Les contrôles couvrent les niveaux d’alerte, les activités, la RFQ, le score fournisseur, les classes ABC et les droits en lecture seule.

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
| E2E-09 | Analyse ABC et rapport PDF | 37 produits classés A/B/C (18/9/10); cumul ABC contrôlé; QWeb HTML rendu; fiche ReportLab par bouton produit et route authentifiée testée HTTP 200 (2 662 octets); PDF QWeb natif non disponible sans `wkhtmltopdf` |

Les indicateurs reposent sur six commandes fictives confirmées et 33 références livrées. Vente/achat sont terminés. S00009 est confirmée par le post-traitement Odoo standard et visible dans le portail client, HTTP 200.

## Vérifications transverses

- Syntaxe Python, manifestes et XML.
- Access rights et règles d’accès aux données.
- Installation de chaque module sur la base Alya.
- Planification horaire des indicateurs et 15 minutes pour les notifications.
- E-mail non envoyé si SMTP absent : examiner la file Odoo.
- Sauvegarde exportée et indexée; restaurer sur une base distincte avant de déclarer la reprise vérifiée.
- Le rapport QWeb est installé et son HTML rendu; `wkhtmltopdf` manque et aucune compatibilité Apple Silicon native n’est confirmée. Ne pas cocher le rendu PDF avant génération par l’action d’impression Odoo.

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
| 2026-10-28 | Rapport PDF | Bloqué | `wkhtmltopdf` absent du PATH; aucune installation système autorisée/lancée |
| 2026-10-28 | Vente, CRM, facture et paiement | Réussi | `DEMO-ALYA-01`; opportunité reliée; facture `FAC/2026/00001` réglée via journal Banque |
| 2026-10-28 | RFQ, achat, réception et paiement fournisseur | Réussi | `DEMO-ALYA-BUY-01`; facture `FACTU/2026/10/0001` réglée; stock ALY-006 5→10; alerte critique→attention |
| 2026-10-28 | Suite personnalisée après améliorations | Réussi (historique) | Une exécution intermédiaire avait 8 méthodes; la suite avant correctif ABC en comptait 9 |
| 2026-10-28 | Images et jeu CSV | Réussi | 8 CSV et 37 images chargées dans les fiches produits Alya |
| 2026-10-28 | Paiement de boutique | Réussi avec réserve | Transaction S00009 `done`, commande `sale`; mode `payment_demo`; courriel reporté; pas de débit ni SMTP |

| 2026-10-28 | Portail client | Réussi | Authentification du compte fictif et commande S00009 visible dans `/my/orders`, HTTP 200 |
| 2026-10-28 | Lots et péremption | Réussi | `product_expiry` installé; lot ALY-007 créé, quantité 4 conservée |
| 2026-10-28 | Comptes par rôle | Réussi | Deux comptes internes, un portail; accès vérifiés, rapport ABC en lecture seule pour stock |
| 2026-10-28 | Restauration PostgreSQL + filestore | Réussi | Base `alya_skin_restore_check_20261028`: 37 produits/images, lot, vente/payments, portail et 37 lignes ABC |
| 2026-10-28 | Suite Odoo après correctif ABC et tri de cumul | Réussi | 11 tests au total, 0 échec, 0 erreur; log `data/odoo-runtime/final-backoffice-tests.log` |
| 2026-10-28 | Modèle rapport HTML | Réussi | `_render_qweb_html` a rendu 19 311 octets avec le titre et ALY-007; le moteur PDF natif Odoo demeure absent |
| 2026-10-28 | PDF alternatif ReportLab | Réussi partiellement | `reports/Fiche-reapprovisionnement-ALY-007.pdf`, 1 page A4; données ALY-007 vérifiées (stock 4, seuil 10, suggestion 6, critique). Génération depuis ORM; action QWeb-PDF native toujours bloquée par wkhtmltopdf. Revue graphique indisponible dans le bac à sable. |

| 2026-10-28 | Revue visuelle back-office | Réussi partiellement | Liste Réapprovisionnement (37), ABC liste/pivot/graphe, assistant RFQ, onglet produit, score fournisseur et demandes de disponibilité vérifiés; tri de cumul et libellé français corrigés. Paramètres réservés au groupe Administrateur non accessibles au compte stock. |


### Vérification PDF intégrée — 28 octobre

Le bouton « Fiche PDF » sur une fiche produit stockable appelle la route authentifiée `/smart_replenishment/replenishment-pdf/<id>`. Test HTTP réel après connexion : HTTP 200, `application/pdf`, ALY-007, PDF valide (2 662 octets). La suite Odoo après mise à jour rapporte `0 failed, 0 error(s) of 12 tests`. Le test de contenu métier et de l’action est dans `smart_replenishment/tests/test_replenishment.py`; la preuve d’exécution est `data/odoo-runtime/pdf-route-tests.log`.


### Vérification vitrine Alya Skin — 28 octobre

| Contrôle | Résultat observé |
|---|---|
| Accueil `/` sur serveur frais (8072) | HTTP 200; méta-title Alya Skin; hero visible; quatre produits; pied de page personnalisé |
| Boutique `/shop` | HTTP 200; titre « Products | Alya Skin » |
| Bundle `web.assets_frontend` | HTTP 200; contient les styles `.alya-hero` |
| Image ALY-007 | HTTP 200, image/png |
| Tests du module `stock_notify_website` après upgrade | 3 tests, 0 échec, 0 erreur |

Le processus Odoo préexistant sur 8069 conserve encore son ancien bundle; redémarrage requis avant recette visuelle sur cette adresse. La preuve HTTP et test est `data/odoo-runtime/site-refresh-tests.log`.


### Coordonnées, logo et guide de choix — 28 octobre

| Contrôle | Résultat observé |
|---|---|
| Coordonnées de société | `El Jadida`, `06 56 04 27 32` dans la base et les pages du site |
| Logo du site | GET image de logo : HTTP 200, image/svg+xml |
| Pages accueil, boutique, contact, guide | HTTP 200 sur l’instance fraîche 8073 |
| Assets frontend | CSS HTTP 200, style Alya + styles guide présents |
| Formulaire guide GET | HTTP 200, jeton CSRF présent |
| Recommandation POST | POST CSRF valide, hydratation/250 DH : HTTP 200, trois fiches produits |
| Unité règles catégorie/budget | Test Odoo réussi : filtre solaire à 150 DH et solution de repli sans correspondance |
| Suite du module | 4 tests, 0 échec, 0 erreur |

Les recommandations sont basées sur catégories/prix uniquement; aucune composition d’ingrédients n’est disponible. Le guide ne fait donc ni diagnostic ni filtrage d’allergènes et ne transmet aucune réponse à un service externe.

### Guide élargi et identité de contact — 28 octobre

| Cas | Résultat vérifié |
|---|---|
| Upgrade `stock_notify_website` 19.0.1.3.0 | 5 tests, 0 échec, 0 erreur |
| Plusieurs catégories dans la recommandation | Hydratants + Solaire renvoient des références des deux catégories |
| Profil « sensible »/« mixte » | Libellé de profil rendu; pas de prétention de compatibilité |
| POST CSRF multi-choix + budget | HTTP 200, 4 fiches publiées, triées prix croissant |
| Pages publiques | Accueil, `/shop`, `/contactus`, `/contactus-thank-you`, `/guide-routine`: HTTP 200 sur 8074, coordonnées génériques absentes |
| Contact base société | Alya Skin, El Jadida, Maroc, 06 56 04 27 32, alyaskin@gmail.com; adresse fictive effacée |
| Logo vectoriel | `/web/image/website/1/logo/...`: HTTP 200, `image/svg+xml` |

Journaux de preuve : `data/odoo-runtime/alyaskin-final-identity-guide-tests.log` et `data/odoo-runtime/alyaskin-final-identity-guide-http.log`.


### Guide DermIQ et catalogue enrichi — 1er novembre 2026

| Vérification | Résultat |
|---|---|
| Upgrade addon `stock_notify_website` 19.0.1.4.0 | 6 tests, 0 échec, 0 erreur |
| Métriques DermIQ → catégories cosmétiques | Test unitaire : rougeurs/acné/texture mappés suivant règles annoncées |
| Base de démonstration | 49 produits publiés, 49 illustrations; prix/coûts/fournisseurs/stock chargés |
| Pages `/`, `/shop`, `/guide-routine`, `/guide-routine-premium` | HTTP 200 sur port 8075 |
| Formulaire premium incomplet | POST CSRF répond 200 et demande une photo, sans appeler l’API |
| Auth API | 404 sur identifiant inexistant, indiquant une authentification acceptée; aucune analyse et aucun crédit consommé |

Pas de test d’analyse avec visage réel effectué : aucune photo de test n’a été fournie. Le tarif de 50 DH est affiché comme prix de démonstration seulement; paiement et facture ne sont pas intégrés. Preuves : `data/odoo-runtime/dermiq-demo-tests.log`, `dermiq-demo-http.log`.

## Tests du module `alyaskin_ai_advisor` — 2 novembre 2026

| ID | Contrôle | Résultat observé |
|---|---|---|
| AI-01 | Réponse simulée et schéma strict | Réussi : réponse Mock validée; les observations contenant un diagnostic interdit sont rejetées |
| AI-02 | Validation de fichier | Réussi : contenu non-image rejeté; image JPEG de test préparée en mémoire |
| AI-03 | Protection de l’accès | Réussi : achat non payé refusé; jeton expiré marqué expiré |
| AI-04 | Tri dermatologues | Réussi : résultats avec moins de 30 avis filtrés et ordre pondéré vérifié |
| AI-05 | Export PDF ReportLab | Réussi : en-tête `%PDF-` vérifié |
| AI-06 | Site existant | Réussi : `/guide-routine-premium`, `/guide-routine` et `/shop` HTTP 200; le lien premium est renommé et le guide gratuit reste servi |

Commande: `-u alyaskin_ai_advisor --test-enable --test-tags /alyaskin_ai_advisor`; 6 tests Odoo, 0 échec, 0 erreur. Le mode Mock ne réalise pas une analyse réelle de la photo. Le paiement `payment_demo` jusqu’à l’accès post-paiement et l’appel Anthropic réel restent à valider; aucune clé Anthropic ou Google Places n’est configurée par ce test.

### Correctif checkout du service Alya — 2 novembre 2026

| ID | Contrôle | Résultat observé |
|---|---|---|
| AI-07 | POST CSRF `/alya/skin-analysis/checkout` | Réussi : POST 303 vers `/shop/cart`; panier HTTP 200 avec le service Alya à 50 DH |
| AI-08 | Instance locale après redémarrage | Réussi : `/guide-routine-premium` HTTP 200 sur 8075 |

La suite ciblée du module comporte désormais 7 tests, 0 échec et 0 erreur. Le nouveau test HTTP reproduit le clic du visiteur et vérifie le panier.

## Recette du cahier des charges v1.0 — 2 novembre 2026

| ID | Scénario | Résultat |
|---|---|---|
| PREM-01 | Conditions non acceptées | Réussi : achat refusé, message affiché |
| PREM-02 | Paiement réussi | Réussi : S00044 confirmée, facture validée, accès lié au client |
| PREM-03 | Paiement échoué ou en attente | Réussi (tests) : aucun accès |
| PREM-04 | Double achat | Réussi : redirection vers l’analyse payée; quantité limitée à 1 |
| PREM-05 | Photo et capture caméra | Réussi : import réel; caméra par flux simulé |
| PREM-06 | Routine, exclusions, actifs, stock, budget | Réussi (tests et navigateur) |
| PREM-07 | Rapport en ligne et PDF | Réussi : 2 pages, prix hors taxes indiqués |
| PREM-08 | Dermatologues par ville sans clé | Réussi : repli Google Maps |
| PREM-09 | Dermatologues avec Google Places | Non vérifié : aucune clé |
| PREM-10 | Vision Anthropic réelle | Non vérifié : aucune clé; requête testée par simulation |
| PREM-11 | Suppression et purge des données | Réussi; aucune photo en pièce jointe (SQL) |
| FREE-01 | Questionnaire gratuit | Réussi : indication, besoins, conseils, routine, produits en stock |

Suite automatique : 44 tests, 0 échec, 0 erreur (`data/odoo-runtime/cahier-premium-tests.log`).
