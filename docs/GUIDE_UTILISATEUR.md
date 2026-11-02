# Guide utilisateur — Alya Skin

Les noms et données de démonstration sont fictifs. Démarrer Odoo avec le guide d’installation et travailler sur la base Alya Skin dédiée. Trois comptes sont fournis (logistique, commerce, portail); leurs mots de passe aléatoires sont dans le fichier local protégé `data/demo/DEMO_CREDENTIALS.txt`, exclu de Git.

## Vente et eCommerce

Le catalogue publie 49 produits Alya, dont 12 références originales fictives nommées « de démonstration ». Les listes « Alya Skin - B2C » (tarif catalogue) et « Alya Skin - B2B » (remise de démonstration 10 %) sont disponibles. Une opportunité CRM est reliée à la commande DEMO-ALYA-01, qui a été livrée, facturée et payée. Le panier anonyme a été testé avec transport standard gratuit et fournisseur `payment_demo`; la transaction S00009 est `done` et la commande Odoo est confirmée (`sale`). Le compte portail se connecte et voit la commande S00009 dans « Mes commandes » (HTTP 200). Le courriel de confirmation est différé en file; aucun débit ni envoi SMTP réel.

Un historique reproductible de six commandes confirmées et livrées (DEMO-ALYA-01 à DEMO-ALYA-05 et DEMO-ALYA-ABC) touche 33 produits. Ce sont des commandes de test. DEMO-ALYA-01 a une facture payée dans le journal Banque.

## Réapprovisionnement

1. Ouvrir Inventaire et le menu de réapprovisionnement Alya.
2. Examiner demande/jour, seuil, couverture, suggestion et meilleur fournisseur.
3. Utiliser l’assistant RFQ pour générer des demandes fournisseur, vérifier les lignes, puis confirmer une commande d’achat.
4. Valider la réception pour augmenter le stock et relancer le calcul.

Le suivi de lot/expiration est activé par `product_expiry`; ALY-007 a le lot fictif `DEMO-ALY-007-LOT-001`, quatre unités et une date d’expiration en octobre 2027.

Les mouvements de vente alimentent les indicateurs de 33 références; l’analyse ABC comprend les 37 produits (18 A, 9 B, 10 C, dont articles à chiffre d’affaires nul). ALY-006, ALY-007, ALY-008 et ALY-032 utilisent un seuil manuel de secours (10, 10, 12 et 10). Après achat/réception de 5 unités d’ALY-006, son stock est passé de 5 à 10 et son niveau est passé de critique à attention. La commande d’achat et la facture fournisseur fictives ont été payées.

## Liste de notification de retour en stock

1. Ouvrir une fiche de produit stockable épuisé.
2. Saisir une adresse valide dans « Prévenez-moi du retour en stock ».
3. Une confirmation web s’affiche; une même adresse ne peut créer un doublon pour un même produit.
4. Quand le stock redevient positif, le cron crée un e-mail dans la file Odoo et change la demande en « Notifié ».
5. Vérifier la livraison réelle uniquement si SMTP a été configuré.

Scénario réellement vérifié sur ALY-006 : formulaire HTTP 200, jeton CSRF accepté, réponse succès, demande unique, puis après remise de 5 unités et cron, état `notified` et mail `outgoing`. SMTP n’a pas été vérifié; ne pas annoncer que le courriel a été reçu.

## Factures et taux de démonstration

Les taxes de localisation marocaine et les taxes à 20 % ajoutées pour la simulation Alya sont distinctes. Le cahier demande ce taux pour son scénario; demander la validation de l’encadrant avant un usage autre que démonstratif. Aucun paiement réel n’est effectué.


## Exporter une fiche PDF de réapprovisionnement de réapprovisionnement

Pour obtenir une fiche de démonstration depuis les valeurs actuelles d’un produit, lancer depuis la racine du projet : `sh scripts/generate_replenishment_pdf.sh ALY-007`. Le PDF de réapprovisionnement apparaît dans `reports/`. Remplacer `ALY-007` par une autre référence produit. Cette commande utilise ReportLab dans le virtualenv Odoo. L’action PDF de réapprovisionnement QWeb native reste dépendante de `wkhtmltopdf`, absent de la machine; le PDF de réapprovisionnement alternatif ne change pas cette configuration.


## Télécharger la fiche PDF de réapprovisionnement

