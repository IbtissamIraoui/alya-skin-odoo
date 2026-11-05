import logging
import re
import threading
import time
from io import BytesIO
from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

from odoo import api, models, _
from odoo.exceptions import UserError

from .ai_providers import PROVIDERS, ProviderError, read_key

_logger = logging.getLogger(__name__)


PROFILE_KEYS = {"dry", "oily", "combination", "normal", "sensitive", "unsure"}
CONCERN_KEYS = {
    "blackheads", "pores", "texture", "pigmentation_marks", "blemishes",
    "dehydration", "redness", "dullness", "shine",
}
ZONE_KEYS = {"front", "joues", "nez", "menton", "contour_yeux"}
ZONE_LABELS = {
    "front": "Front", "joues": "Joues", "nez": "Nez", "menton": "Menton",
    "contour_yeux": "Contour des yeux",
}
AGE_RANGES = {
    "under18": "Moins de 18 ans", "18_25": "18–25 ans", "26_35": "26–35 ans",
    "36_50": "36–50 ans", "over50": "Plus de 50 ans",
}
CURRENT_ROUTINES = {
    "none": "Aucune routine", "basic": "Nettoyant et crème", "complete": "Routine complète",
}
QUALITY_ISSUES = {"too_dark", "blurry", "no_face", "too_small", "overexposed"}
RED_FLAG_KEYS = {
    "changing_mole", "bleeding_lesion", "painful_lesion",
    "widespread_rash", "significant_hair_loss",
}
SAFE_RED_FLAGS = {
    "changing_mole": "Un grain de beauté qui change mérite un avis dermatologique.",
    "bleeding_lesion": "Une lésion qui saigne mérite un avis dermatologique.",
    "painful_lesion": "Une zone douloureuse mérite un avis dermatologique.",
    "widespread_rash": "Une éruption étendue mérite un avis dermatologique.",
    "significant_hair_loss": "Une perte de cheveux importante mérite un avis dermatologique.",
}
REFINE_QUESTIONS = [
    {"key": "skin_type", "label": "Comment décririez-vous votre type de peau ?", "choices": PROFILE_KEYS},
    {"key": "after_wash", "label": "Après le lavage, votre peau est-elle tendue, confortable ou brillante ?", "choices": {"tight", "comfortable", "shiny"}},
    {"key": "main_concern", "label": "Quelle préoccupation souhaitez-vous traiter en premier ?", "choices": CONCERN_KEYS},
    {"key": "reactivity", "label": "Votre peau réagit-elle facilement aux nouveaux soins ?", "choices": {"yes", "sometimes", "no"}},
    {"key": "budget", "label": "Quel budget souhaitez-vous consacrer à la routine (DH) ?", "choices": {"150", "250", "400", "800"}},
]

ANALYSIS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "photo_quality", "skin_type_estimate", "confidence", "observations",
        "concerns", "red_flags", "refine_questions",
    ],
    "properties": {
        "photo_quality": {
            "type": "object",
            "additionalProperties": False,
            "required": ["ok", "issues"],
            "properties": {
                "ok": {"type": "boolean"},
                "issues": {"type": "array", "items": {"type": "string", "enum": sorted(QUALITY_ISSUES)}},
            },
        },
        "skin_type_estimate": {"type": "string", "enum": sorted(PROFILE_KEYS)},
        "confidence": {"type": "number"},
        "observations": {"type": "array", "items": {
            "type": "object",
            "additionalProperties": False,
            "required": ["zone", "description"],
            "properties": {
                "zone": {"type": "string", "enum": sorted(ZONE_KEYS)},
                "description": {"type": "string"},
            },
        }},
        "concerns": {"type": "array", "items": {"type": "string", "enum": sorted(CONCERN_KEYS)}},
        "red_flags": {"type": "array", "items": {"type": "string", "enum": sorted(RED_FLAG_KEYS)}},
        "refine_questions": {"type": "array", "items": {"type": "string", "enum": [q["key"] for q in REFINE_QUESTIONS]}},
    },
}

