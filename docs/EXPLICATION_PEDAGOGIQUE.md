# Explication pédagogique — concepts du projet

## ERP et intégration

Un ERP est un logiciel qui relie plusieurs fonctions d’une organisation autour des mêmes données. Une commande client peut déclencher une livraison de stock et une facture; une réception fournisseur augmente le stock disponible. L’intérêt d’Odoo est de réutiliser ces objets métier au lieu de conserver des fichiers indépendants.

## Odoo et ses modules

Un module Odoo regroupe des modèles, des vues, des droits, des données et éventuellement des contrôleurs web. Le fichier __manifest__.py indique à Odoo comment installer le module. Le chemin addons_path indique où chercher ces modules. L’installation d’un module charge ses données dans une base.

## Python, PostgreSQL et virtualenv

Python exécute la logique serveur. PostgreSQL conserve les lignes des commandes, produits, mouvements et autres objets. Un virtualenv contient une version isolée de Python et ses bibliothèques afin qu’elles ne contaminent pas les autres projets. Le virtualenv Odoo 19 existant annonce Python 3.12.15.

## Modèles et relations

Un modèle Odoo représente un type d’objet (par exemple produit, commande, fournisseur). Un champ stocke une valeur ou une relation. Many2one relie un enregistrement à un autre; One2many et Many2many expriment d’autres cardinalités. Les modèles personnalisés doivent étendre l’existant sans modifier ses fichiers source.

## Stock, demande et seuil

Le stock physique n’est pas la même chose que la demande. Le projet estime la demande à partir des livraisons achevées. Le seuil dynamique avertit avant que la demande pendant le délai de livraison n’épuise le stock. La couverture traduit une quantité en nombre de jours au rythme moyen.

## Tâches planifiées et notifications

Une tâche planifiée est une action automatique exécutée selon un calendrier. Elle permet de recalculer les alertes ou d’envoyer les notifications de retour en stock. L’e-mail Odoo peut être placé dans la file sans être reçu : un serveur SMTP est nécessaire à l’envoi effectif.

## Comment la réalisation applique ces notions

- L’ORM Odoo permet de créer une vente via `sale.order`, puis de confirmer la commande et valider son transfert; le stock change par le flux standard et le module lit ensuite les `stock.move` terminés.
- `_read_group` agrège les mouvements en base, ce qui réduit les requêtes par produit lors du calcul de la demande.
- Un contrôleur public est une entrée HTTP accessible sans connexion. Le jeton CSRF prouve que le formulaire vient d’une session web. Le modèle normalise les e-mails, tandis qu’une contrainte SQL UNIQUE évite les doublons même si deux requêtes concurrentes arrivent ensemble.
- Les tâches `ir.cron` s’exécutent selon un intervalle. Le code de notification ne remet le message à la file que si le produit est à nouveau disponible.
- Les tests `TransactionCase` utilisent des transactions de test Odoo; les mutations de chaque test ne deviennent pas des données persistantes de démonstration.

## État réel au 28 octobre 2026

Vérifiés sur le poste : Odoo Server 19.0, Python 3.12.15, PostgreSQL 15.19 et démarrage local HTTP. Les applications requises et les deux addons sont installés sur `alya_skin_dev`. Neuf méthodes de test passent : six pour le réapprovisionnement et trois pour la notification. Six ventes livrées ont servi 33 produits; l’analyse ABC couvre 37 produits (18 A, 9 B, 10 C). La demande de retour a été créée via CSRF puis mise en file. Vente/facture/paiement, achat/réception/facture/paiement et checkout test sont exécutés. Le client portail voit S00009; sa transaction était un paiement fictif. Lot/péremption sur ALY-007 et restauration dump+filestore sont vérifiés. PDF et SMTP restent non validés.


## Guide intelligent à règles

Le site `/guide-routine` demande un profil auto-déclaré, une à trois catégories et un plafond de prix. L’application compare les catégories et prix au catalogue puis retourne jusqu’à quatre fiches publiées. Le profil est conservé uniquement dans la réponse de la requête afin de donner du contexte; il ne filtre pas les références faute de données INCI/compatibilité. Aucune réponse n’est persistée ni envoyée à une API. Voir `CAHIER_REALISATION_EXPLICATION.md` pour les étapes, fichiers et tests détaillés.
