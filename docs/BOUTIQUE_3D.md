# Boutique 3D Alya Skin

Visite à la première personne du magasin d'El Jadida, à l'adresse `/boutique-3d`, ou par le lien
« Visite 3D » du menu et de l'accueil. Elle est fournie par le module `alya_shop_3d`. La boutique
classique `/shop` reste la boutique par défaut et la page indexée. La visite 3D n'est pas dans le
sitemap, et elle n'ajoute ni modèle ni droit, et ne modifie aucune route existante.

## Parcours

Le visiteur passe la porte, suit l'allée centrale (bande claire et flèches au sol), puis atteint
la caisse au fond.

| Zone | Position (z) | Contenu |
|---|---|---|
| Entrée | 3,5 | Façade, enseigne, plantes |
| 01 Nettoyants | 0 | Étagères des deux côtés |
| 02 Sérums | −4,8 | Étagères des deux côtés |
| 03 Crèmes | −9,6 | Étagères des deux côtés |
| 04 Protection solaire | −14,4 | Étagères des deux côtés |
| 05 Guide routine | −19,2, à gauche | Borne : un clic ouvre `/guide-routine` |
| 06 Analyse de peau IA | −19,2, à droite | Cabine : un clic ouvre `/guide-routine-premium` |
| 07 Corps, cheveux et coffrets | −24 | Étagères des deux côtés |
| Caisse | −28,6 | Écran du panier, bouton « Passer à la caisse » vers `/shop/cart` |

La cabine 06 ouvre la page d'achat existante de `alyaskin_ai_advisor` et ne met pas l'analyse
directement au panier, car cette page fait accepter les conditions avant le paiement (route
`/alya/skin-analysis/checkout`). Le prix affiché sur la cabine vient du produit
`alyaskin_ai_advisor.analysis_service_product`. Ce produit n'est jamais posé sur les étagères.

## Structure du module

```
custom_addons/alya_shop_3d/
├── controllers/main.py          Routes /boutique-3d, /boutique-3d/products, /boutique-3d/panier ; liste AISLES
├── views/alya_shop_3d_templates.xml   Page, HUD, mini-carte, fiche, liste ; avis de repli sur /shop ; lien accueil
├── data/website_menu.xml        Entrée « Visite 3D » du menu
├── static/lib/three/            Three.js r170 (local, licence MIT)
├── static/src/scss/alya_shop_3d.scss
├── static/src/js/
│   ├── alya-main.js      Détection WebGL et repli, boucle, sélection, panier, mini-carte
│   ├── api.js            Catalogue, panier (/shop/cart/add), alerte de retour en stock
│   ├── scene.js          Moteur, caméra, lumières, FPS (DPR 1 automatique sous 40 fps)
│   ├── shelves.js        Étagères instanciées, atlas d'images, produits en InstancedMesh
│   ├── store-builder.js  LAYOUT (plan), murs, plafond, sol, panneaux, rayons, chargement progressif
│   ├── stations.js       Borne 05, cabine 06, caisse
│   ├── controls.js       Clavier, souris, joystick tactile
│   └── ui.js             Interface HTML : chargement, fiche produit, liste, aide, mini-carte
└── tests/test_shop_3d_products.py
```

Le contrôleur génère une import map qui ajoute à chaque module JS sa date de modification
(`?v=…`). Comme Odoo garde les fichiers statiques en cache pendant 7 jours, cette version permet
qu'une mise à jour soit prise en compte immédiatement. Si vous ajoutez un fichier JS, ajoutez-le
aussi à `JS_FILES`.

## Données

`/boutique-3d/products` renvoie trois listes :

- `aisles` : les rayons, avec leur code, leur nom et leur URL pour 05 et 06 ;
- `products` : les produits vendables et publiés du site, sauf l'analyse IA ;
- `services` : le prix de l'analyse IA.

Chaque produit indique son rayon, son prix en DH, son image, son stock plafonné à « 10+ », ses
types de peau et ses préoccupations. Une catégorie qui n'est rangée dans aucun rayon va au rayon
07.

## Performances

- **Chargement progressif** : au démarrage, la visite charge seulement les images du rayon 01.
  Un rayon charge son atlas quand le visiteur arrive à moins de 9 m.
