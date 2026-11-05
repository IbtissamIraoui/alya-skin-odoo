"""Test manuel de l'analyse IA réelle, à lancer dans « odoo shell » :

    set GEMINI_API_KEY=...        (ou ANTHROPIC_API_KEY / ALYA_AI_API_KEY selon le fournisseur)
    python odoo-bin shell -c odoo-alya.conf -d alya_skin_dev --no-http < scripts/test_ai_real.py

Lit les photos de design/test_photos/ (JPEG, PNG ou WebP, jamais versionnées), appelle le
fournisseur configuré dans Paramètres → Conseiller IA Alya et affiche pour chaque photo le bilan,
la durée et les tokens. Rien n'est enregistré en base. La clé n'est lue que dans l'environnement.
"""

import json
import os
import pathlib
import time

from odoo.exceptions import UserError

ROOT = pathlib.Path(os.environ.get("ALYA_PROJECT_ROOT") or pathlib.Path.cwd())
PHOTOS = ROOT / "design" / "test_photos"

service = env["alyaskin.ai.service"].sudo()
status = service.ai_status()
print("Fournisseur : %s · modèle : %s · palier : %s" % (status["label"], status["model"] or "-", status["tier"]))
for warning in status["warnings"]:
    print("  ! %s" % warning)
if status["code"] == "mock":
    print("  Le fournisseur est « mock » : le bilan sera fictif. Choisissez gemini dans les paramètres.")

files = sorted(path for path in PHOTOS.glob("*") if path.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
if not files:
    raise SystemExit("Aucune photo dans %s." % PHOTOS)

summaries = {}
for path in files:
    print("\n=== %s" % path.name)
    started = time.monotonic()
    try:
        image, mimetype = service.prepare_photo(path.read_bytes())
        payload = service.analyze_photo(image, mimetype, reference="test-manuel")
    except UserError as exc:
        print("  Refus : %s (%.1fs)" % (exc, time.monotonic() - started))
        continue
    meta = payload.pop("_meta")
    print("  Durée : %.1fs · tokens : %s" % (time.monotonic() - started, meta.get("tokens") or "non fournis"))
    print("  Qualité : %s" % ("ok" if payload["photo_quality"]["ok"] else ", ".join(payload["photo_quality"]["issues"])))
    print("  Type estimé : %s · confiance %d %%" % (payload["skin_type_estimate"], payload["confidence"] * 100))
    print("  Préoccupations : %s" % (", ".join(payload["concerns"]) or "aucune"))
    for observation in payload["observations"]:
        print("    - %s : %s" % (observation["zone"], observation["description"]))
    if payload["red_flags"]:
        print("  Avis dermatologique conseillé : %s" % ", ".join(payload["red_flags"]))
    summaries[path.name] = json.dumps(
        {key: payload[key] for key in ("skin_type_estimate", "concerns", "observations")}, sort_keys=True
    )

if len(summaries) >= 2:
    distinct = len(set(summaries.values()))
    print("\n%d bilans, %d différents : %s" % (
        len(summaries), distinct, "OK" if distinct > 1 else "ATTENTION, bilans identiques"))
env.cr.rollback()
