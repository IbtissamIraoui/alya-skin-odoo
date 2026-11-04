# Guide de style Alya Skin

Charte appliquée au site Odoo 19 à partir de la maquette Stitch (`design/stitch/`)
et de la palette de marque. Ce document décrit les jetons, les composants et les règles à
respecter quand on modifie l'interface.

## Où se trouve le code

| Rôle | Fichier |
|---|---|
| Valeurs par défaut du site (polices, boutons pilule, palette choisie) | `stock_notify_website/static/src/scss/primary_variables.scss` (chargé **avant** celui de `website`) |
| Palette Odoo `alya` et déclaration des polices | `stock_notify_website/static/src/scss/palette.scss` (chargé **après** celui de `website`) |
| Jetons SCSS (`$alya-*`) et mixins | `stock_notify_website/static/src/scss/_alya_tokens.scss` (`web._assets_frontend_helpers`) |
| Polices locales | `stock_notify_website/static/src/fonts/` + `_fonts.scss` |
| Icônes locales | `stock_notify_website/static/src/icons/*.svg` (Material Symbols, Apache 2.0) |
| Un fichier par composant ou par page | `_base`, `_buttons`, `_cards`, `_header`, `_footer`, `_tabbar`, `_home`, `_shop`, `_product`, `_checkout`, `_guide`, `_login` |
| Analyse premium | `alyaskin_ai_advisor/static/src/scss/_analysis.scss` |
| Badges de réapprovisionnement (back-office) | `smart_replenishment/static/src/scss/replenishment_backend.scss` |

Le site ne charge rien depuis l'extérieur : pas de CDN, pas de Google Fonts, pas de script tiers.

## Couleurs

| Jeton | Valeur | Usage |
|---|---|---|
| `$alya-plum` | `#2E2229` | Texte principal, pied de page |
| `$alya-mauve` | `#6B4560` | Couleur principale : boutons, liens, états actifs |
| `$alya-rose` | `#A5687A` | Accents décoratifs, grands titres |
| `$alya-violet` | `#7F6A98` | Couleur secondaire |
| `$alya-cream` | `#FBF4F2` | Fond des pages |
| `$alya-surface` | `#F8EEEB` | Fond des blocs et des images |
| `$alya-border` | `#E6D5D3` | Bordures |
| `$alya-success` / `$alya-warning` / `$alya-error` | `#6F8F72` / `#C98B4B` / `#B5485D` | États |

Teintes claires reprises de Stitch : `$alya-mauve-tint #F0E2E7`, `$alya-rose-tint #F6E6EB`,
`$alya-violet-tint #ECE5F4`, `$alya-error-tint #FDE8EB`, `$alya-surface-high #EBDCD8`.

### Contraste (WCAG AA)

Sur fond crème, plusieurs couleurs de marque ne suffisent pas pour du petit texte :

| Couleur | Contraste sur crème | Pour du petit texte, utiliser |
|---|---|---|
| Rose `#A5687A` | 4,0:1 | `$alya-rose-text #8C5266` (5,5:1) |
| Violet `#7F6A98` | 4,4:1 | `$alya-violet-text #6A5683` (5,9:1) |
| Succès `#6F8F72` | 3,3:1 | `$alya-success-text #4F6B52` (5,4:1) |
| Alerte `#C98B4B` | 2,7:1 | `$alya-warning-text #8A5A26` (5,4:1) |

Mauve (7,3:1) et prune (14:1) passent partout. Le texte blanc sur mauve passe (7,9:1).

## Typographie

- **Titres** : Playfair Display 400/500/600 (et italique 400), via `@include alya-heading($taille)`.
- **Texte et boutons** : DM Sans 400/500/600/700.
- Mot mis en valeur dans un titre : `<em class="alya-accent">…</em>` (Playfair italique, mauve).
- Sur-titre en capitales : `.alya-eyebrow` (11 px, espacé, rose foncé).

## Formes et espacements

