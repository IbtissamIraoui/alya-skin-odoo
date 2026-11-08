# Administration Alya Skin (module `alya_admin`)

Le module ajoute au back-office Odoo une application **Alya Skin**, reconnaissable à son icône
prune. Il ne fait que des ajouts : les routes, les modèles métier, le parcours d'achat, la
boutique classique et la boutique 3D ne changent pas. Une fois désinstallé, le site fonctionne
exactement comme avant.

## Menus

| Menu | Contenu | Gestionnaire | Administrateur |
|---|---|---|---|
| Tableau de bord | Ventes du jour en DH, produits critiques, alertes en attente, analyses IA du mois (nombre, échecs, coût estimé). Chaque tuile ouvre la liste, le graphe ou le pivot correspondant. | oui | oui |
| Analyses IA → Analyses | Liste et fiche en lecture seule : statut, fournisseur, modèle, date, tentatives, durée, coût, appels au fournisseur. Bouton « Supprimer les données ». | lecture | lecture et suppression |
| Analyses IA → Journal des appels | Un enregistrement par appel au fournisseur : durée, tokens, statut, coût. Vues liste, graphe et pivot. | oui | oui |
| Catalogue → Produits | Action standard « Produits » du site (`website_sale`) : fiches, photo, prix, bouton de publication sur le site. | lecture | création, prix, photo, publication |
| Catalogue → Stock | Action standard « Inventaire physique » (`stock`) : quantités disponibles, saisie et application des comptages. | oui | oui |
| Catalogue → Réceptions | Action standard « Réceptions » (`stock`) : arrivages fournisseurs, validation. | oui | oui |
| Boutique → Alertes retour en stock | Filtres par produit et par état. Le bouton « Relancer » remet les erreurs en attente et lance l'envoi tout de suite. | oui | oui |
| Boutique → Bon pour la deuxième commande | Fiche du programme standard « Coupons pour la prochaine commande » : première commande payée sur le site d'au moins 100 DH TTC (hors analyse premium) → bon de 10 % valable 30 jours, à usage unique, non applicable à l'analyse premium. Onglet des bons générés. | lecture | modification |
| Réapprovisionnement | Produits critiques, Analyse ABC (écran de `smart_replenishment`), Notes fournisseurs. | oui | oui |
| Configuration → Analyse IA | Ouvre toujours l'unique fiche de configuration, relue depuis les paramètres enregistrés (aussi modifiables dans Paramètres → Conseiller IA) ; elle ne peut être ni dupliquée ni supprimée. Fournisseur, modèle, palier, plafonds, taux $ → DH. Affiche l'état de la clé (présente ou absente, jamais sa valeur) et les avertissements de production. Bouton « Tester la connexion ». | non | oui |
| Configuration → Boutique 3D | Interrupteur de la visite, catégories de chaque rayon, produits masqués. | non | oui |

## Sécurité

- **Alya Gestionnaire** : suivi au quotidien. Ce groupe inclut « Utilisateur stock » et « Ventes :
  tous les documents ». Une règle d'enregistrement lui cache les analyses dont les données ont été
  effacées.
- **Alya Administrateur** : inclut le gestionnaire et « Gestion des produits » (création, prix et
  publication des produits). Il a en plus les deux écrans de configuration et la suppression des
  données d'une analyse. Ce groupe n'est **pas** administrateur système. La
  page Paramètres → Conseiller IA reste réservée aux administrateurs système.
- **Catalogue** : les trois menus pointent vers les actions standard d'Odoo, sans modèle ni vue
  dupliqués. Les droits viennent des groupes impliqués : le gestionnaire (Utilisateur stock) lit
  les produits, compte et ajuste le stock et valide les réceptions ; seul l'administrateur crée ou
  modifie un produit et le publie sur le site.
- **Bon de deuxième commande** : programme standard de `website_sale_loyalty`, créé par
  `data/loyalty_data.xml`. Le module n'ajoute que deux réglages au programme : « Première
  commande uniquement » (une commande ne contenant qu'une analyse ne compte pas) et « Validité
  des bons (jours) ». La cliente voit son code sur la page de confirmation, dans `/my`, sur la page
  de sa commande et dans l'e-mail du bon (modèle « Alya Skin : bon pour la deuxième commande »,
  sans la carte PDF du modèle standard, dont le rendu échoue sans wkhtmltopdf) ; elle le saisit dans le champ « Appliquer » du
  panier.
