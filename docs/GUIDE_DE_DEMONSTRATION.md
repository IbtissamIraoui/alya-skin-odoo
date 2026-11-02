# Guide de démonstration — soutenance de 10 minutes

Ce parcours réunit les démonstrations déjà préparées et les étapes à finir. Ne présenter un scénario comme exécuté que si son statut le confirme dans `PLAN_DE_TESTS.md`.

## Déroulé proposé

| Temps | Démonstration | État actuel |
|---|---|---|
| 0:00–1:00 | Alya Skin, architecture, Odoo 19, société MAD | Base et démarrage vérifiés |
| 1:00–2:00 | CRM, opportunité et devis | Opportunité créée et reliée à la commande; ouverture visuelle à vérifier |
| 2:00–3:30 | Vente, livraison, facture et paiement test | DEMO-ALYA-01 livrée, facture postée et payée |
| 3:30–5:00 | Seuils et alertes | Indicateurs recalculés; alertes critiques, chatter et seuils manuels |
| 5:00–6:00 | Fournisseur et création d’une RFQ | Wizard utilisé pour créer l’achat fictif ALY-006 |
| 6:00–7:00 | Confirmation et réception d’achat | Achat reçu, facture fournisseur payée; stock et alerte mis à jour |
| 7:00–8:00 | Boutique, retour en stock et paiement test | Formulaire CSRF et file `outgoing` vérifiés; panier/payment_demo exécutés; commande confirmée après post-traitement Odoo différé, e-mail en attente, PDF non rendu |
| 8:00–9:00 | Analyse ABC et rapport PDF | ABC: 37 lignes (18/9/10); bouton PDF ReportLab vérifié HTTP 200; moteur QWeb natif limité par wkhtmltopdf absent |
| 9:00–10:00 | Tests, sécurité des données et limites | 12 tests, 0 échec/erreur; SMTP non vérifié; restauration exécutée; `tp_odoo` distinguée |

## Préparation

- Utiliser la base `alya_skin_dev`; les données sont fictives.
- Le démarrage réel est documenté dans `GUIDE_INSTALLATION_MAC.md`; vérifier le port 8069.
- L’historique seed comporte six commandes confirmées/livrées et 33 références distinctes.
- Sauvegarde la plus récente : `data/backups/alya_skin_dev-20261028-1415.dump` et `data/backups/alya_skin_dev-filestore-20261028-1415.tar.gz`; restauration vérifiée sous `alya_skin_restore_check_20261028`.
- Le rapport QWeb HTML est rendu; l’impression PDF QWeb native n’est pas disponible car `wkhtmltopdf` manque. Le bouton produit génère une fiche ReportLab via route Odoo authentifiée (HTTP 200). Il avait aussi bloqué l’e-mail immédiat lors du checkout; Odoo a confirmé le paiement et la vente en différant ce courriel dans la base Alya.
- Le mail de retour est `outgoing`, le mail de confirmation eCommerce est différé; SMTP non configuré/vérifié, ne pas annoncer leur réception.
- Les trois comptes de démonstration ont des accès par rôle; les identifiants locaux sont dans `data/demo/DEMO_CREDENTIALS.txt` (ne pas partager ce fichier publiquement).
- Le lot ALY-007 `DEMO-ALY-007-LOT-001` illustre la date d’expiration 2027-10-28 sans variation de quantité.
- La TVA à 20 % est une simulation nommée; expliquer qu’elle est distincte de la localisation marocaine et doit être validée par l’encadrant.

## Questions de soutenance

- Pourquoi une livraison terminée représente-t-elle mieux la demande qu’un devis?
- Comment délai fournisseur et jours de sécurité changent-ils le seuil?
- Quelle différence existe entre stock libre et stock virtuel?
- Pourquoi un fournisseur sans historique a-t-il un score de 50/100?
- Quelle protection empêche une double inscription par e-mail?
- Quelle différence entre une notification mise en file et reçue?
- Pourquoi conserve-t-on `tp_odoo` séparée?


### Démonstration du bouton PDF

Depuis Inventaire > Réapprovisionnement, ouvrir ALY-007 et cliquer sur « Fiche PDF ». Résultat attendu : téléchargement de `Fiche-reapprovisionnement-ALY-007.pdf`. Le test local a obtenu HTTP 200. Expliquer que ce rendu utilise ReportLab; le rapport QWeb natif reste dépendant de `wkhtmltopdf`.


### Présenter le site Alya Skin

1. Ouvrir `/` : présenter le hero en français, le produit ALY-007 et les quatre produits mis en avant.
2. Utiliser le bouton « Découvrir la boutique » pour ouvrir `/shop`, puis accéder à une fiche réelle du catalogue.
3. Montrer que le pied de page fournit les liens vers la boutique et le contact.
4. Tester la mise en page mobile dans le mode responsive du navigateur.

La vérification HTTP de la page et des assets a été faite sur l’instance rafraîchie du port 8072. Après redémarrage du processus historique, la même démonstration se fera sur le port 8069.


### Coordonnées et guide de choix Alya Skin

Montrer le logo, l’en-tête et le footer à El Jadida avec le numéro cliquable. Depuis « Trouver ma routine », sélectionner Hydrater et nourrir puis un budget de 250 DH; expliquer que les résultats viennent de la catégorie et du prix présents dans le catalogue. Préciser qu’il s’agit d’un assistant à règles, sans appel d’API IA et sans collecte des réponses. Montrer le message de limite sur les ingrédients et les conseils médicaux.