1. Ouvrir Inventaire > Réapprovisionnement puis sélectionner un produit stockable.
2. Cliquer sur « Fiche PDF » dans les boutons de la fiche.
3. Le navigateur télécharge les données de stock, demande, seuil, couverture, quantité recommandée, alerte et fournisseur.

La route est réservée aux utilisateurs connectés ayant accès en lecture au produit. Il s'agit du générateur ReportLab du module Alya; l'impression QWeb native est une fonction séparée.


## Accueil de la boutique Alya Skin

- L’accueil présente la sélection de soins, le produit mis en avant ALY-007 et quatre produits publiés tirés du catalogue Odoo.
- Les cartes ouvrent les vraies fiches eCommerce; « Découvrir la boutique » mène à `/shop`.
- La barre d’en-tête et le panier restent gérés par Odoo Website/eCommerce. Le pied de page comporte les liens Accueil, Boutique et Contact.
- Sur mobile, les blocs passent en une colonne et les produits restent en grille de deux cartes.

La version fraîchement chargée est visible sur `http://localhost:8074/`. Pour retrouver ce résultat sur `http://localhost:8069/`, arrêter Odoo dans le terminal qui l’a lancé, le redémarrer selon le guide d’installation, puis forcer le rechargement du navigateur (`⌘⇧R`).


## Coordonnées et logo Alya Skin

Le site affiche désormais **Alya Skin**, **El Jadida, Maroc**, le téléphone **06 56 04 27 32** et le courriel **alyaskin@gmail.com** dans l’en-tête, le pied de page et la page Contact; sur téléphone, le numéro ouvre l’application d’appel et le courriel ouvre la messagerie. Le logo vectoriel Alya Skin apparaît dans l’en-tête. Les coordonnées sont celles fournies par l’utilisatrice; aucune adresse de rue n’a été inventée. La rue fictive de démonstration est effacée.

## Guide intelligent de choix

Depuis l’accueil, choisir « Trouver ma routine » ou ouvrir `/guide-routine`. Indiquer son type de peau (sèche, grasse, mixte, normale, sensible ou incertaine), sélectionner une à trois catégories (nettoyage, hydratation, sérums/essences, solaire ou corps/mains), puis un budget maximum. Un compteur aide à respecter la limite de trois thèmes. Le guide affiche jusqu’à quatre produits publiés correspondants, du moins cher au plus cher; s’il n’y en a aucun sous le plafond, il le signale et montre les options les moins chères. Le profil cutané sert uniquement de contexte et ne filtre pas les références : le catalogue n’a pas d’INCI ni de compatibilité structurée. Les réponses ne sont pas enregistrées.

Ce prototype utilise des règles transparentes sur les catégories et les prix du catalogue. Il ne diagnostique pas, ne vérifie pas les ingrédients ni les allergies et ne remplace pas un avis médical. Les fiches produits n’ayant pas d’ingrédients structurés, l’assistant ne prétend pas déterminer un produit adapté à une peau particulière.


## Conseiller de routine Alya, sans API externe

Ouvrir `/guide-routine-premium`, prendre une photo avec « Ouvrir la caméra » ou importer un JPG/PNG. Le navigateur vérifie localement le format et la luminosité; l’image ne quitte pas l’appareil et ce contrôle ne détecte pas de problème cutané. Indiquer ensuite le type de peau auto-déclaré, choisir une à trois préoccupations et fixer un budget. Le moteur local associe ces réponses à des catégories du catalogue, puis propose des étapes matin et soir et les produits publiés correspondants. Aucune photo ou réponse n’est enregistrée par Odoo.

Dans « Dermatologues près de vous », saisir une ville ou province, par exemple El Jadida, ou autoriser la géolocalisation. Cliquez sur le lien de résultats pour ouvrir Google Maps et consulter ses fiches, avis et notes disponibles. La position n’est transmise à Maps qu’après votre autorisation et l’ouverture du lien. Alya ne vérifie pas les médecins et ne calcule pas de classement propre.

La routine ne vérifie pas les listes d’ingrédients, allergies, traitements ou compatibilités individuelles. Introduisez prudemment les nouveaux soins et demandez conseil à un professionnel en cas de réaction ou de problème persistant. Le montant de 50 DH et un paiement réel ne sont pas activés dans cette version autonome.
