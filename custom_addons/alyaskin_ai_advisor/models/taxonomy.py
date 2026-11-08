from odoo import fields, models


class AlyaSkinProfile(models.Model):
    _name = "alyaskin.skin.profile"
    _description = "Profil cosmétique Alya"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    key = fields.Char(required=True, index=True)
    sequence = fields.Integer(default=10)

    _key_unique = models.Constraint("unique(key)", "Cette clé de profil existe déjà.")


class AlyaSkinConcern(models.Model):
    _name = "alyaskin.skin.concern"
    _description = "Préoccupation cosmétique Alya"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    key = fields.Char(required=True, index=True)
    sequence = fields.Integer(default=10)

    _key_unique = models.Constraint("unique(key)", "Cette clé de préoccupation existe déjà.")


class AlyaSkinActive(models.Model):
    _name = "alyaskin.skin.active"
    _description = "Actif INCI documenté"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    key = fields.Char(required=True, index=True)
    is_strong = fields.Boolean(default=False)

    _key_unique = models.Constraint("unique(key)", "Cette clé d’actif existe déjà.")


class AlyaSkinMetadataLoader(models.AbstractModel):
    _name = "alyaskin.ai.settings"
    _description = "Chargement des métadonnées pédagogiques du catalogue"

    def apply_product_metadata(self):
        """Load the checked-in CSV onto the project products by SKU."""
        import csv

        from odoo.tools import file_path

        path = file_path("alyaskin_ai_advisor/data/product_metadata.csv")
        with open(path, encoding="utf-8", newline="") as stream:
            rows = csv.DictReader(stream)
            for row in rows:
                product = self.env["product.template"].sudo().search(
                    [("default_code", "=", row["default_code"])], limit=1
                )
                if not product:
                    continue
                values = {
                    "alya_routine_step": row["routine_step"],
                    "alya_use_morning": row["morning"] == "1",
                    "alya_use_evening": row["evening"] == "1",
                    "alya_inci_actives": row["inci_actives"] or "À confirmer sur l’emballage; INCI détaillé non fourni.",
                    "alya_sensitive_avoid": row["sensitive_avoid"] == "1",
                    "alya_metadata_demo_only": True,
                    "alya_catalog_placeholder": row.get("placeholder") == "1",
                }
                values["alya_skin_type_ids"] = [fields.Command.set(
                    self.env["alyaskin.skin.profile"].sudo().search(
                        [("key", "in", row["skin_types"].split("|"))]
                    ).ids
                )]
                values["alya_concern_ids"] = [fields.Command.set(
                    self.env["alyaskin.skin.concern"].sudo().search(
                        [("key", "in", row["concerns"].split("|"))]
                    ).ids
                )]
                values["alya_active_ids"] = [fields.Command.set(
                    self.env["alyaskin.skin.active"].sudo().search(
                        [("key", "in", [k for k in row["active_keys"].split("|") if k])]
                    ).ids
                )]
                product.write(values)
