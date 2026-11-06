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
| Boutique → Alertes retour en stock | Filtres par produit et par état. Le bouton « Relancer » remet les erreurs en attente et lance l'envoi tout de suite. | oui | oui |
| Réapprovisionnement | Produits critiques, Analyse ABC (écran de `smart_replenishment`), Notes fournisseurs. | oui | oui |
| Configuration → Analyse IA | Fournisseur, modèle, palier, plafonds, taux $ → DH. Affiche l'état de la clé (présente ou absente, jamais sa valeur) et les avertissements de production. Bouton « Tester la connexion ». | non | oui |
| Configuration → Boutique 3D | Interrupteur de la visite, catégories de chaque rayon, produits masqués. | non | oui |

## Sécurité

- **Alya Gestionnaire** : suivi au quotidien. Ce groupe inclut « Utilisateur stock » et « Ventes :
  tous les documents ». Une règle d'enregistrement lui cache les analyses dont les données ont été
  effacées.
- **Alya Administrateur** : inclut le gestionnaire. Il a en plus les deux écrans de configuration
  et la suppression des données d'une analyse. Ce groupe n'est **pas** administrateur système. La
  page Paramètres → Conseiller IA reste réservée aux administrateurs système.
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

Les 10 tests vérifient :
- un gestionnaire ne peut ouvrir ni la configuration IA ni la configuration 3D, et ne voit pas le
  menu Configuration ;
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
