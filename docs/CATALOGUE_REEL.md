# Passage au catalogue réel

Ce guide explique comment remplacer le catalogue de démonstration par le catalogue réel de la parapharmacie, sans rien supprimer et sans casser les commandes.

## Vue d'ensemble

1. Copier le modèle et le remplir (une ligne par produit).
2. Déposer les photos dans `design/product_photos/`.
3. Valider le fichier (dry-run), corriger les erreurs.
4. Importer (`ALYA_APPLY=1`).
5. Archiver les produits de démonstration (sur accord).
6. Dérouler la checklist avant mise en ligne.

Tout est en dry-run par défaut. Rien n'est écrit sans `ALYA_APPLY=1`.

## 1. Remplir le fichier

Partir de l'un des modèles dans `data/templates/` :

| Fichier | Usage |
|---|---|
| `catalogue_reel.csv` | Séparateur `,` (LibreOffice, éditeurs de texte) |
| `catalogue_reel_excel.csv` | Séparateur `;` + BOM : s'ouvre directement dans Excel en français |
| `catalogue_reel_colonnes.csv` | Description de chaque colonne |
| `catalogue_reel_valeurs_autorisees.csv` | Valeurs autorisées (catégories, pays, étapes, types de peau, préoccupations, actifs) |

Copier le modèle choisi vers `data/catalogue_reel.csv` (c'est le fichier lu par défaut) et remplacer la ligne d'exemple. Le script accepte `,` et `;` (détection automatique) et l'UTF-8 avec ou sans BOM. Enregistrer depuis Excel en « CSV UTF-8 ».

### Colonnes obligatoires

`reference`, `marque`, `nom`, `categorie`, `prix_vente`, `pays`, `stock_initial`.

- **reference** : unique, par exemple `ALY-050`. Clé de mise à jour : une référence existante est mise à jour, une nouvelle est créée.
- **marque** + **nom** : le nom affiché est « marque nom ». Mettre le volume dans `format`, pas dans le nom.
- **categorie** : une des 7 catégories autorisées. Elle détermine aussi le rayon de la boutique 3D.
- **prix_vente** : en DH, nombre > 0 (`149.00` ou `149,00`).
- **pays** : une étiquette pays autorisée (Corée, Japon, France, Europe, États-Unis, Maroc).
- **stock_initial** : entier >= 0. Appliqué seulement si le produit n'a pas encore de stock en base (une relance n'écrase jamais le stock réel).

### Colonnes facultatives

`prix_achat`, `code_barres`, `format`, `description`, `seuil_reappro`, `etape_routine`, `utilisable_matin`, `utilisable_soir`, `types_peau`, `preoccupations`, `actifs`, `inci`, `eviter_peau_sensible`, `publie`.

- Plusieurs valeurs dans une cellule : clés séparées par `|` (`dry|normal`).
- Booléens : `1` ou `0` (`oui`/`non` acceptés).
- **Cellule vide = champ inchangé** lors d'une mise à jour. Pour un nouveau produit, `publie` vaut 0 par défaut : il reste en brouillon.
- Les produits importés ont toujours « Métadonnées de démonstration » = non.

### Ce que le guide routine et l'analyse IA exigent

| Champ | Effet s'il manque |
|---|---|
| `etape_routine` | Le produit n'apparaît dans aucune routine |
| `utilisable_matin` / `utilisable_soir` | Jamais proposé le matin / le soir |
| `types_peau` | Vide = proposé pour tous les types de peau |
| `preoccupations` | Le produit n'est pas privilégié pour une préoccupation |
| `actifs` | Les actifs forts (rétinol, AHA, BHA) ne sont pas détectés : exclusion du matin impossible |
| `inci` | La fiche affiche « Composition à vérifier sur l'emballage » |
| stock > 0 | Produit non proposé dans les routines |

Remplir `actifs` et `inci` d'après l'emballage, pas d'après une supposition.

## 2. Photos

Déposer une image par produit dans `design/product_photos/`, nommée comme la référence : `ALY-050.png` (`.jpg`, `.jpeg` et `.webp` acceptés).

À l'import, chaque photo est mise au carré 1024×1024 (sans recadrage), l'ancienne image est sauvegardée dans `design/backup_images/` (une seule fois), et une relance n'importe pas deux fois la même image. C'est la même logique que `scripts/import_product_photos.py`.

Les photos des 18 produits déjà validés sont dans `design/product_photos_candidates/` ; elles restent traitées par `import_product_photos.py`.

## 3. Valider (dry-run)

Hors Odoo (validation du fichier seule, aucune base touchée) :

```bash
python scripts/import_catalogue_reel.py
python scripts/import_catalogue_reel.py --csv data/catalogue_reel.csv
```

Le rapport indique, ligne par ligne :

```
  ERREUR ligne 4 [ALY-052] prix_vente : « 0 » doit être un nombre > 0
  AVERTISSEMENT ligne 2 [ALY-050] publication : produit publié sans : types de peau, INCI
```

- **Erreur** : référence en double, prix <= 0, valeur hors liste, stock non entier, pays inconnu, champ obligatoire vide. Une seule erreur bloque toute l'écriture (sauf `ALYA_IGNORE_ERRORS=1`, qui écrit les lignes valides et saute les autres).
- **Avertissement** : produit publié sans étape de routine, types de peau ou INCI. N'empêche pas l'import.

