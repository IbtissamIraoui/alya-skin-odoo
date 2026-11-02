# Guide de développement — Alya Skin

## Arborescence et règle d’isolation

- `custom_addons/smart_replenishment/` : calcul de demande, règles d’alerte, scoring fournisseur, RFQ, ABC et rapport.
- `custom_addons/stock_notify_website/` : formulaire de retour, modèle de demande, contrôleur HTTP et tâche planifiée.
- `data/demo/` : huit CSV, illustrations génériques de 37 références, seuils et identifiants locaux de comptes (fichier sensible ignoré par Git).
- `scripts/` : génération/import CSV et images, comptes, lots, préparation des scénarios, tests HTTP, helper Odoo CLI et générateur de fiche PDF.
- `docs/` : cahier des charges, avancement, journaux et guides.

Ne modifier aucun fichier dans `/Users/safaaouard/odoo19/odoo`. Toutes les opérations de ce projet visent la base `alya_skin_dev` et doivent inclure son nom explicitement.

## Structure Odoo d’un addon

Chaque module possède `__init__.py` et `__manifest__.py`. Le manifeste fixe les dépendances et les données chargées. Les modèles Python déclarent les champs et méthodes métier; vues XML affichent ces champs; `ir.model.access.csv` donne les droits d’accès; les crons XML programment le traitement périodique. Un contrôleur HTTP accepte les demandes publiques, avec route et protections CSRF.

Pour lire `smart_replenishment`, suivre `models/product_template.py`, `models/res_partner.py`, `models/abc_report.py`, puis `wizard/rfq_wizard.py`. Pour les notifications, lire `models/stock_notify_request.py`, `controllers/main.py` puis `views/product_notify_templates.xml`.

## Lancer tests réels

Arrêter d’abord le serveur interactif; puis, depuis la racine du projet :

```sh
/Users/safaaouard/odoo19/odoo/.venv/bin/python scripts/odoo_cli_sandbox.py server \
  --config=/dev/null \
  --addons-path=/Users/safaaouard/odoo19/odoo/addons,/Users/safaaouard/odoo19/odoo/odoo/addons,/Users/safaaouard/Desktop/alya-skin-odoo/custom_addons \
  --data-dir=/Users/safaaouard/Desktop/alya-skin-odoo/data/odoo-runtime \
  --database=alya_skin_dev --http-interface=127.0.0.1 --workers=0 \
  --stop-after-init --update=smart_replenishment,stock_notify_website \
  --test-enable --test-tags=/smart_replenishment,/stock_notify_website --without-demo
```

La dernière exécution donne `0 failed, 0 error(s) of 12 tests` après mise à jour des deux modules; preuve `data/odoo-runtime/pdf-route-tests.log`. Une restriction macOS du bac à sable fait échouer `psutil` au parcours des processus pendant l’arrêt standard; le helper du projet capture précisément cette `PermissionError`, sans supprimer ou tuer d’autres processus.

## Import et scénarios déterministes

1. `python3 scripts/generate_demo_csv.py` régénère huit CSV; `python3 scripts/generate_demo_images.py` crée 37 PNG génériques.
2. `scripts/load_demo_data.py` s’exécute par Odoo shell sur `alya_skin_dev`; il utilise des identifiants externes, charge les images et les seuils, et n’écrase pas les stocks existants.
3. `scripts/prepare_demo_scenario.py` configure taxes de simulation et tarifs B2B/B2C, crée les ventes fictives idempotentes, valide les livraisons et lance le recalcul. `scripts/prepare_demo_lot_expiry.py` ajoute un lot d’exercice sans variation nette du stock.
4. Vérifier ensuite les états dans l’interface et PostgreSQL; les scripts ne remplacent pas la recette visuelle.

Les taxes Alya à 20 % demandées dans le cahier sont additionnelles et libellées « simulation ». La localisation `l10n_ma` garde ses taxes originelles. Valider tout taux avec l’encadrant avant une utilisation autre que pédagogique.

## Résultats connus et limites

- Les deux modules s’installent dans Odoo 19; dix tests couvrant les quatre contrôles imposés, RFQ auto sans doublon, cas ABC sans ventes, erreur/réessai notification, format et invalidité des e-mails passent.
- La route publique retour en stock a été testée par vraie requête GET/POST avec CSRF; l’événement de retour crée un mail `outgoing`.
- Le modèle QWeb HTML a été rendu pour ALY-007 (19 311 octets, titre et référence présents). Le QWeb-PDF natif reste bloqué par `wkhtmltopdf` absent. Le bouton « Fiche PDF » de la fiche produit génère un PDF ReportLab via une route authentifiée, testée HTTP 200; le script local utilise le même générateur.
- La vente, l’achat, le checkout test, le portail, les notifications et la restauration dump+filestore sont vérifiés. La route PDF ReportLab est fonctionnelle; le rapport QWeb-PDF natif (wkhtmltopdf) et l’envoi SMTP réel restent en attente; les vues internes principales sont maintenant vérifiées; les paramètres d’administration restent réservés au groupe Administrateur.
- La boutique et la page de connexion ont été rendues visuellement sur le navigateur local; les vues internes principales des addons ont été vérifiées; le cas d’accès refusé à Paramètres est consigné dans le journal.