- Pour attribuer un rôle : **Paramètres → Utilisateurs**, fiche de l'utilisateur, ligne
  « Alya Skin ».
- **Aucune vue n'affiche la photo, la clé ni le contenu brut du bilan.** La photo n'est jamais
  enregistrée nulle part. Ces deux points sont vérifiés par les tests.

## Journal et coût des analyses

Chaque appel au fournisseur IA crée une ligne dans le journal : fournisseur, modèle, durée,
tokens, statut et code d'erreur technique (par exemple « 429 »). La ligne ne contient jamais
l'image, la clé ni la réponse du modèle. Le journal commence à l'installation du module : les
analyses antérieures n'ont pas de durée.

Le coût est estimé ainsi :
- **Tarifs** : tarifs publics relevés en novembre 2026. Pour Gemini 3.5 Flash-Lite, 0,30 $ par
  million de tokens en entrée et 2,50 $ en sortie. Pour Gemini 3.8 Flash, 0,75 $ et 3,75 $, prix
  qui doublent au 1er janvier 2027. Ils sont définis dans `models/ai_call.py`
  (`PRICES_USD_PER_MILLION`).
- **Taux de change** : 1 $ = 10 DH par défaut, réglable dans Configuration → Analyse IA.
- **Autres fournisseurs** : pour un modèle sans tarif connu, comme Claude ou Groq, le coût reste à
  0 et la ligne est marquée « tarif inconnu ».

Un appel Gemini Flash-Lite réel coûte environ 0,007 DH.

## Boutique 3D

- **Rayons** : les sept rayons sont dessinés dans le code de la visite. L'administration choisit
  les catégories rangées dans les rayons 01, 02, 03, 04 et 07, mais **ne peut pas ajouter de
  rayon**.
- **Correspondance d'origine** : elle est reprise automatiquement à l'installation. Le bouton
  « Reprendre la correspondance d'origine » la restaure.
- **Catégories non rangées** : elles vont au rayon 07.
- **Produits masqués** : ils disparaissent des étagères 3D, mais restent en vente dans la
  boutique classique.
- **Visite désactivée** :
  - `/boutique-3d` redirige vers `/shop` ;
  - le catalogue 3D répond 404 ;
  - l'entrée « Visite 3D » du menu du site et le lien de la page d'accueil sont masqués.

## Tests

```bash
python odoo-bin -c odoo-alya.conf -d alya_test_auto -u alya_admin --test-enable --test-tags=/alya_admin --stop-after-init --http-port=8076
```

Les 17 tests vérifient :
- un gestionnaire ne peut ouvrir ni la configuration IA ni la configuration 3D, et ne voit pas le
  menu Configuration ;
- le menu Configuration → Analyse IA ouvre toujours la même fiche, relue depuis les paramètres,
  et aucune seconde fiche ne peut être créée ;
- les menus Catalogue pointent vers les actions standard, avec les droits de chaque rôle ;
- le bon de deuxième commande : règles du programme, bon reçu après la première commande,
  remise de 10 % hors analyse sur la deuxième, refus à la troisième utilisation, aucun bon pour
  une analyse seule, pour moins de 100 DH de produits ou pour une commande saisie au back-office ;
- un gestionnaire ne peut pas effacer une analyse, et la règle lui cache les analyses effacées ;
- la clé n'apparaît dans aucune donnée de la configuration, ni dans le journal ;
- aucune vue du module n'affiche de champ secret, et aucun champ photo n'existe ;
- le test de connexion envoie une requête texte sans image, et un refus 403 ne révèle pas la clé ;
- le journal enregistre les tokens et le coût, et compte les échecs (429) ;
- les chiffres et les tuiles du tableau de bord ;
- la relance des alertes en erreur ;
- la correspondance des rayons et le masquage des produits sur `/boutique-3d/products` ;
- l'interrupteur de la visite (redirection, 404, menu et lien d'accueil).

Les captures sont dans `design/screenshots/admin/`. Les comptes de démonstration des deux rôles,
`gestionnaire.alya@example.invalid` et `administrateur.alya@example.invalid`, ont leurs mots de
passe dans `data/demo/DEMO_CREDENTIALS.txt`, un fichier local jamais versionné.
