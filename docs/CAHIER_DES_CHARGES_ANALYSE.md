# Analyse du cahier des charges — Alya Skin

## Source et arbitrage

Analyse établie après lecture des 12 pages du document « Cahier des charges – Alya Skin (ERP Odoo) ». Le document décrit Odoo 20 et Docker Compose. Les consignes actuelles demandent d’utiliser Odoo 19 déjà installé et interdisent Docker et la réinstallation; ces consignes plus récentes priment. Les besoins métier du PDF restent le périmètre fonctionnel, sous réserve de compatibilité Odoo 19.

## Présentation et objectifs

Alya Skin est une entreprise fictive basée à Fès qui distribue des soins de peau de marques coréennes, japonaises, françaises, européennes et marocaines, en B2B et sur une boutique en ligne. Le système doit connecter CRM, vente, achat, inventaire, facturation et eCommerce.

Le cycle de vente attendu va du prospect à l’opportunité, au devis, à la commande, à la livraison, à la facture et au paiement. Le cycle d’achat va de l’alerte de stock à la demande de prix, à la commande fournisseur, à la réception et à la facture fournisseur.

## Applications standard demandées

- CRM : pipeline de prospects et opportunités, activités et conversion en devis.
- Ventes : devis, commandes, listes de prix B2B/B2C et conditions de paiement.
- Achats : demandes de prix, commandes, fournisseurs multiples par produit et factures fournisseurs.
- Inventaire : produits stockables, entrepôt, réapprovisionnement, lots et péremption.
- Facturation : factures clients et fournisseurs, paiements et taxes.
- Site web/eCommerce : boutique, panier, commande test, livraison et portail client.

L’ordre présenté dans le PDF est Facturation, Ventes, Achats, Inventaire, CRM, Site web/eCommerce; l’installation réelle suit les dépendances Odoo et sera inscrite dans le journal.

## smart_replenishment

Dépendances demandées par le PDF : stock, purchase, sale_management et mail.

### Indicateurs et formules
- Demande moyenne quotidienne sur 60 jours de livraisons clients validées.
- Seuil dynamique = demande quotidienne × (délai fournisseur recommandé + sécurité).
- Sécurité par défaut : 3 jours.
- Couverture en jours = stock disponible / demande quotidienne.
- Couverture cible : 30 jours.
- Quantité suggérée = demande quotidienne × (délai + sécurité + couverture cible) − stock prévisionnel; arrondir au supérieur et borner à zéro.
- En l’absence d’historique, utiliser le seuil manuel du produit.

Le terme « stock prévisionnel » de la formule n’est pas défini plus précisément dans le PDF. L’implémentation devra choisir et documenter si elle retient le stock virtuel Odoo (stock + approvisionnements − réservations), en cohérence avec le réapprovisionnement.

### Alertes et fournisseurs
- Normal : stock supérieur au seuil.
- Attention : stock inférieur ou égal au seuil.
- Critique : stock nul, ou au plus la moitié du seuil, ou couverture inférieure au délai fournisseur.
- Créer une activité au responsable lors du changement de niveau; éviter les activités en double tant que le niveau ne change pas.
- Score sur 100 = 0,5 × ponctualité + 0,3 × conformité quantité + 0,2 × stabilité prix.
- Sans historique, chaque critère vaut 50 %.
- Les poids sont modifiables dans les paramètres.
- Assistant de demandes de prix : créer une RFQ par fournisseur, proposer le meilleur score; option auto_rfq pour les produits critiques.

### Analyse ABC et rapport
Classer le chiffre d’affaires des 12 mois précédents par ordre décroissant. A représente le cumul jusqu’à 80 %, B jusqu’à 95 %, C le reste. Afficher en liste, pivot et graphique. Générer le rapport PDF « Fiche de réapprovisionnement ». Une tâche planifiée horaire recalcule les indicateurs par lots; l’objectif de performance est une seule requête de demande moyenne pour le lot de produits.

## stock_notify_website

Dépendances demandées : website_sale, stock et mail.
- Afficher un formulaire public sur la fiche d’un produit stockable épuisé.
- Valider le format e-mail et éviter le doublon pour le même produit.
- Enregistrer une demande en attente, visible depuis Inventaire.
- Tâche toutes les 15 minutes : lorsque la quantité disponible devient positive, envoyer un lien vers le produit et passer l’état à notifié.
- Sans SMTP, vérifier la file d’e-mails Odoo; ne pas prétendre qu’un message a été reçu.

Le PDF signale que les variantes ne sont pas prises en charge par le formulaire simple; cette limite doit être confirmée ou documentée.

## Données de démonstration

- 37 produits stockables ALY-001 à ALY-037, fictifs, publiés sur la boutique, code-barres, prix et coût.
- Origines : Corée (11), France (11), Maroc (7), Japon (3), Europe (3), États-Unis (2).
- 7 catégories : nettoyants et toniques; sérums et essences; hydratants et crèmes; solaire; corps et mains; cheveux; coffrets.
- 5 fournisseurs fictifs et 20 clients (15 professionnels, 5 particuliers).
- 16 produits avec deux fournisseurs; quatre références à faible stock initial pour déclencher les alertes.
- MAD, société au Maroc, TVA de démonstration à 20 % et interface en français.
- Aucun client ou fournisseur réel.

## Recette attendue

Quatre tests automatiques du module de réapprovisionnement : niveaux d’alerte, activité sans duplication, assistant RFQ avec fournisseur/quantité corrects, score initial 50 % sans historique.

Neuf scénarios manuels : vente complète; recalcul d’alerte; tâche planifiée; liste/graphique de réapprovisionnement; assistant RFQ; réception d’achat et levée d’alerte; commande web en navigation privée; demande de retour en stock; analyse ABC et PDF. Les scénarios basés sur l’historique nécessitent des livraisons terminées.

## Exclusions et risques

Sont exclus : fabrication, paie, comptabilité analytique, paiements réels, transporteurs réels, application mobile et données réelles. Les risques signalés sont l’absence d’historique, l’absence de SMTP, les différences de vues/API de version et la perte de données. Une base de développement séparée et des sauvegardes après jalons réduisent le risque.