- **Libération de la mémoire** : la visite garde au plus 3 rayons en mémoire. Au-delà, ou si le
  tas JavaScript dépasse 70 % de sa limite, elle libère le rayon le plus lointain.
- **Draw calls** : les étagères, les plantes, les spots et les flèches au sol sont instanciés. Un
  rayon de produits coûte 2 draw calls, car il n'utilise qu'un atlas. Un panneau suspendu en coûte
  2. Au total, une vue en demande entre 25 et 65.
- **Résolution** : le pixel ratio est plafonné à 2. Il passe à 1 si la scène reste sous 40 fps
  pendant 3 secondes.
- **Repli** : sans WebGL, ou sur un appareil modeste (2 Go de mémoire ou 2 cœurs au plus, mode
  économie de données), la visite redirige vers `/shop?alya3d=…`. Cette page propose « Réessayer
  la visite 3D » (`/boutique-3d?forcer=1`).
- **Compteur** : ajoutez `?fps=1` à l'URL pour afficher le rayon courant, les FPS et les draw
  calls.

## Ajouter un rayon

1. Dans `controllers/main.py`, ajoutez une entrée à `AISLES`, par exemple
   `{"code": "08", "name": "Bébé", "categories": ["Bébé"]}`. Les noms de catégorie doivent être
   exactement ceux de `product.category`.
2. Dans `static/src/js/store-builder.js`, ajoutez la section dans `LAYOUT.aisles`, par exemple
   `"08": { z: -33.6, accent: ACCENTS.rose, code: ACCENTS.plum, teleport: { x: 0, z: -30.8, yaw: 0 } }`.
   Le pas entre deux rayons est de 4,8 m. Reculez ensuite `BACK_Z`, `LAYOUT.checkoutZ` et
   `LAYOUT.bounds.minZ` de la même distance.
3. Les étagères, le panneau suspendu, le chargement progressif, la mini-carte et le menu « Aller
   au rayon » se mettent à jour à partir de ces deux listes. Un rayon sans produit affiche
   « Rayon en cours de réassort ».
4. Ajoutez un cas dans `test_each_category_lands_in_its_aisle`, puis lancez les tests (voir
   ci-dessous).

Une station sans produit, comme une borne, s'ajoute dans `stations.js`. Pour la rendre cliquable,
appelez `makeStation(mesh, { name, price_label, url })`, puis ajoutez le mesh à `interactive`
dans `buildStations`.

## Remplacer les images

- **Produits** : les photos viennent du champ image du produit dans Odoo, via `image_256` pour les
  étagères et `image_512` pour la fiche. Il suffit donc de changer la photo dans la fiche produit
  du back-office. La visite les assemble en un atlas par rayon, avec une case de 256 px au plus.
  Une image carrée au fond clair donne le meilleur rendu.
- **Logo de l'enseigne** : la visite lit `stock_notify_website/static/img/alyaskin-logo.svg`.
  Pour changer le logo, remplacez ce fichier.
- **Textes des panneaux, de la borne, de la cabine et de la caisse** : ils sont dessinés en
  canvas dans `store-builder.js` (`aisleSign`, `shelfNotice`) et dans `stations.js`. Il n'y a
  donc aucun fichier image à remplacer : modifiez le texte ou la couleur dans le code.
- **WebP** : Odoo sert les photos produits dans leur format d'origine. Pour alléger la page,
  importez les photos en WebP dans les fiches produits. Le navigateur les lit telles quelles.

## Tests et recette

```
python odoo-bin -c odoo-alya.conf -d alya_test_auto -u alya_shop_3d --test-enable --test-tags=/alya_shop_3d --stop-after-init --http-port=8076
```

Les tests vérifient :

- la répartition des catégories dans les rayons, et le rayon 07 par défaut ;
- l'exclusion de l'analyse 50 DH des étagères, et son prix sur la cabine ;
- le plafond « 10+ » et la rupture de stock ;
- la page, la mini-carte et la caisse ;
- le repli vers `/shop` avec le lien « Réessayer la visite 3D » ;
- le panier vide.

Les captures de recette (1440 px et 390 px) sont dans `design/screenshots/boutique3d-*.png`.
