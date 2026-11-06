# Rapport de recherche des photos produits (étape 2)

Périmètre : 30 produits de marques réelles (ALY-001 à 022 et 030 à 037). Atlas Naturel (023-029) et la marque maison (038-049) sont exclus, comme demandé. Rien n'a été modifié dans Odoo.

## Résultat : 18 candidats sur 30

ALY-001 à 006, 008, 011 à 015, 017, 020, 033, 034, 036, 037. Détails dans `sources.csv`, contrôle visuel dans `apercu.html`.

- Toutes les images viennent des sites officiels des marques (pages produit ou API produit publique). Aucune image de moteur de recherche ni de boutique tierce.
- Licence : aucune page ne précise de licence libre. Tout est noté « licence non précisée » : ce sont des visuels commerciaux de marque, tous droits réservés par défaut. Je n'ai pas lu les CGU de chaque site : à vérifier de ton côté avant publication.
- Les fichiers sont des JPEG recompressés (qualité 93) depuis la source, à la résolution d'origine (de 700 à 3000 px). Le carré 1024×1024 sera fait à l'étape 3.
- Confiance « moyenne » : 004, 008, 011, 013, 014 (variante ou nom de produit non strictement identique, voir la colonne `raison`).

## Produits sans photo fiable (12)

| Réf. | Produit | Raison |
|---|---|---|
| ALY-007 | Dr.Jart+ Ceramidin Cream | drjart.com renvoie 403 (accès refusé aux robots), toutes régions testées |
| ALY-009 | Isntree Hyaluronic Acid Toner | Aucun site officiel exploitable trouvé (isntree.com : 404 ; isntree.us : connexion refusée) |
| ALY-010 | Some By Mi AHA BHA PHA Miracle Serum | Aucun site officiel exploitable (somebymi.com : 404 ; somebymiusa.com : erreur TLS) |
| ALY-016 | Avène Cicalfate+ Restorative Cream | Image officielle trouvée (eau-thermale-avene.fr) mais seule la version 400 px est servie ; les tailles supérieures renvoient 403. Version 400 px rejetée (< 600 px) |
| ALY-018 | Vichy Minéral 89 Hyaluronic Serum | Seule image trouvée (vichy.es) : 535×535, rejetée. vichy.fr, vichy.ca et vichyusa.com renvoient 403 |
| ALY-019 | Vichy Capital Soleil UV-Age Daily | Idem : 500×500 sur vichy.es, rejetée |
| ALY-021 | Uriage Eau Thermale Water Cream | Image officielle de 200 px seulement (versions « show » 234×550), rejetée. Variante Rich/Light à confirmer aussi |
| ALY-022 | Uriage Bariéderm Cica-Cream | Idem : 200 px, rejetée |
| ALY-030 | Hada Labo Gokujyun Lotion | hadalabo.us hors ligne (« Site Offline »), hadalabo.com et hadalabo.jp injoignables |
| ALY-031 | Biore UV Aqua Rich Watery Essence | Le site US ne vend que « UV Aqua Rich Hydrating Facial Moisturizer SPF 50 » : produit différent, non retenu |
| ALY-032 | Anessa Perfect UV Milk | Aucun site officiel Shiseido trouvé ; anessa.com n'est pas la marque (autre société) |
| ALY-035 | ISDIN Fusion Water SPF 50 | Photo officielle trouvée (isdin.com, version FR-MA) mais avec bandeau promotionnel « Formule améliorée » et étoiles : rejetée |

## Sources inaccessibles ou bloquées

- **403 aux robots** : vichy.fr / .ca / vichyusa.com, laroche-posay.fr / .ca / .co.uk / .com.au / .us, drjart.com. Je n'ai pas insisté. La Roche-Posay a été récupérée via laroche-posay.es, Vichy via vichy.es.
- **Hors ligne ou injoignable** : hadalabo.us (hors ligne), hadalabo.jp, isntree.us, somebymi.com.
- **Open Beauty Facts non utilisé** : son robots.txt interdit `/api` et `/cgi` (donc la recherche) aux robots. Les seules requêtes pertinentes (fichier d'export complet) n'ont pas été téléchargées, car volumineuses ; à ton choix de les autoriser. Remarque : un test unique sur `/cgi/search.pl` a été envoyé au tout début, avant que j'aie lu ce robots.txt ; il n'a pas été répété.

## Points d'attention

- Le périmètre de 30 produits (001-022 + 030-037) n'est pas 25 comme indiqué ; j'ai traité les 30.
- Pause d'au moins 1,1 s entre chaque requête, User-Agent identifié.
- Certaines photos sont des visuels d'ambiance avec le produit seul (003, 004, 011, 037) ; les autres sont des packshots sur fond blanc ou neutre.