_FORBIDDEN_DIAGNOSES = re.compile(
    r"\b(cancer|mélanome|melanoma|eczéma|eczema|psoriasis|rosacée|rosacea|dermatite|"
    r"infection|tumeur|tumor|carcinome|diagnostic|diagnose|disease|maladie|ethnie|ethnique)\b"
    # Le bilan ne devine jamais l'âge.
    r"|\b\d{1,3}\s*ans\b", re.I
)

# Messages polis affichés au client ; la page ajoute que l'analyse payée reste valable.
_PROVIDER_MESSAGES = {
    "config": "L’analyse photo est momentanément indisponible. Réessayez un peu plus tard.",
    "timeout": "Le service d’analyse a mis trop de temps à répondre. Réessayez dans quelques minutes.",
    "quota": "Le service d’analyse est très sollicité en ce moment. Réessayez dans quelques minutes.",
    "unavailable": "Le service d’analyse est momentanément indisponible. Réessayez plus tard.",
    "invalid": "L’analyse n’a pas pu aboutir avec cette photo. Réessayez avec une autre photo.",
}
_HOURLY_CALLS = {}
_HOURLY_LOCK = threading.Lock()

class AlyaAIService(models.AbstractModel):
    _name = "alyaskin.ai.service"
    _description = "Analyse photographique cosmétique Alya"

    @api.model
    def prepare_photo(self, raw_bytes):
        """Verify image signature, perform local quality checks, and resize in memory."""
        if not raw_bytes or len(raw_bytes) > 4 * 1024 * 1024:
            raise UserError(_("La photo doit faire au maximum 4 Mo."))
        try:
            image = Image.open(BytesIO(raw_bytes))
            image_format = image.format
            signatures = {
                "JPEG": raw_bytes.startswith(b"\xff\xd8\xff"),
                "PNG": raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"),
                "WEBP": raw_bytes.startswith(b"RIFF") and raw_bytes[8:12] == b"WEBP",
            }
            if image_format not in signatures or not signatures[image_format]:
                raise UserError(_("Le contenu ne correspond pas à une image JPEG, PNG ou WebP valide."))
            if image.width * image.height > 25_000_000 or min(image.size) < 240:
                raise UserError(_("Choisissez une photo nette d’au moins 240 × 240 pixels."))
            image.verify()
            image = Image.open(BytesIO(raw_bytes))
            image = ImageOps.exif_transpose(image).convert("RGB")
            gray = image.convert("L")
            brightness = ImageStat.Stat(gray).mean[0]
            edge_variance = ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).var[0]
            if brightness < 28:
                raise UserError(_("La photo est trop sombre. Reprenez-la dans un éclairage doux."))
            if brightness > 248:
                raise UserError(_("La photo est surexposée. Réduisez la lumière directe et reprenez-la."))
            if edge_variance < 2:
                raise UserError(_("La photo semble floue. Stabilisez l’appareil et reprenez-la."))
            image.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            output = BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
            return output.getvalue(), "image/jpeg"
        except UnidentifiedImageError:
            raise UserError(_("Le fichier n’est pas une image lisible.")) from None

    # ---- Fournisseur actif et garde-fous de vente ----

    @api.model
    def _provider(self):
        params = self.env["ir.config_parameter"].sudo()
        cls = PROVIDERS.get(params.get_param("alyaskin_ai.provider", "mock"))
        if not cls:
            return None
        return cls(
            key=read_key(cls, params.get_param("alyaskin_ai.api_key", "")) if cls.needs_key else "",
            model=(params.get_param("alyaskin_ai.model") or "").strip(),
            base_url=(params.get_param("alyaskin_ai.base_url") or "").strip(),
            timeout=self._int_param("alyaskin_ai.timeout", 60, 5, 300),
        )

    @api.model
    def _int_param(self, name, default, low, high):
        try:
            value = int(self.env["ir.config_parameter"].sudo().get_param(name, default))
        except (TypeError, ValueError):
            value = default
        return max(low, min(high, value))

    @api.model
    def is_demo_database(self):
        """Base de démo : aucun paiement en ligne réel n'est activé.

        Le paiement à la livraison et le virement (code « custom ») n'encaissent rien en ligne : ils
        existent aussi sur la base de démo. alyaskin_ai.production=1 force le mode production.
        """
        if self.env["ir.config_parameter"].sudo().get_param("alyaskin_ai.production") == "1":
            return False
        return not self.env["payment.provider"].sudo().search_count([
            ("state", "=", "enabled"), ("code", "not in", ("demo", "custom")),
        ])

    @api.model
    def ai_status(self):
        """État affiché au client (bandeaux, consentement) et à l'administrateur (avertissements)."""
        params = self.env["ir.config_parameter"].sudo()
        code = params.get_param("alyaskin_ai.provider", "mock")
        tier = "paid" if params.get_param("alyaskin_ai.tier", "free") == "paid" else "free"
        provider = self._provider()
        demo_db = self.is_demo_database()
        status = {
            "code": code, "tier": tier, "demo_db": demo_db, "sellable": True, "warnings": [],
            "mode": "mock" if code == "mock" else tier,
            "label": provider.label if provider else code,
            "third_party": provider.third_party() if provider else "",
            "model": provider.model if provider else "",
        }
        unavailable = "L’analyse premium est momentanément indisponible à l’achat. Revenez bientôt ou écrivez à alyaskin@gmail.com."
        if not provider:
            status["warnings"].append("Fournisseur d’analyse « %s » inconnu : choisissez mock, gemini, anthropic ou openai_compatible." % code)
        elif provider.needs_key and not provider.key:
            status["warnings"].append("Clé absente : définissez la variable d’environnement %s sur le serveur Odoo." % provider.env_var)
        elif provider.vision_issue():
            status["warnings"].append(provider.vision_issue())
        if not demo_db and status["mode"] in ("mock", "free"):
            status["warnings"].append(
                "Base de production (paiement réel actif) avec un fournisseur %s : l’analyse est retirée de la vente. "
                "Passez à un fournisseur réel au palier payant." % ("de démonstration" if code == "mock" else "au palier gratuit")
            )
        if status["warnings"]:
            status.update(sellable=False, reason=unavailable)
        return status

    # ---- Analyse ----

    @api.model
    def check_hourly_cap(self, keys):
        """Plafond d'appels par heure et par IP ou utilisateur (mémoire du processus Odoo)."""
        cap = self._int_param("alyaskin_ai.hourly_cap", 10, 1, 1000)
        now = time.time()
        with _HOURLY_LOCK:
            for key in keys:
                _HOURLY_CALLS[key] = [stamp for stamp in _HOURLY_CALLS.get(key, []) if now - stamp < 3600]
            if any(len(_HOURLY_CALLS[key]) >= cap for key in keys):
                return False
            for key in keys:
                _HOURLY_CALLS[key].append(now)
        return True

    @api.model
    def ensure_provider_ready(self, reference=""):
        """Refuse avant tout appel (et sans décompter d'essai) si le fournisseur ne peut pas répondre."""
        provider = self._provider()
        if not provider:
            _logger.warning("Analyse Alya %s : fournisseur inconnu", reference)
            raise UserError(_PROVIDER_MESSAGES["config"])
        if provider.needs_key and not provider.key:
            _logger.warning("Analyse Alya %s : clé %s absente", reference, provider.env_var)
            raise UserError(_PROVIDER_MESSAGES["config"])
        return provider

    @api.model
    def analyze_photo(self, image_bytes, mimetype, reference=""):
        """Appelle le fournisseur actif et renvoie un bilan validé, avec ses métadonnées dans « _meta »."""
        provider = self.ensure_provider_ready(reference)
        contexte = {"mimetype": mimetype, "schema": ANALYSIS_SCHEMA, "mock_payload": self._mock_payload()}
        transient_left = self._int_param("alyaskin_ai.max_retries", 1, 0, 3)
        invalid_left = 1
        while True:
            started = time.monotonic()
            try:
                payload = self.validate_payload(provider.analyser(image_bytes, contexte))
            except (ProviderError, UserError) as exc:
                kind = exc.kind if isinstance(exc, ProviderError) else "invalid"
                self._log_call(reference, provider, started, kind, getattr(exc, "detail", "schema"))
                if kind == "invalid" and invalid_left:
                    invalid_left -= 1
                    continue
                if kind in ("timeout", "unavailable") and transient_left:
                    transient_left -= 1
                    continue
                raise UserError(_PROVIDER_MESSAGES[kind]) from None
            self._log_call(reference, provider, started, "ok")
            status = self.ai_status()
            payload["_meta"] = {
                "provider": provider.code, "label": provider.label, "model": provider.model,
                "mode": status["mode"], "date": time.strftime("%Y-%m-%d"),
                "tokens": {key: value for key, value in (provider.usage or {}).items() if value is not None},
            }
            return payload

    @api.model
    def _log_call(self, reference, provider, started, status, detail=""):
        # Jamais l'image, la clé ni le contenu de la réponse : seulement de quoi suivre coûts et pannes.
        usage = provider.usage or {}
        _logger.info(
            "Analyse Alya %s : fournisseur=%s modèle=%s durée=%.1fs tokens_entrée=%s tokens_sortie=%s tokens_réflexion=%s statut=%s%s",
            reference or "-", provider.code, provider.model or "-", time.monotonic() - started,
            usage.get("input", "-"), usage.get("output", "-"), usage.get("thinking", "-"),
            status, " (%s)" % detail if detail else "",
        )

    @api.model
    def _mock_payload(self):
        """Deterministic fixture. It is labelled as demo data in the result view."""
        return {
            "photo_quality": {"ok": True, "issues": []},
            "skin_type_estimate": "unsure",
            "confidence": 0.35,
            "observations": [
                {"zone": "front", "description": "Observation cosmétique de démonstration à confirmer."},
                {"zone": "joues", "description": "Aspect visuel simulé, sans interprétation médicale."},
            ],
            "concerns": ["texture", "dehydration"],
            "red_flags": [],
            "refine_questions": [question["key"] for question in REFINE_QUESTIONS],
        }

    @api.model
    def validate_payload(self, payload):
        if not isinstance(payload, dict) or set(payload) != {
            "photo_quality", "skin_type_estimate", "confidence", "observations",
            "concerns", "red_flags", "refine_questions",
        }:
            raise UserError(_("La réponse du modèle Alya ne respecte pas le format attendu."))
        quality = payload["photo_quality"]
        if (not isinstance(quality, dict) or set(quality) != {"ok", "issues"}
                or not isinstance(quality["ok"], bool)
                or not isinstance(quality["issues"], list)
                or any(issue not in QUALITY_ISSUES for issue in quality["issues"])):
            raise UserError(_("Le résultat de qualité photo est invalide."))
        if payload["skin_type_estimate"] not in PROFILE_KEYS:
            raise UserError(_("Le type de peau retourné par Alya est invalide."))
        confidence = payload["confidence"]
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise UserError(_("Le niveau de confiance retourné par Alya est invalide."))
        observations = payload["observations"]
        if not isinstance(observations, list) or len(observations) > 8:
            raise UserError(_("Les observations retournées par Alya sont invalides."))
        for observation in observations:
            if (not isinstance(observation, dict) or set(observation) != {"zone", "description"}
                    or observation["zone"] not in ZONE_KEYS
                    or not isinstance(observation["description"], str)
                    or not observation["description"].strip()
                    or len(observation["description"]) > 180
                    or _FORBIDDEN_DIAGNOSES.search(observation["description"])):
                raise UserError(_("Une observation ne respecte pas les règles cosmétiques d’Alya."))
        for key, allowed in (("concerns", CONCERN_KEYS), ("red_flags", RED_FLAG_KEYS)):
            values = payload[key]
            if (not isinstance(values, list) or len(values) > 8
                    or any(not isinstance(value, str) for value in values)
                    or len(values) != len(set(values))):
                raise UserError(_("La liste retournée par Alya est invalide."))
            if any(value not in allowed for value in values):
                raise UserError(_("Le résultat d’Alya contient une valeur non autorisée."))
        questions = payload["refine_questions"]
        if (not isinstance(questions, list) or len(questions) > 5
                or any(question not in {item["key"] for item in REFINE_QUESTIONS} for question in questions)):
            raise UserError(_("Les questions d’affinage retournées par Alya sont invalides."))
        return payload
