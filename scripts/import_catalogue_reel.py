"""Importe le catalogue réel de la parapharmacie depuis un fichier CSV.

Deux façons de l'exécuter (voir docs/CATALOGUE_REEL.md) :

* Hors Odoo (python scripts/import_catalogue_reel.py [options]) : validation du
  fichier uniquement, aucune base n'est touchée.
* Dans Odoo shell (base alya_skin_dev) : plan complet (créations / mises à jour)
  et, avec ALYA_APPLY=1, écriture.

Dry-run par défaut. Rien n'est supprimé. Une ligne par produit, clé = référence.
Une cellule vide laisse le champ inchangé lors d'une mise à jour.

Options (variable d'environnement dans Odoo shell, option en ligne de commande hors
Odoo) :
  ALYA_APPLY=1             --apply            écrire réellement
  ALYA_IGNORE_ERRORS=1     --ignore-errors    écrire les lignes valides même si d'autres
                                              lignes sont invalides
  ALYA_ARCHIVE_DEMO=1      --archive-demo     dépublier et archiver les produits de démo
  ALYA_UNARCHIVE_DEMO=1    --unarchive-demo   annuler l'archivage des produits de démo
  ALYA_CATALOGUE_CSV=...   --csv ...          fichier à importer (défaut : data/catalogue_reel.csv,
                                              sinon le modèle data/templates/catalogue_reel.csv)

Avant toute écriture, les valeurs modifiées sont sauvegardées dans
design/backup_catalogue/ ; les anciennes images dans design/backup_images/.
"""

import csv
import io
import json
import os
import re
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(os.environ.get("ALYA_PROJECT_ROOT") or Path.cwd())
SCRIPTS = Path(__file__).resolve().parent if "__file__" in globals() else ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

TEMPLATES = ROOT / "data" / "templates"
BACKUP_CATALOGUE = ROOT / "design" / "backup_catalogue"
BACKUP_IMAGES = ROOT / "design" / "backup_images"
PHOTOS = ROOT / "design" / "product_photos"
PHOTO_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")

REQUIRED = ["reference", "marque", "nom", "categorie", "prix_vente", "pays", "stock_initial"]
OPTIONAL = ["prix_achat", "code_barres", "format", "description", "seuil_reappro", "etape_routine",
            "utilisable_matin", "utilisable_soir", "types_peau", "preoccupations", "actifs", "inci",
            "eviter_peau_sensible", "publie"]
EXAMPLE_PREFIX = "ALY-EXEMPLE"
REFERENCE_RE = re.compile(r"^[A-Z0-9][A-Z0-9._-]{1,39}$")
BARCODE_RE = re.compile(r"^(\d{8}|\d{12,14})$")
TRUE = {"1", "oui", "true", "vrai", "yes"}
FALSE = {"0", "non", "false", "faux", "no"}

# Produits de démonstration à archiver : référence ET nom doivent correspondre, pour ne
# jamais archiver un produit réel qui aurait repris une référence ALY-0xx.
DEMO_REFERENCES = {f"ALY-{n:03d}" for n in list(range(23, 30)) + list(range(38, 50))}


def is_demo_name(name):
    return name.startswith("Atlas Naturel") or "de démonstration" in name


# --------------------------------------------------------------------------- lecture


