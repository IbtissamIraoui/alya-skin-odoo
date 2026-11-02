import math
from urllib.parse import urlencode

import requests

from odoo import api, models
from odoo.exceptions import UserError


MOROCCO_REGIONS = {
    "Tanger-Tétouan-Al Hoceïma": ["Tanger", "Tétouan", "Al Hoceïma", "Larache"],
    "Oriental": ["Oujda", "Nador", "Berkane"],
    "Fès-Meknès": ["Fès", "Meknès", "Ifrane", "Taza"],
    "Rabat-Salé-Kénitra": ["Rabat", "Salé", "Kénitra", "Témara"],
    "Béni Mellal-Khénifra": ["Béni Mellal", "Khouribga", "Khénifra"],
    "Casablanca-Settat": ["Casablanca", "El Jadida", "Mohammedia", "Settat", "Berrechid"],
    "Marrakech-Safi": ["Marrakech", "Safi", "Essaouira"],
    "Drâa-Tafilalet": ["Errachidia", "Ouarzazate"],
    "Souss-Massa": ["Agadir", "Inezgane", "Taroudant"],
    "Guelmim-Oued Noun": ["Guelmim"],
    "Laâyoune-Sakia El Hamra": ["Laâyoune"],
    "Dakhla-Oued Ed-Dahab": ["Dakhla"],
}
SOURCE_LABEL = "Google Places"


def _distance_km(origin, location):
    lat1, lon1 = map(math.radians, origin)
    lat2, lon2 = math.radians(location["latitude"]), math.radians(location["longitude"])
    arc = (math.sin((lat2 - lat1) / 2) ** 2
           + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(arc))


class AlyaDermatologistService(models.AbstractModel):
    _name = "alyaskin.dermatologist.service"
    _description = "Recherche et tri de dermatologues à proximité"

    @api.model
    def maps_fallback_url(self, area):
        return "https://www.google.com/maps/search/?" + urlencode({
            "api": "1", "query": "dermatologue %s" % area,
        })

    @api.model
    def rank_places(self, places, origin=None, city=""):
        """Rank by rating weighted by review volume, then discounted by distance."""
        ranked = []
        for place in places:
            count = place.get("userRatingCount") or 0
            rating = place.get("rating") or 0
            location = place.get("location")
            distance = _distance_km(origin, location) if origin and location else None
            score = float(rating) * math.log1p(count)
            if distance is not None:
                score /= 1 + distance / 10
            ranked.append({
                "name": (place.get("displayName") or {}).get("text", "Cabinet de dermatologie"),
                "specialty": (place.get("primaryTypeDisplayName") or {}).get("text", "Dermatologie"),
                "address": place.get("formattedAddress") or "Adresse non fournie par Google",
                "city": city,
                "distance_km": round(distance, 1) if distance is not None else None,
                "rating": round(float(rating), 1) if rating else None,
                "review_count": count or None,
                "phone": place.get("nationalPhoneNumber") or "",
                "website": place.get("websiteUri") or "",
                "score": round(score, 3),
                "maps_url": place.get("googleMapsUri") or "",
                "source": SOURCE_LABEL,
            })
        return sorted(ranked, key=lambda row: row["score"], reverse=True)

    @api.model
    def search(self, latitude=None, longitude=None, city=""):
        origin = None
        if city:
            if not any(city in cities for cities in MOROCCO_REGIONS.values()):
                raise UserError("Choisissez une ville de la liste.")
            area = city
        else:
            try:
                origin = (float(latitude), float(longitude))
            except (TypeError, ValueError):
                raise UserError("Choisissez une ville ou autorisez la géolocalisation.") from None
            if not -90 <= origin[0] <= 90 or not -180 <= origin[1] <= 180:
                raise UserError("Coordonnées de géolocalisation hors limites.")
            area = "près de %s,%s" % origin
        fallback = self.maps_fallback_url(area)
        key = self.env["ir.config_parameter"].sudo().get_param("alyaskin_ai.google_places_key")
        if not key:
            return {"configured": False, "places": [], "maps_url": fallback}
        body = {
            "textQuery": "dermatologue %s" % city if city else "dermatologue",
            "languageCode": "fr",
            "regionCode": "MA",
            "maxResultCount": 20,
        }
        if origin:
            body["locationBias"] = {"circle": {
                "center": {"latitude": origin[0], "longitude": origin[1]},
                "radius": 25000,
            }}
        try:
            response = requests.post(
                "https://places.googleapis.com/v1/places:searchText",
                headers={
                    "X-Goog-Api-Key": key,
                    "X-Goog-FieldMask": (
                        "places.displayName,places.formattedAddress,places.rating,"
                        "places.userRatingCount,places.googleMapsUri,places.primaryTypeDisplayName,"
                        "places.location,places.nationalPhoneNumber,places.websiteUri"
                    ),
                    "Content-Type": "application/json",
                },
                json=body,
                timeout=(8, 20),
            )
            response.raise_for_status()
            raw_places = response.json().get("places", [])
        except (requests.RequestException, ValueError):
            # Do not surface API-key material, provider body, or HTTP trace to visitors.
            return {"configured": False, "places": [], "maps_url": fallback}
        dermatologist_places = [
            place for place in raw_places
            if "dermat" in str((place.get("primaryTypeDisplayName") or {}).get("text", "")).lower()
            or "dermat" in str((place.get("displayName") or {}).get("text", "")).lower()
        ]
        return {
            "configured": True,
            "places": self.rank_places(dermatologist_places, origin, city),
            "maps_url": fallback,
        }
