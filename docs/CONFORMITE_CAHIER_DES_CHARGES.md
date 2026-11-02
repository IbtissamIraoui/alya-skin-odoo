# Conformité au cahier des charges v1.0

État au 2 novembre 2026, vérifié dans le code, par 44 tests Odoo et par un parcours réel dans le navigateur.

**Légende :** ✅ fait et vérifié · 🟡 fait, mais dépend d’un élément externe · ❌ non réalisable sans décision ou service externe.

| Réf. | Exigence | État | Où / réserve |
|---|---|---|---|
| EF01–EF03 | Boutique, produits, panier, commandes | ✅ | Odoo `website_sale` |
| EF04–EF05 | Guide gratuit et questionnaire | ✅ | `/guide-routine` |
| EF06 | Guide premium | ✅ | `/guide-routine-premium` |
| EF07 | Téléversement de photo | ✅ | Import et caméra; webcam physique à essayer |
| EF08 | Analyse des caractéristiques visuelles | 🟡 | Mode Mock par défaut : **aucune photo n’est réellement analysée sans clé Anthropic** |
| EF09 | Routine matin et soir | ✅ | Étapes facultatives selon les besoins |
| EF10–EF11 | Produits du stock Odoo, prix | ✅ | Prix et stock relus en direct; prix hors taxes |
| EF12 | Paiement de 50 DH | 🟡 | Parcours complet avec `payment_demo`, **sans encaissement réel** |
| EF13–EF14 | Dermatologues, notes et informations | 🟡 | Sans clé Google Places : lien Google Maps seulement |
| EF15 | Rapport personnalisé | ✅ | En ligne et en PDF (ReportLab) |
| EF16 | Gestion produits et stock | ✅ | Back-office Odoo, onglet « Routine Alya » |
| EF17 | Protection des données | 🟡 | Mesures techniques faites; revue juridique à mener |

## Règles de gestion

| Règle | État | Mise en œuvre |
|---|---|---|
| Accès premium après paiement confirmé | ✅ | Testé pour succès, échec et attente |
| Transaction liée au client et à l’analyse | ✅ | `alyaskin.skin.analysis`, contrainte unique en base |
| Pas de double paiement accidentel | ✅ | Quantité 1, redirection vers l’analyse payée |
| Analyse indicative, limites affichées | ✅ | Avant achat, sur le rapport et dans le PDF; termes médicaux rejetés |
| Produits du catalogue, disponibles uniquement | ✅ | Filtre `free_qty`; rupture signalée à l’affichage |
| Ingrédients à éviter, actifs incompatibles | 🟡 | Appliqué aux actifs documentés; la composition complète manque pour la plupart des produits, un avertissement l’indique |
| Notes de sources identifiées | ✅ | Source affichée sur chaque fiche |
| Photo non conservée | ✅ | Traitée en mémoire; aucune pièce jointe en base |
| Consentement et suppression | ✅ | Consentement à l’envoi, suppression en un clic, purge à 90 jours |

## À fournir avant une mise en service réelle

1. **Clé API Anthropic** (Paramètres → Conseiller IA Alya), puis passer le fournisseur sur Anthropic. Modèle par défaut : `claude-opus-5-5`. Tester sur un panel de carnations variées.
2. **Clé Google Places**, pour afficher fiches, notes, distance et téléphone.
3. **Passerelle de paiement marocaine** avec un contrat commerçant (par exemple CMI). Odoo Community n’inclut pas de module CMI natif : il faudra développer ou acquérir le connecteur.
4. **Revue juridique** : loi 09-08 et CNDP au Maroc. La photo d’un visage est transmise à un fournisseur étranger; le texte de `/alya/conditions` reste à valider.
5. **SMTP et `wkhtmltopdf`** : sans eux, les e-mails de commande restent en attente, sans bloquer les paiements.
6. **Compositions réelles** : les métadonnées de peau et d’actifs sont des données de démonstration, et les descriptions produit sont vides.

## Écart assumé

Le cahier cite Odoo 17 Community; le projet tourne sur **Odoo 19 Community**, déjà installé et recetté. Revenir à Odoo 17 demanderait de réécrire le code propre à Odoo 19, sans gain fonctionnel.