## Comptes et données de reproduction

`setup_demo_users.py` crée deux utilisateurs internes selon les responsabilités du cahier et un client portail lié à S00009. Les mots de passe aléatoires sont enregistrés dans `data/demo/DEMO_CREDENTIALS.txt`, ignoré par Git avec permissions locales `0600`; ne pas publier ce fichier. Le compte logistique dispose des droits stock/lot/achat; le compte commercial des groupes CRM, vente, facturation et site web.

`product_expiry` est installé uniquement dans `alya_skin_dev`. Le script `prepare_demo_lot_expiry.py` prend le stock de quatre unités d’ALY-007 et le réaffecte à un lot daté, sans changement de quantité totale.


## Générer une fiche PDF locale

Depuis la racine du projet, avec PostgreSQL actif :

```sh
sh scripts/generate_replenishment_pdf.sh ALY-007
```

Le paramètre est une référence interne stockable. Sans paramètre, ALY-007 est choisi. Le script charge l’ORM de `alya_skin_dev` et écrit `reports/Fiche-reapprovisionnement-<référence>.pdf`; il ne modifie pas de données métier. La route du bouton produit appelle le même générateur. ReportLab est importé depuis le virtualenv Odoo existant. Le rapport QWeb-PDF du menu Imprimer reste indépendant et nécessite `wkhtmltopdf`.


## Personnaliser l’accueil Website

Le module `stock_notify_website` ajoute `views/website_homepage.xml` et `static/src/css/alyaskin.css` à `web.assets_frontend`. Le gabarit QWeb sélectionne uniquement les produits publiés, puis génère les URL et images à partir des fiches Odoo. Le modèle `models/website.py` rattache l’extension à la vue spécifique de la page `/` créée par l’assistant Website. Il ne remplace pas les pages Boutique ou Produit.

Après avoir modifié le XML, le CSS ou le manifeste, mettre à jour le module :

```bash
/Users/safaaouard/odoo19/odoo/.venv/bin/python scripts/odoo_cli_sandbox.py server --config=/dev/null \
  --addons-path=/Users/safaaouard/odoo19/odoo/addons,/Users/safaaouard/odoo19/odoo/odoo/addons,/Users/safaaouard/Desktop/alya-skin-odoo/custom_addons \
  --data-dir=/Users/safaaouard/Desktop/alya-skin-odoo/data/odoo-runtime \
  --database=alya_skin_dev --db_host=127.0.0.1 --db_port=5432 --db_user=safaaouard \
  --no-database-list --http-interface=127.0.0.1 --http-port=8070 \
  --workers=0 --max-cron-threads=0 --stop-after-init \
  --update=stock_notify_website --test-enable --test-tags=/stock_notify_website
```

Le changement de bundle CSS exige le redémarrage du serveur qui sert le site, puis un rechargement forcé du navigateur.


### Guide de choix cosmétique

`models/routine_guide.py` contient des listes blanches pour les profils déclarés et les catégories. `recommend_products(goals, skin_profile, budget_max)` recherche uniquement `website_published=True`, dans une à trois catégories choisies, au prix croissant. Il retourne jusqu’à quatre articles accessibles sous le budget; si aucun ne l’est, il retourne les options les moins chères et `within_budget=False`. Le profil est affiché comme contexte, sans filtrage de compatibilité. Le contrôleur public vérifie la liste et les budgets, protège le POST avec CSRF et ne persiste pas les choix.

L’outil est un prototype explicable à règles. Le catalogue ne fournissant pas les compositions détaillées, ne pas lui ajouter de conseils sur les ingrédients, allergies ou pathologies. Pour une IA générative, il faudrait une API externe et une politique de conservation/consentement; rien n’est envoyé à un prestataire aujourd’hui.


### Conseiller local Alya

La page `/guide-routine-premium` n’appelle plus DermIQ. `models/routine_guide.py` expose `SKIN_CONCERNS`, les correspondances vers `ROUTINE_GOALS` et `ROUTINE_STEPS`, puis `advise_from_answers()` valide les réponses et appelle le filtre de catalogue. La caméra/import et le contrôle de luminosité tournent dans `static/src/js/routine_guide.js`; la photo n’est pas soumise à Odoo et le contrôle ne détecte aucune condition cutanée. Le même script permet une recherche Google Maps par ville ou GPS; l’app n’importe pas de notes et ne classe pas les médecins. Une vraie classification d’images demanderait un jeu d’images de selfie, des annotations fiables, une séparation entraînement/test sans fuite et une évaluation par carnation et conditions de prise de vue.

`models/derma_analysis.py` et les anciens paramètres DermIQ restent présents dans le dépôt pour historique, mais ne sont plus appelés par le parcours public. Révoquer la clé exposée dans le chat depuis le tableau de bord DermIQ; elle n’est pas nécessaire au conseiller local.
