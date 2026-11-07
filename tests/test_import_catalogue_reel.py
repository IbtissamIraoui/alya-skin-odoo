"""Tests de scripts/import_catalogue_reel.py (sans Odoo : magasin en mémoire).

Lancer depuis la racine du dépôt : python -m unittest discover -s tests -v
"""

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("import_catalogue_reel", ROOT / "scripts" / "import_catalogue_reel.py")
icr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(icr)

HEADER = ["reference", "marque", "nom", "categorie", "prix_vente", "pays", "stock_initial", "prix_achat",
          "code_barres", "format", "description", "seuil_reappro", "etape_routine", "utilisable_matin",
          "utilisable_soir", "types_peau", "preoccupations", "actifs", "inci", "eviter_peau_sensible", "publie"]


def make_row(line=2, **overrides):
    base = dict.fromkeys(HEADER, "")
    base.update(reference="REAL-001", marque="Marque", nom="Crème", categorie="Hydratants et crèmes",
                prix_vente="149,50", pays="France", stock_initial="10")
    base.update(overrides)
    base["_line"] = line
    return base


class FakeStore:
    """Imite OdooStore avec des dictionnaires : mêmes méthodes, aucun Odoo."""

    def __init__(self):
        self.products, self.stock, self.images, self.commits = {}, {}, {}, 0

    def read(self, ref, include_archived=False):
        snap = self.products.get(ref)
        if snap is None or (not snap.get("active", True) and not include_archived):
            return None
        return dict(snap)

    def barcode_owner(self, barcode):
        return next((r for r, s in self.products.items() if s.get("barcode") == barcode), None)

    def create(self, ref, values):
        assert ref not in self.products, "doublon créé"
        self.products[ref] = {"active": True, "is_published": False, **values}

    def write(self, ref, values):
        self.products[ref].update(values)

    def set_initial_stock(self, ref, quantity):
        self.stock.setdefault(ref, quantity)

    def get_image(self, ref):
        return self.images.get(ref, b"")

    def set_image(self, ref, data):
        self.images[ref] = data

    def archive(self, ref):
        self.products[ref].update(active=False, is_published=False)

    def unarchive(self, ref):
        self.products[ref].update(active=True, is_published=True)

    def commit(self):
        self.commits += 1


ALLOWED = icr.load_allowed()


class ValidationTests(unittest.TestCase):
    def validate(self, *rows):
        return icr.validate(list(rows), ALLOWED)

    def test_ligne_valide(self):
        errors, _warnings, values = self.validate(make_row())
        self.assertEqual(errors, [])
        self.assertEqual(values["REAL-001"]["name"], "Marque Crème")
        self.assertEqual(values["REAL-001"]["list_price"], 149.5)
        self.assertFalse(values["REAL-001"]["alya_metadata_demo_only"])

    def test_reference_en_double(self):
        errors, _w, values = self.validate(make_row(2), make_row(3, nom="Autre"))
        self.assertEqual([(e[0], e[2]) for e in errors], [(3, "reference")])
        self.assertIn("ligne 2", errors[0][3])
        self.assertEqual(list(values), ["REAL-001"])

    def test_prix_invalides(self):
        for bad in ("0", "-5", "abc", ""):
            errors, _w, _v = self.validate(make_row(prix_vente=bad))
            self.assertTrue(any(e[2] == "prix_vente" for e in errors), bad)

    def test_valeurs_hors_liste(self):
        errors, _w, _v = self.validate(make_row(categorie="Inconnue", pays="Mars", etape_routine="x",
                                                types_peau="dry|alien", preoccupations="zzz", actifs="qqq"))
        self.assertEqual({e[2] for e in errors}, {"categorie", "pays", "etape_routine", "types_peau",
                                                  "preoccupations", "actifs"})

    def test_stock_entier_positif(self):
        for bad in ("-1", "1.5", "x"):
            errors, _w, _v = self.validate(make_row(stock_initial=bad))
            self.assertTrue(any(e[2] == "stock_initial" for e in errors), bad)
        self.assertEqual(self.validate(make_row(stock_initial="0"))[0], [])

    def test_obligatoires_manquants(self):
        errors, _w, _v = self.validate(make_row(marque="", nom=""))
        self.assertEqual({e[2] for e in errors}, {"marque", "nom"})

    def test_code_barres(self):
        self.assertTrue(self.validate(make_row(code_barres="12"))[0])
        self.assertEqual(self.validate(make_row(code_barres="3400000000000"))[0], [])

    def test_avertissement_publie_sans_routine(self):
        warnings = icr.publication_warnings("REAL-001", {"is_published": True})
        self.assertEqual(len(warnings), 1)
        for missing in ("étape de routine", "types de peau", "INCI"):
            self.assertIn(missing, warnings[0][3])
        complete = {"is_published": True, "alya_routine_step": "hydrate", "alya_skin_types": ["dry"],
                    "alya_inci_actives": "Aqua"}
        self.assertEqual(icr.publication_warnings("REAL-001", complete), [])
        self.assertEqual(icr.publication_warnings("REAL-001", {"is_published": False}), [])