Dans Odoo shell, le dry-run affiche en plus le plan : `CRÉATION`, `MISE À JOUR` (avec les champs modifiés) ou `inchangé` pour chaque référence.

## 4. Importer

Depuis la racine du dépôt (voir `scripts/README.md` pour les chemins Odoo) :

```powershell
# Dry-run dans Odoo (plan complet, rien n'est écrit)
cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\import_catalogue_reel.py"

# Écriture réelle
$env:ALYA_APPLY="1"; cmd /c "C:\odoo19\venv\Scripts\python.exe C:\odoo19\odoo\setup\odoo shell -c C:\odoo19\odoo-alya.conf -d alya_skin_dev --no-http < scripts\import_catalogue_reel.py"
```

Avant d'écrire, le script sauvegarde les anciennes valeurs des champs modifiés dans `design/backup_catalogue/catalogue_AAAAMMJJ-HHMMSS.json` (et la liste des références créées). Ces dossiers de sauvegarde sont ignorés par Git. La ligne d'exemple `ALY-EXEMPLE` est validée mais jamais écrite. Rien n'est supprimé.

Options (variables d'environnement dans Odoo shell ; options `--apply`, `--ignore-errors`, `--archive-demo`, `--unarchive-demo`, `--csv` hors Odoo) :

| Variable | Effet |
|---|---|
| `ALYA_APPLY=1` | Écrire |
| `ALYA_IGNORE_ERRORS=1` | Écrire les lignes valides malgré des erreurs ailleurs |
| `ALYA_CATALOGUE_CSV=chemin` | Autre fichier que `data/catalogue_reel.csv` |
| `ALYA_ARCHIVE_DEMO=1` | Archiver les produits de démonstration (voir 5) |
| `ALYA_UNARCHIVE_DEMO=1` | Annuler cet archivage |

Une relance ne crée aucun doublon : les produits identiques sont marqués `inchangé`, aucune nouvelle sauvegarde n'est faite et le stock n'est pas réappliqué.

## 5. Archiver les produits de démonstration

Les produits Atlas Naturel (ALY-023 à 029) et de la marque maison (ALY-038 à 049) peuvent être archivés : ils sont dépubliés et passent en `active = False`. Ils disparaissent du site, de la boutique 3D et des routines, mais les commandes, lignes de vente et mouvements de stock restent intacts.

Sécurités : un produit n'est archivé que si sa référence **et** son nom correspondent à la démo (un produit réel qui reprendrait une référence ALY-0xx n'est pas touché), et jamais s'il figure dans votre fichier.

```powershell
# Voir la liste concernée (rien n'est archivé)
$env:ALYA_ARCHIVE_DEMO="1"; cmd /c "... odoo shell ... < scripts\import_catalogue_reel.py"

# Archiver (après accord)
$env:ALYA_ARCHIVE_DEMO="1"; $env:ALYA_APPLY="1"; cmd /c "... odoo shell ... < scripts\import_catalogue_reel.py"

# Annuler l'archivage
$env:ALYA_UNARCHIVE_DEMO="1"; $env:ALYA_APPLY="1"; cmd /c "... odoo shell ... < scripts\import_catalogue_reel.py"
```

Avant d'archiver les produits Atlas Naturel, vérifier que leurs remplaçants (vos propres photos) sont bien importés.

## 6. Checklist avant mise en ligne

- [ ] **Droits d'image** : chaque photo vient de vous, d'un fournisseur qui vous y autorise, ou d'une source dont la licence permet la vente en ligne. Les photos de `design/product_photos_candidates/` sont des visuels de marque en « licence non précisée » : obtenir l'accord écrit de la marque ou du distributeur avant publication.
- [ ] **Prix** : prix de vente TTC en DH vérifiés produit par produit ; prix d'achat renseignés pour les marges et les alertes.
- [ ] **Stock** : quantités réelles saisies ; seuils de réapprovisionnement (`seuil_reappro`) définis pour les produits sensibles.
- [ ] **Actifs et INCI** : `actifs` et `inci` renseignés d'après l'emballage, surtout pour le rétinol, l'AHA et le BHA (exclus du matin et des peaux sensibles).
- [ ] **Routine** : `etape_routine`, matin/soir, `types_peau` et `preoccupations` renseignés pour tous les produits publiés (aucun avertissement restant au dry-run).
- [ ] **Catégories** : toutes dans la liste autorisée ; une nouvelle catégorie doit être ajoutée au rayon voulu de la boutique 3D, sinon elle tombe dans le rayon « Corps, cheveux et coffrets ».
- [ ] **Photos** : une photo par produit, aucune illustration « Illustration de démonstration » encore visible sur les produits publiés.
- [ ] **Publication** : `publie = 1` seulement une fois tout validé ; relire la boutique et la boutique 3D.
- [ ] **Démonstration** : produits de démo archivés (étape 5) ; vérifier que les commandes existantes s'affichent toujours.
- [ ] **Sauvegarde** : copie de la base avant l'écriture réelle (en plus de `design/backup_catalogue/`).

## Tests

```bash
python -m unittest discover -s tests -v
```

Les tests couvrent la validation, la relance sans doublon, la mise à jour avec sauvegarde, le produit sans routine, l'import des photos et l'archivage, avec un magasin en mémoire (sans Odoo). Les écritures réelles passent par la classe `OdooStore`, qui n'est exécutée que dans Odoo shell : à tester une fois sur une copie de la base.
