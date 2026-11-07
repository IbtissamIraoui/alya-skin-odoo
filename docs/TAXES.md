# Taxes et affichage des prix : constat et options

Statut : **analyse seulement, rien n'est modifié.** Les taux et le choix final sont à valider avec le comptable avant toute action.

## Constat (base alya_skin_dev, novembre 2026)

| Élément | Valeur actuelle |
|---|---|
| Plan comptable de la société | générique (`generic_coa`), pas le plan marocain |
| Pays fiscal de la société | États-Unis (alors que `l10n_ma` est installé) |
| Taxe de vente par défaut | « 15% » (taxe du plan générique) |
| Produits ALY-001 à ALY-037 | « TVA 20 % - simulation Alya Skin », prix **hors taxe** |
| Produits ALY-038 à ALY-049 (marque maison) | « 15% », prix hors taxe |
| Analyse de peau (50 DH) | aucune taxe |
| Affichage du site | « Taxes exclues » (déduit de l'option société « prix hors taxe ») |
| Liste de prix par défaut | « Par défaut » en USD (les listes Alya B2C/B2B sont en MAD) |

Conséquence visible : la boutique, la boutique 3D et le plateau « Au rituel » affichent le prix hors taxe (145 DH), puis le panier ajoute 20 % (174 DH). Les PDF de commande montrent HT + TVA. L'analyse reste à 50 DH partout, car elle n'a pas de taxe, ce qui est incohérent avec le reste du catalogue.

## Options

### A. Afficher les prix TTC sur le site

Passer l'affichage du site en « Taxes incluses », sans toucher aux prix enregistrés.

- Effet : 145 DH HT s'affiche 174 DH partout (boutique, 3D, panier, PDF cohérents).
- Avantage : un seul réglage, réversible.
- Limite : tous les prix publics augmentent de 20 % ; les produits de la marque maison restent à 15 % ; le plan comptable reste incorrect.

### B. Déclarer la TVA « prix TTC compris »

Configurer la taxe de vente en « incluse dans le prix » (et l'option société en prix TTC). Le prix saisi devient le prix final.

- Effet : 145 DH reste le prix payé ; la TVA est extraite (24,17 DH à 20 %, HT 120,83 DH).
- Avantage : les prix affichés aujourd'hui deviennent les prix réels, sans hausse pour la cliente.
- Limite : la marge HT baisse ; à faire sur la bonne taxe, donc idéalement après C.

### C. Appliquer le plan comptable marocain, puis B

Mettre la société sur le pays fiscal Maroc et le plan `l10n_ma`, utiliser les taxes de vente marocaines officielles (taux à confirmer par produit : 20 %, ou taux réduits éventuels pour certains produits de parapharmacie), puis les déclarer TTC comprises (B). Décider explicitement le traitement de l'analyse à 50 DH (taxable ou non).

## Recommandation

**C puis B**, avec les taux validés par le comptable. C'est la seule option qui rend la comptabilité juste ; B garde ensuite les prix affichés actuels comme prix finaux.

## Risques de changer le plan comptable sur une base qui contient déjà des factures

- Odoo refuse en général de remplacer un plan comptable dès que des écritures existent ; il faut soit une nouvelle société, soit une nouvelle base, soit une migration manuelle.
- Les factures, paiements et avoirs déjà validés gardent leurs comptes et leurs taxes d'origine ; ils ne sont pas recalculés et cohabiteraient avec les nouveaux comptes (rapports et déclarations de TVA mélangés).
- Les commandes en cours, les listes de prix et les positions fiscales référencent les anciennes taxes : il faut les réaffecter produit par produit.
- Les modules Alya qui lisent les prix (boutique 3D, routines, analyse, réapprovisionnement) et leurs tests utilisent `list_price` : un passage en TTC change les montants attendus.
- Recommandation pratique : faire l'essai sur une copie de la base, ou repartir d'une base neuve avec `l10n_ma` avant la mise en ligne réelle (les données actuelles sont des données de démonstration).
- Toujours faire une sauvegarde complète (pg_dump + filestore) avant toute modification.