class ReadTests(unittest.TestCase):
    def write(self, text, encoding="utf-8"):
        tmp = tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False)
        tmp.write(text.encode(encoding))
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        return tmp.name

    def test_separateurs_et_bom(self):
        head = ",".join(icr.REQUIRED)
        body = "A-1,M,N,Solaire,10,Maroc,1"
        for sep in (",", ";"):
            for enc in ("utf-8", "utf-8-sig"):
                text = (head + "\n" + body + "\n").replace(",", sep)
                rows, unknown, missing = icr.read_catalogue(self.write(text, enc))
                self.assertEqual((len(rows), unknown, missing), (1, [], []), (sep, enc))
                self.assertEqual(rows[0]["categorie"], "Solaire")

    def test_modele_excel_et_modele_standard_equivalents(self):
        a = icr.read_catalogue(ROOT / "data" / "templates" / "catalogue_reel.csv")[0]
        b = icr.read_catalogue(ROOT / "data" / "templates" / "catalogue_reel_excel.csv")[0]
        self.assertEqual(a, b)
        self.assertEqual(icr.validate(a, ALLOWED)[0], [])

    def test_colonne_manquante(self):
        _rows, _u, missing = icr.read_catalogue(self.write("reference,nom\nA,B\n"))
        self.assertIn("prix_vente", missing)


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.tmp, ignore_errors=True))
        self.store = FakeStore()
        self.log = []

    def run_import(self, rows, **kw):
        return icr.run_import(rows, ALLOWED, self.store, backup_dir=self.tmp / "bc",
                              images_backup_dir=self.tmp / "bi", photos_dir=self.tmp / "photos",
                              out=self.log.append, **kw)

    def test_dry_run_n_ecrit_rien(self):
        res = self.run_import([make_row()])
        self.assertEqual(self.store.products, {})
        self.assertFalse(res["written"])
        self.assertFalse((self.tmp / "bc").exists())

    def test_relance_sans_doublon(self):
        rows = [make_row()]
        self.run_import(rows, apply=True)
        snapshot = json.dumps(self.store.products, sort_keys=True, default=str)
        res = self.run_import(rows, apply=True)
        self.assertEqual(len(self.store.products), 1)
        self.assertEqual([p["action"] for p in res["plan"]], ["unchanged"])
        self.assertEqual(json.dumps(self.store.products, sort_keys=True, default=str), snapshot)
        self.assertEqual(len(list((self.tmp / "bc").glob("*.json"))), 1)  # pas de 2e sauvegarde

    def test_mise_a_jour_sauvegarde_et_cellule_vide(self):
        self.run_import([make_row(description="Ancienne")], apply=True)
        self.run_import([make_row(prix_vente="199", description="")], apply=True)
        product = self.store.products["REAL-001"]
        self.assertEqual(product["list_price"], 199.0)
        self.assertEqual(product["description_sale"], "Ancienne")  # cellule vide = inchangé
        backups = sorted((self.tmp / "bc").glob("*.json"))
        self.assertEqual(json.loads(backups[-1].read_text("utf-8"))["updated"]["REAL-001"], {"list_price": 149.5})
        self.assertEqual(self.store.stock["REAL-001"], 10)

    def test_aucune_ecriture_si_une_ligne_invalide(self):
        res = self.run_import([make_row(2), make_row(3, reference="REAL-002", prix_vente="0")], apply=True)
        self.assertEqual(self.store.products, {})
        self.assertFalse(res["written"])
        self.assertTrue(any("ligne 3" in line and "prix_vente" in line for line in self.log))

    def test_ignore_errors_ecrit_les_lignes_valides(self):
        self.run_import([make_row(2), make_row(3, reference="REAL-002", prix_vente="0")], apply=True,
                        ignore_errors=True)
        self.assertEqual(list(self.store.products), ["REAL-001"])

    def test_ligne_exemple_non_ecrite(self):
        res = self.run_import([make_row(reference="ALY-EXEMPLE")], apply=True)
        self.assertEqual(self.store.products, {})
        self.assertTrue(res["written"])

    def test_produit_sans_routine_cree_avec_avertissement(self):
        res = self.run_import([make_row(publie="1")], apply=True)
        self.assertIn("REAL-001", self.store.products)
        self.assertEqual(len(res["warnings"]), 1)
        self.assertIn("étape de routine, types de peau, INCI", res["warnings"][0][3])
        self.assertTrue(self.store.products["REAL-001"]["is_published"])

    def test_code_barres_deja_pris(self):
        self.store.products["OTHER"] = {"barcode": "3400000000000", "name": "x"}
        self.run_import([make_row(code_barres="3400000000000")], apply=True)
        self.assertNotIn("REAL-001", self.store.products)
        self.assertTrue(any("déjà utilisé par OTHER" in line for line in self.log))

    def test_photo_importee_une_fois_avec_sauvegarde(self):
        from PIL import Image
        photos = self.tmp / "photos"
        photos.mkdir()
        Image.new("RGB", (300, 200), "red").save(photos / "REAL-001.png")
        self.store.products["REAL-001"] = {"name": "Marque Crème", "active": True}
        self.store.images["REAL-001"] = b"ancienne-illustration"
        self.run_import([make_row()], apply=True)
        new_image = self.store.images["REAL-001"]
        self.assertTrue(new_image.startswith(b"\xff\xd8"))
        self.assertEqual(len(list((self.tmp / "bi").glob("REAL-001.*"))), 1)
        self.run_import([make_row()], apply=True)
        self.assertEqual(self.store.images["REAL-001"], new_image)
        saved = next((self.tmp / "bi").glob("REAL-001.*"))
        self.assertEqual(saved.read_bytes(), b"ancienne-illustration")


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.store, self.log = FakeStore(), []
        self.store.products.update({
            "ALY-023": {"name": "Atlas Naturel Huile d'Argan", "is_published": True, "active": True},
            "ALY-038": {"name": "Alya Skin Gel nettoyant doux de démonstration", "is_published": True,
                        "active": True},
            "ALY-030": {"name": "Hada Labo Gokujyun", "is_published": True, "active": True},  # hors liste
            "ALY-024": {"name": "Vrai produit réel", "is_published": True, "active": True},  # ref reprise
        })

    def test_dry_run_liste_sans_archiver(self):
        found = icr.archive_demo(self.store, apply=False, out=self.log.append)
        self.assertEqual([r for r, _ in found], ["ALY-023", "ALY-038"])
        self.assertTrue(all(p["active"] for p in self.store.products.values()))
        self.assertTrue(any("DRY-RUN" in line for line in self.log))

    def test_archivage_ne_touche_que_la_demo(self):
        icr.archive_demo(self.store, apply=True, out=self.log.append)
        self.assertFalse(self.store.products["ALY-023"]["active"])
        self.assertFalse(self.store.products["ALY-023"]["is_published"])
        self.assertTrue(self.store.products["ALY-030"]["active"])
        self.assertTrue(self.store.products["ALY-024"]["active"])  # nom réel : protégé
        self.assertEqual(self.store.commits, 1)

    def test_produit_repris_par_le_catalogue_reel_protege(self):
        found = icr.archive_demo(self.store, apply=True, protected={"ALY-023"}, out=self.log.append)
        self.assertEqual([r for r, _ in found], ["ALY-038"])
        self.assertTrue(self.store.products["ALY-023"]["active"])

    def test_relance_et_desarchivage(self):
        icr.archive_demo(self.store, apply=True, out=self.log.append)
        icr.archive_demo(self.store, apply=True, out=self.log.append)  # sans effet ni erreur
        icr.unarchive_demo(self.store, apply=True, out=self.log.append)
        self.assertTrue(self.store.products["ALY-023"]["active"])
        self.assertTrue(self.store.products["ALY-023"]["is_published"])


if __name__ == "__main__":
    unittest.main()