- Rayons : `.5rem` / `1rem` / `1.5rem` / `2rem`. Les boutons sont en pilule.
  Ce sont les valeurs du HTML Stitch, car `DESIGN.md` en donne d'autres.
- Arche : un rayon haut très grand (`6rem` à `20rem`) et des coins bas normaux, pour les cartes produit, le hero et les univers.
- Ombres très légères : `$alya-shadow`, `$alya-shadow-raised`.
- Gouttière : `1rem` sur mobile, `1.5rem` sur bureau. Sections : `3rem` sur mobile, `4.5rem` sur bureau.
- Point de rupture : `992px`, via `@include alya-mobile { … }` et `@include alya-desktop { … }`. Les styles sont écrits pour le mobile d'abord.

## Composants

| Classe | Description |
|---|---|
| `.alya-button` | Bouton pilule mauve. Variantes `--soft` (fond teinté), `--light` (blanc sur fond foncé), `--small`, `--block` |
| `.alya-round-button` | Bouton rond avec une icône seule |
| `.alya-card` | Bloc blanc arrondi, bordure fine. Variante `--surface` |
| `.alya-badge` | Pastille. Variantes `--rose`, `--violet`, `--success`, `--warning`, `--error`, `--solid` |
| `.alya-product-card` | Carte produit en arche, utilisée sur l'accueil et dans le guide |
| `.alya-icon .alya-icon--{nom}` | Icône SVG locale teintée par `currentColor`. Toujours avec `aria-hidden="true"` |
| `.alya-choice` | Réponse en carte cochable (radio ou case à cocher masquée, focus visible) |
| `.alya-tabbar` | Barre d'onglets fixe sur mobile : Accueil, Vitrine, Diagnostic, Panier |
| `.alya-tray` | Plateau de soins de la vitrine |
| `.alya-gauge` | Jauge, avec `role="meter"` |

Les classes historiques `alyaskin-*` et `alya-guide-*` restent stylées pour les pages premium.

## Règles d'intégration Odoo

- Les templates natifs s'héritent par `inherit_id` et `xpath`. Ne jamais copier un template du cœur d'Odoo.
- Couleurs et polices passent par les variables Odoo (`$o-website-values-palettes`, `$o-color-palettes`, `$o-theme-font-configs`), pas par `!important`.
- Une police sans clé `url` dans `$o-theme-font-configs` n'est pas demandée à Google.
- Dans les `url()` SCSS, écrire les chemins en entier, sans interpolation : Odoo les réécrit avant la compilation.
- Le compilateur Sass d'Odoo évalue `min()` et `max()` comme des fonctions Sass. Écrire plutôt `width: 100%; max-width: …`.
- Les ajouts au panier passent par la route standard `/shop/cart/add` (voir `vitrine.js`). Aucune route n'a été ajoutée.
- Textes en français, prix au format Odoo (`155,00 DH`), aucune allégation médicale.

## Écarts avec la maquette Stitch

| Élément de la maquette | Choix retenu |
|---|---|
| Jauges en % (42 %, « Indice 74/100 ») | Seule la confiance indicative, réellement renvoyée par l'IA, est affichée en jauge. Les préoccupations sont en puces |
| Bon d'achat 50 DH, prix barrés, livraison offerte, limite de 2 objectifs | Non repris : ces fonctions n'existent pas dans le code |
| « Pharmaciens », « ordonnance », « équipe médicale », « CNDP », horaires, adresse | Remplacés par des formulations neutres et les vraies données de la société |
| WhatsApp | Remplacé par « Nous écrire » (e-mail), faute de numéro WhatsApp confirmé |
| Plateau Matin / Soir | Un seul plateau, car les produits n'ont pas d'information matin ou soir |
| Images générées par l'IA | Images produits d'Odoo |
| Logo officiel | En attente de `design/logo-alya-skin.png`. Le SVG actuel et sa version blanche (`alyaskin-logo-white.svg`) servent de remplaçants |