def load_allowed(path=None):
    """Valeurs autorisées par champ, lues dans catalogue_reel_valeurs_autorisees.csv."""
    path = path or TEMPLATES / "catalogue_reel_valeurs_autorisees.csv"
    allowed = {}
    with open(path, encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            allowed.setdefault(row["champ"], set()).add(row["valeur"])
    return allowed


def read_catalogue(path):
    """Lit un CSV (séparateur , ou ; détecté, UTF-8 avec ou sans BOM).

    Retourne (lignes, colonnes_inconnues, colonnes_manquantes) ; chaque ligne est
    un dict {colonne: texte} avec son numéro de ligne dans '_line'.
    """
    text = Path(path).read_bytes().decode("utf-8-sig")
    header = text.splitlines()[0] if text.strip() else ""
    delimiter = ";" if header.count(";") > header.count(",") else ","
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    table = [row for row in reader]
    if not table:
        return [], [], list(REQUIRED)
    columns = [c.strip().lower() for c in table[0]]
    unknown = [c for c in columns if c and c not in REQUIRED + OPTIONAL]
    missing = [c for c in REQUIRED if c not in columns]
    rows = []
    for number, cells in enumerate(table[1:], start=2):
        if not any(cell.strip() for cell in cells):
            continue
        row = {col: (cells[i].strip() if i < len(cells) else "") for i, col in enumerate(columns)}
        row["_line"] = number
        rows.append(row)
    return rows, unknown, missing


# ------------------------------------------------------------------------ validation


def _decimal(text):
    try:
        return Decimal(text.replace(",", ".").replace(" ", ""))
    except InvalidOperation:
        return None


def _bool(text):
    value = text.strip().lower()
    return True if value in TRUE else False if value in FALSE else None


def _keys(text):
    return [k.strip() for k in text.split("|") if k.strip()]


def validate(rows, allowed):
    """Valide chaque ligne. Retourne (erreurs, avertissements, valeurs par référence).

    erreurs / avertissements : listes de (ligne, référence, champ, message).
    valeurs : {référence: dict logique prêt à écrire} pour les lignes valides.
    """
    errors, warnings, values = [], [], {}
    seen_refs, seen_barcodes = {}, {}
    for row in rows:
        line, ref = row["_line"], row.get("reference", "").upper()
        row_errors = []

        def err(field, message):
            row_errors.append((line, ref or "?", field, message))

        for field in REQUIRED:
            if not row.get(field):
                err(field, "valeur obligatoire manquante")
        if ref:
            if not REFERENCE_RE.match(ref):
                err("reference", f"« {ref} » : lettres, chiffres, . _ - uniquement (2 à 40 caractères)")
            elif ref in seen_refs:
                err("reference", f"référence déjà utilisée à la ligne {seen_refs[ref]}")
            else:
                seen_refs[ref] = line
        price = _decimal(row["prix_vente"]) if row.get("prix_vente") else None
        if row.get("prix_vente") and (price is None or price <= 0):
            err("prix_vente", f"« {row['prix_vente']} » doit être un nombre > 0")
        cost = None
        if row.get("prix_achat"):
            cost = _decimal(row["prix_achat"])
            if cost is None or cost < 0:
                err("prix_achat", f"« {row['prix_achat']} » doit être un nombre >= 0")
        if row.get("categorie") and row["categorie"] not in allowed.get("categorie", set()):
            err("categorie", f"« {row['categorie']} » inconnue (voir valeurs autorisées)")
        if row.get("pays") and row["pays"] not in allowed.get("pays", set()):
            err("pays", f"« {row['pays']} » inconnu (voir valeurs autorisées)")
        stock = None
        if row.get("stock_initial"):
            if re.fullmatch(r"\d+", row["stock_initial"]):
                stock = int(row["stock_initial"])
            else:
                err("stock_initial", f"« {row['stock_initial']} » doit être un entier >= 0")
        threshold = None
        if row.get("seuil_reappro"):
            if re.fullmatch(r"\d+", row["seuil_reappro"]):
                threshold = int(row["seuil_reappro"])
            else:
                err("seuil_reappro", f"« {row['seuil_reappro']} » doit être un entier >= 0")
        barcode = row.get("code_barres", "")
        if barcode:
            if not BARCODE_RE.match(barcode):
                err("code_barres", f"« {barcode} » : 8, 12, 13 ou 14 chiffres attendus")
            elif barcode in seen_barcodes:
                err("code_barres", f"code-barres déjà utilisé à la ligne {seen_barcodes[barcode]}")
            else:
                seen_barcodes[barcode] = line
        step = row.get("etape_routine", "")
        if step and step not in allowed.get("etape_routine", set()):
            err("etape_routine", f"« {step} » inconnue (voir valeurs autorisées)")
        lists = {}
        for field, key in (("types_peau", "types_peau"), ("preoccupations", "preoccupations"), ("actifs", "actifs")):
            lists[field] = _keys(row.get(field, ""))
            for item in lists[field]:
                if item not in allowed.get(key, set()):
                    err(field, f"« {item} » inconnu (voir valeurs autorisées)")
        flags = {}
        for field in ("utilisable_matin", "utilisable_soir", "eviter_peau_sensible", "publie"):
            if row.get(field):
                flags[field] = _bool(row[field])
                if flags[field] is None:
                    err(field, f"« {row[field]} » : 1 ou 0 attendu")
        if row_errors:
            errors.extend(row_errors)
            continue

        v = {
            "name": f"{row['marque']} {row['nom']}".strip(),
            "list_price": float(price),
            "categ_name": row["categorie"],
            "origin_tag": row["pays"],
            "alya_metadata_demo_only": False,
            "_stock": stock,
            "_example": ref.startswith(EXAMPLE_PREFIX),
        }
        if cost is not None:
            v["standard_price"] = float(cost)
        if barcode:
            v["barcode"] = barcode
        if row.get("description") or row.get("format"):
            parts = []
            if row.get("format"):
                parts.append(f"Format : {row['format']}.")
            if row.get("description"):
                parts.append(row["description"])
            v["description_sale"] = " ".join(parts)
        if threshold is not None:
            v["sr_manual_threshold"] = float(threshold)
        if step:
            v["alya_routine_step"] = step
        if "utilisable_matin" in flags:
            v["alya_use_morning"] = flags["utilisable_matin"]
        if "utilisable_soir" in flags:
            v["alya_use_evening"] = flags["utilisable_soir"]
        if lists["types_peau"]:
            v["alya_skin_types"] = sorted(lists["types_peau"])
        if lists["preoccupations"]:
            v["alya_concerns"] = sorted(lists["preoccupations"])
        if lists["actifs"]:
            v["alya_actives"] = sorted(lists["actifs"])
        if row.get("inci"):
            v["alya_inci_actives"] = row["inci"]
        if "eviter_peau_sensible" in flags:
            v["alya_sensitive_avoid"] = flags["eviter_peau_sensible"]
        if "publie" in flags:
            v["is_published"] = flags["publie"]
        values[ref] = v
        if step and not (flags.get("utilisable_matin") or flags.get("utilisable_soir")):
            warnings.append((line, ref, "utilisable_matin/soir",
                             "étape de routine renseignée mais ni matin ni soir : jamais proposé dans une routine"))
    return errors, warnings, values


def publication_warnings(ref, effective, line=0):
    """Avertissements pour un produit publié : ce qui manque pour le guide et l'analyse IA."""
    if not effective.get("is_published"):
        return []
    missing = []
    if not effective.get("alya_routine_step"):
        missing.append("étape de routine")
    if not effective.get("alya_skin_types"):
        missing.append("types de peau")
    if not effective.get("alya_inci_actives"):
        missing.append("INCI")
    if not missing:
        return []
    return [(line, ref, "publication", "produit publié sans : " + ", ".join(missing))]


def format_report(items, label):
    return [f"  {label} ligne {line} [{ref}] {field} : {message}" for line, ref, field, message in items]


# --------------------------------------------------------------------- plan / écriture

DIFF_IGNORED = {"_stock", "_example"}


def same(a, b):
    if isinstance(a, float) or isinstance(b, float):
        try:
            return round(float(a or 0), 2) == round(float(b or 0), 2)
        except (TypeError, ValueError):
            return False
    return a == b


def plan_changes(values, store):
    """Pour chaque référence : action (create/update/unchanged) et champs à écrire."""
    plan = []
    for ref, wanted in values.items():
        existing = store.read(ref)
        write = {k: v for k, v in wanted.items() if k not in DIFF_IGNORED}
        if existing is None:
            plan.append({"ref": ref, "action": "create", "write": write, "old": {}, "stock": wanted["_stock"],
                         "example": wanted["_example"]})
            continue
        changed = {k: v for k, v in write.items() if not same(existing.get(k), v)}
        plan.append({"ref": ref, "action": "update" if changed else "unchanged", "write": changed,
                     "old": {k: existing.get(k) for k in changed}, "stock": wanted["_stock"],
                     "example": wanted["_example"], "existing": existing})
    return plan


def find_photo(ref, photos_dir=None):
    for ext in PHOTO_EXTENSIONS:
        path = (photos_dir or PHOTOS) / f"{ref}{ext}"
        if path.exists():
            return path
    return None


def run_import(rows, allowed, store, apply=False, ignore_errors=False, backup_dir=None, images_backup_dir=None,
               photos_dir=None, out=print):
    """Valide, planifie et (si apply) écrit. Retourne un dict de résultats."""
    from photo_utils import extension, square

    errors, warnings, values = validate(rows, allowed)
    result = {"errors": errors, "warnings": warnings, "written": False, "plan": [], "photos": []}
    for line in format_report(errors, "ERREUR"):
        out(line)
    out(f"{len(rows)} ligne(s) lue(s) : {len(values)} valide(s), {len({e[0] for e in errors})} en erreur.")
    if errors and not ignore_errors:
        out(f"{len(errors)} erreur(s) : aucune écriture (utilisez ALYA_IGNORE_ERRORS=1 pour écrire les lignes valides).")
        return result

    lines = {r.get("reference", "").upper(): r["_line"] for r in rows}
    plan = plan_changes(values, store) if store else []
    n_errors = len(errors)
    for item in plan:
        wanted = values[item["ref"]]
        effective = dict(item.get("existing") or {})
        effective.update({k: v for k, v in wanted.items() if not k.startswith("_")})
        warnings.extend(publication_warnings(item["ref"], effective, lines.get(item["ref"], 0)))
        # un code-barres déjà pris par un autre produit ferait échouer Odoo à l'écriture
        barcode = item["write"].get("barcode")
        owner = store.barcode_owner(barcode) if barcode else None
        if owner and owner != item["ref"]:
            errors.append((lines.get(item["ref"], 0), item["ref"], "code_barres", f"déjà utilisé par {owner}"))
    if not store:
        for ref, wanted in values.items():
            warnings.extend(publication_warnings(ref, wanted, lines.get(ref, 0)))
    for line in format_report(warnings, "AVERTISSEMENT"):
        out(line)
    if errors[n_errors:]:
        for line in format_report(errors[n_errors:], "ERREUR"):
            out(line)
        if not ignore_errors:
            out("Aucune écriture.")
            return result

    todo = [p for p in plan if not p["example"]]
    for p in plan:
        label = {"create": "CRÉATION", "update": "MISE À JOUR", "unchanged": "inchangé"}[p["action"]]
        suffix = " (ligne d'exemple : ignorée à l'écriture)" if p["example"] else ""
        detail = ", ".join(p["write"]) if p["action"] != "unchanged" else ""
        out(f"  {label:11} {p['ref']} {detail}{suffix}")
        photo = find_photo(p["ref"], photos_dir)
        if photo and not p["example"]:
            result["photos"].append((p["ref"], photo))
    result["plan"] = plan
    if not plan:
        out("  (plan non évalué hors Odoo : seules les validations ont été faites)")

    if not apply:
        out("DRY-RUN : rien n'a été écrit.")
        return result

    # sauvegarde préalable des valeurs modifiées
    backup = {"date": datetime.now().isoformat(timespec="seconds"), "updated": {}, "created": []}
    for p in todo:
        if p["action"] == "update":
            backup["updated"][p["ref"]] = p["old"]
        elif p["action"] == "create":
            backup["created"].append(p["ref"])
    if backup["updated"] or backup["created"]:
        folder = backup_dir or BACKUP_CATALOGUE
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"catalogue_{datetime.now():%Y%m%d-%H%M%S}.json"
        path.write_text(json.dumps(backup, indent=1, ensure_ascii=False), "utf-8")
        out(f"Sauvegarde : {path}")

    for p in todo:
        if p["action"] == "create":
            store.create(p["ref"], p["write"])
        elif p["action"] == "update":
            store.write(p["ref"], p["write"])
        if p["action"] != "unchanged" and p["stock"]:
            store.set_initial_stock(p["ref"], p["stock"])  # ne fait rien si du stock existe déjà
    for ref, photo in result["photos"]:
        data = square(photo)
        current = store.get_image(ref)
        if current == data:
            continue
        folder = images_backup_dir or BACKUP_IMAGES
        if current and not any(folder.glob(f"{ref}.*")):
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{ref}.{extension(current)}").write_bytes(current)
        store.set_image(ref, data)
        out(f"  photo       {ref} importée depuis {photo.name}")
    store.commit()
    result["written"] = True
    out("Écriture terminée.")
    return result


# ------------------------------------------------------------------- produits de démo


def demo_products(store):
    """Produits de démonstration trouvés en base (référence ET nom correspondent)."""
    found = []
    for ref in sorted(DEMO_REFERENCES):
        snap = store.read(ref, include_archived=True)
        if snap and is_demo_name(snap["name"]):
            found.append((ref, snap))
    return found


def archive_demo(store, apply=False, protected=(), out=print):
    found = [(r, s) for r, s in demo_products(store) if r not in protected]
    if not found:
        out("Aucun produit de démonstration à archiver.")
        return []
    out(f"Produits de démonstration concernés ({len(found)}) :")
    for ref, snap in found:
        state = "déjà archivé" if not snap.get("active", True) else "publié" if snap.get("is_published") else "non publié"
        out(f"  {ref} {snap['name']} ({state})")
    if not apply:
        out("DRY-RUN : rien n'est archivé. Relancez avec ALYA_APPLY=1 et ALYA_ARCHIVE_DEMO=1 pour confirmer.")
        return found
    for ref, snap in found:
        if snap.get("active", True):
            store.archive(ref)
    store.commit()
    out("Archivage terminé (commandes, lignes de vente et stock conservés).")
    return found


def unarchive_demo(store, apply=False, out=print):
    found = [(r, s) for r, s in demo_products(store) if not s.get("active", True)]
    out(f"Produits de démonstration archivés : {len(found)}")
    for ref, snap in found:
        out(f"  {ref} {snap['name']}")
    if apply:
        for ref, _snap in found:
            store.unarchive(ref)
        store.commit()
        out("Produits de démonstration réactivés et republiés.")
    else:
        out("DRY-RUN : rien n'est modifié.")
    return found


# ------------------------------------------------------------------------- Odoo


class OdooStore:
    """Accès Odoo : toutes les écritures passent ici (voir FakeStore dans les tests)."""

    FIELDS = ["name", "list_price", "standard_price", "barcode", "description_sale", "is_published",
              "sr_manual_threshold", "alya_routine_step", "alya_use_morning", "alya_use_evening",
              "alya_inci_actives", "alya_sensitive_avoid", "alya_metadata_demo_only"]

    def __init__(self, env):
        self.env = env
        self.Product = env["product.template"].sudo().with_context(active_test=False)

    def _search(self, ref):
        return self.Product.search([("default_code", "=", ref)], limit=1)

    def read(self, ref, include_archived=False):
        product = self._search(ref)
        if not product or (not product.active and not include_archived):
            return None
        snap = {f: product[f] for f in self.FIELDS}
        snap["categ_name"] = product.categ_id.name
        snap["alya_skin_types"] = sorted(product.alya_skin_type_ids.mapped("key"))
        snap["alya_concerns"] = sorted(product.alya_concern_ids.mapped("key"))
        snap["alya_actives"] = sorted(product.alya_active_ids.mapped("key"))
        snap["active"] = product.active
        snap["origin_tag"] = next(iter(product.product_tag_ids.mapped("name") or [""]), "")
        for key in ("description_sale", "barcode", "alya_inci_actives", "alya_routine_step"):
            snap[key] = snap[key] or ""
        return snap

    def barcode_owner(self, barcode):
        other = self.Product.search([("barcode", "=", barcode)], limit=1)
        return other.default_code if other else None

    def _to_odoo(self, values):
        env, out = self.env, {}
        for key, value in values.items():
            if key == "categ_name":
                category = env["product.category"].search([("name", "=", value)], limit=1) \
                    or env["product.category"].create({"name": value})
                out["categ_id"] = category.id
            elif key == "origin_tag":
                tag = env["product.tag"].search([("name", "=", value)], limit=1) \
                    or env["product.tag"].create({"name": value})
                out["product_tag_ids"] = [(6, 0, [tag.id])]
            elif key in ("alya_skin_types", "alya_concerns", "alya_actives"):
                model, field = {
                    "alya_skin_types": ("alyaskin.skin.profile", "alya_skin_type_ids"),
                    "alya_concerns": ("alyaskin.skin.concern", "alya_concern_ids"),
                    "alya_actives": ("alyaskin.skin.active", "alya_active_ids"),
                }[key]
                out[field] = [(6, 0, env[model].sudo().search([("key", "in", value)]).ids)]
            else:
                out[key] = value
        return out

    def create(self, ref, values):
        vals = self._to_odoo(values)
        vals.update({"default_code": ref, "type": "consu", "is_storable": True, "sale_ok": True,
                     "purchase_ok": True})
        vals.setdefault("is_published", False)
        self.Product.create(vals)

    def write(self, ref, values):
        self._search(ref).write(self._to_odoo(values))

    def set_initial_stock(self, ref, quantity):
        """Inventaire initial : seulement si aucune ligne de stock n'existe (pas d'écrasement)."""
        env = self.env
        variant = self._search(ref).product_variant_id
        warehouse = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
        Quant = env["stock.quant"].with_context(inventory_mode=True)
        if Quant.search([("product_id", "=", variant.id), ("location_id", "=", warehouse.lot_stock_id.id)], limit=1):
            return
        Quant.create({"product_id": variant.id, "location_id": warehouse.lot_stock_id.id,
                      "inventory_quantity": float(quantity)}).action_apply_inventory()

    def get_image(self, ref):
        import base64
        product = self._search(ref)
        return base64.b64decode(product.image_1920) if product.image_1920 else b""

    def set_image(self, ref, data):
        import base64
        self._search(ref).write({"image_1920": base64.b64encode(data)})

    def archive(self, ref):
        self._search(ref).write({"is_published": False, "active": False})

    def unarchive(self, ref):
        self._search(ref).write({"is_published": True, "active": True})

    def commit(self):
        self.env.cr.commit()


# -------------------------------------------------------------------------- main


def default_csv():
    real = ROOT / "data" / "catalogue_reel.csv"
    return real if real.exists() else TEMPLATES / "catalogue_reel.csv"


def options():
    """Options : variables d'environnement (Odoo shell) ou arguments (hors Odoo)."""
    def env_flag(name):
        return os.environ.get(name) == "1"
    opts = {"apply": env_flag("ALYA_APPLY"), "ignore_errors": env_flag("ALYA_IGNORE_ERRORS"),
            "archive_demo": env_flag("ALYA_ARCHIVE_DEMO"), "unarchive_demo": env_flag("ALYA_UNARCHIVE_DEMO"),
            "csv": os.environ.get("ALYA_CATALOGUE_CSV")}
    if "env" not in globals() and "__file__" in globals():
        import argparse
        parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
        parser.add_argument("--csv")
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--ignore-errors", action="store_true")
        parser.add_argument("--archive-demo", action="store_true")
        parser.add_argument("--unarchive-demo", action="store_true")
        args = parser.parse_args()
        opts.update(apply=opts["apply"] or args.apply, ignore_errors=opts["ignore_errors"] or args.ignore_errors,
                    archive_demo=opts["archive_demo"] or args.archive_demo,
                    unarchive_demo=opts["unarchive_demo"] or args.unarchive_demo, csv=args.csv or opts["csv"])
    return opts


def main():
    opts = options()
    path = Path(opts["csv"]) if opts["csv"] else default_csv()
    in_odoo = "env" in globals()
    apply = opts["apply"] and in_odoo
    print(f"{'APPLY' if apply else 'DRY-RUN'} : {path}")
    if opts["apply"] and not in_odoo:
        print("ALYA_APPLY ignoré hors Odoo shell : validation seule.")
    rows, unknown, missing = read_catalogue(path)
    if unknown:
        print("  AVERTISSEMENT colonnes inconnues ignorées : " + ", ".join(unknown))
    if missing:
        print("  ERREUR colonnes obligatoires absentes : " + ", ".join(missing))
        return 1
    store = OdooStore(globals()["env"]) if in_odoo else None
    result = run_import(rows, load_allowed(), store, apply=apply, ignore_errors=opts["ignore_errors"])
    status = 1 if result["errors"] else 0
    if store and opts["archive_demo"]:
        archive_demo(store, apply=apply and opts["archive_demo"], protected={r["reference"].upper() for r in rows})
    if store and opts["unarchive_demo"]:
        unarchive_demo(store, apply=apply)
    return status


if "env" in globals() or __name__ == "__main__":
    code = main()
    if "env" not in globals() and code:
        sys.exit(code)
