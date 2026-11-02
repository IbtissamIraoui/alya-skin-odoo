# Plan de travail — Alya Skin, Odoo 19

**Période prévue :** 28 octobre au 3 novembre 2026.  
**Cible active :** Odoo 19 Community, installation native sur macOS Apple Silicon, sans Docker ni VM.  
**Référence métier :** cahier des charges PDF Alya Skin, 12 pages.  
**Cahier pédagogique obligatoire :** docs/CAHIER_REALISATION_EXPLICATION.md.

## Arbitrage de version

Le PDF d’origine mentionne Odoo 20 et Docker. Les consignes les plus récentes demandent explicitement Odoo 19 déjà installé et interdisent de réinstaller Odoo 19 ou d’installer Odoo 20. Le projet utilise donc l’installation Odoo 19 existante. Les exigences fonctionnelles du PDF restent applicables; les dépendances, vues et API seront vérifiées pour Odoo 19. Le déploiement demeure natif, sans Docker ni machine virtuelle.

## État technique confirmé

- Odoo Community est présent dans /Users/safaaouard/odoo19/odoo, branche Git 19.0.
- Son environnement .venv annonce Python 3.12.15; la commande odoo-bin --version affiche Odoo Server 19.0.
- PostgreSQL 15.19 répond en TCP et satisfait le minimum officiel d’Odoo 19, PostgreSQL 13.
- Une base existante appelée tp_odoo est présente. Alya dispose maintenant de sa base séparée alya_skin_dev.
- Odoo a été démarré sur 127.0.0.1:8069, `/web/login` et `/shop` ont répondu HTTP 200.
- Les deux modules Alya sont installés; ils sont chargés depuis custom_addons.
- La base contient les applications standard, localisation marocaine et données de démonstration.

## Calendrier sur sept jours

| Jour | Travail | Critère de passage |
|---|---|---|
| 1 — 28 oct. | Analyse, environnement, base, applications, deux addons et premier jeu de données | **Réalisé**; onze tests automatiques réussis; démarrage local confirmé |
| 2 — 29 oct. | Consolidation fiscalité de démonstration, historique, achats et alertes | Réalisé en avance le 28 oct.; poursuivre revue et documentation |
| 3 — 30 oct. | Recette vente, CRM, facturation et paiement | Réalisé en avance le 28 oct.; preuves dans le plan de tests |
| 4 — 31 oct. | Validation approfondie smart_replenishment | Suite 12 tests, 0 échec/erreur; PDF ReportLab intégré HTTP 200; QWeb natif limité |
| 5 — 1 nov. | Validation stock_notify_website et boutique | POST CSRF, notification, erreur/réessai, checkout demo et portail testés; SMTP non vérifié |
| 6 — 2 nov. | Recette intégrée et sauvegarde/restauration | Paire dump/filestore restaurée dans une base distincte; copie conservée |
| 7 — 3 nov. | Stabilisation et soutenance | Guides prêts à relire; PDF et SMTP restent à finir; vues principales vérifiées, accès aux paramètres administrateur non accordé au rôle stock |

## Règles de réalisation

1. Aucun changement à l’installation existante d’Odoo ni à la configuration globale macOS.
2. Ne jamais supprimer de base; toutes les opérations de développement utilisent une base distincte.
3. Aucun module métier ajouté au cœur d’Odoo; toute personnalisation va dans custom_addons.
4. Chaque commande et résultat réel est inscrit dans JOURNAL_DE_DEVELOPPEMENT.md.
5. Distinguer systématiquement prévu, réalisé, testé et bloqué.
6. Les tests automatiques et scénarios manuels sont exécutés progressivement; un test non exécuté n’est jamais déclaré réussi.
7. Le guide d’installation et le cahier pédagogique sont actualisés au fil des modifications.
8. Le courriel SMTP n’est déclaré réel que si un serveur sortant est configuré; sinon, montrer la file e-mail Odoo.

## Exigences fonctionnelles à couvrir

Les paramètres de réapprovisionnement sont configurables. Le calcul repose par défaut sur 60 jours de livraisons clients terminées, trois jours de sécurité et une couverture visée de 30 jours. La formule du seuil est demande moyenne quotidienne × (délai fournisseur + sécurité). La quantité suggérée est la demande quotidienne × (délai + sécurité + couverture visée) moins le stock prévisionnel, arrondie au supérieur et jamais négative. Sans historique de livraison, employer le seuil manuel.

Niveaux d’alerte : normal si le stock dépasse le seuil; attention si le stock est inférieur ou égal au seuil; critique si le stock est nul, inférieur ou égal à la moitié du seuil, ou si la couverture est sous le délai fournisseur.

Score fournisseur sur 100 : ponctualité × 50 %, conformité quantité × 30 %, stabilité tarifaire × 20 %. Un fournisseur sans historique reçoit 50 % sur chaque critère.

Analyse ABC sur le chiffre d’affaires des douze derniers mois : classe A jusqu’à 80 % du cumul, B jusqu’à 95 %, C au-delà. Prévoir listes, pivot/graphe et fiche PDF de réapprovisionnement.

Le module web collecte l’e-mail pour un produit stockable épuisé, empêche les doublons pour un même produit, crée une demande en attente, puis envoie une notification quand le stock redevient positif et passe la demande à notifié. La tâche doit fonctionner toutes les quinze minutes.

## Points encore à vérifier

- Générer le rapport via l’action PDF Odoo; le HTML est valide, mais `wkhtmltopdf` manque et aucune version native Apple Silicon n’a été confirmée. Toute installation système attend une décision explicite.
- Vérifier et documenter l’absence de serveur SMTP; les courriels restent en file ou en attente, aucune réception n’est revendiquée.
- Revue visuelle effectuée sur les vues principales : liste produits à réapprovisionner, ABC liste/pivot/graphe, assistant RFQ, onglet produit, score fournisseur et demandes de disponibilité. L’écran Paramètres requiert le groupe Administrateur et reste non vérifié avec le compte stock.
- Le rapport PDF QWeb natif nécessite `wkhtmltopdf`; la fiche PDF intégrée ReportLab fonctionne par route authentifiée. La paire dump/filestore a été restaurée dans une base distincte sans supprimer la base de travail.


## Point de situation — 28 octobre 2026

La base Alya est installée et démarrée de façon vérifiée; les deux addons et 12 tests passent sans échec ni erreur. Les parcours vente, achat, notifications et checkout sont exécutés; le compte portail voit S00009. Lots/péremption, comptes par rôle, illustrations et restauration dump+filestore sont aussi vérifiés. La boutique publique et la page de connexion ont été examinées visuellement; les vues internes principales sont contrôlées; Paramètres reste réservé au groupe Administrateur et le compte stock n’y accède pas. Le PDF ReportLab du module est intégré et testé; restent le moteur QWeb natif (`wkhtmltopdf` absent) et SMTP réel. Aucun composant système n’a été installé.
