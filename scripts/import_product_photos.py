"""Importe les vraies photos validées (design/product_photos_candidates/) dans Odoo.

À exécuter via Odoo shell sur la base alya_skin_dev, depuis la racine du dépôt
(ou avec ALYA_PROJECT_ROOT). Idempotent.

  * Dry-run par défaut : n'écrit rien, affiche ce qui serait fait.
  * ALYA_APPLY=1 (équivalent de --apply, car odoo shell n'accepte pas d'options
    supplémentaires) : écrit réellement.

Pour chaque photo ALY-xxx.jpg listée dans sources.csv :
  1. l'image actuelle du produit est sauvegardée dans design/backup_images/
     (une seule fois : une sauvegarde existante n'est jamais écrasée, donc la
     relance ne remplace pas l'illustration d'origine par une vraie photo) ;
  2. la photo est mise au carré 1024x1024 (sans recadrage : marges de la couleur
     du bord de l'image) ;
  3. si l'image du produit est déjà identique, rien n'est écrit.

Les produits sans photo dans sources.csv gardent leur illustration (la mention
« Illustration de démonstration » est dessinée dans ces PNG : elle ne reste donc
affichée que pour eux).

Hors Odoo (python scripts/import_product_photos.py), seul le contrôle des
images est fait : aucune base n'est touchée.
"""

import base64
import csv
import hashlib
import io
import json
import os
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(os.environ.get("ALYA_PROJECT_ROOT") or Path.cwd())
CANDIDATES = ROOT / "design" / "product_photos_candidates"
BACKUP = ROOT / "design" / "backup_images"
APPLY = os.environ.get("ALYA_APPLY") == "1" or "--apply" in sys.argv
SIZE = 1024


def square(path):
    """Retourne les octets JPEG 1024x1024 de la photo, sans la recadrer."""
    img = Image.open(path).convert("RGB")
    w, h = img.size
    scale = SIZE / max(w, h)
    img = img.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    if img.size != (SIZE, SIZE):
        edge = [img.getpixel(p) for p in (
            (0, 0), (img.width - 1, 0), (0, img.height - 1), (img.width - 1, img.height - 1))]
        bg = tuple(sorted(c[i] for c in edge)[len(edge) // 2] for i in range(3))
        canvas = Image.new("RGB", (SIZE, SIZE), bg)
        canvas.paste(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
        img = canvas
    out = io.BytesIO()
    img.save(out, "JPEG", quality=92, optimize=True)
    return out.getvalue()


def extension(raw):
    fmt = (Image.open(io.BytesIO(raw)).format or "png").lower()
    return {"jpeg": "jpg"}.get(fmt, fmt)


rows = list(csv.DictReader(open(CANDIDATES / "sources.csv", encoding="utf-8-sig")))
in_odoo = "env" in globals()
print(f"{'APPLY' if APPLY and in_odoo else 'DRY-RUN'} : {len(rows)} photos validées")
if APPLY and not in_odoo:
    print("--apply ignoré hors Odoo shell : seul le contrôle des images est fait.")

if APPLY and in_odoo:
    BACKUP.mkdir(parents=True, exist_ok=True)
manifest_path = BACKUP / "manifest.json"
manifest = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}

counts = {"importées": 0, "inchangées": 0, "erreurs": 0}
for row in rows:
    code, name = row["reference"], row["nom"]
    try:
        photo = square(CANDIDATES / row["fichier"])
    except Exception as exc:  # fichier absent ou illisible
        print(f"  ERREUR {code} : {exc}")
        counts["erreurs"] += 1
        continue
    digest = hashlib.sha256(photo).hexdigest()

    if not in_odoo:
        print(f"  ok     {code} {len(photo) // 1024} Ko {name}")
        continue

    product = env["product.template"].sudo().search([("default_code", "=", code)], limit=1)
    if not product:
        print(f"  ERREUR {code} : produit introuvable ({name})")
        counts["erreurs"] += 1
        continue
    current = base64.b64decode(product.image_1920) if product.image_1920 else b""
    if current == photo:
        print(f"  =      {code} déjà à jour")
        counts["inchangées"] += 1
        continue

    backup_exists = any(BACKUP.glob(f"{code}.*"))
    if current and not backup_exists:
        target = BACKUP / f"{code}.{extension(current)}"
        print(f"  backup {code} -> {target.relative_to(ROOT)}")
        if APPLY:
            target.write_bytes(current)
    print(f"  import {code} {name} (sha {digest[:10]})")
    if APPLY:
        product.write({"image_1920": base64.b64encode(photo)})
        manifest[code] = {"sha256": digest, "source": row["url_page_produit"]}
    counts["importées"] += 1

if APPLY and in_odoo:
    manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), "utf-8")
    env.cr.commit()
print(counts)
