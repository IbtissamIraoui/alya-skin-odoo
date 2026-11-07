"""Génère l'image de marque du produit « Analyse de peau Alya Premium » (1024x1024).

Fond crème #FBF4F2, feuille du logo Alya en prune #6B4560, texte « Analyse de peau ».
Sortie : custom_addons/alyaskin_ai_advisor/static/img/analysis_product.png
(chargée par data/analysis_product.xml). Polices DM Sans / Playfair du thème.

    python scripts/generate_analysis_image.py
"""

import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "custom_addons" / "stock_notify_website" / "static" / "src" / "fonts"
OUT = ROOT / "custom_addons" / "alyaskin_ai_advisor" / "static" / "img" / "analysis_product.png"

CREAM, PLUM, ROSE, LEAF_FILL = "#FBF4F2", "#6B4560", "#A66C7A", "#F3E3DF"
SIZE, SS = 1024, 2  # suréchantillonnage pour l'anticrénelage

# Feuille reprise du logo (alyaskin-logo.svg), chemins relatifs « c » uniquement.
LEAF_OUTLINE = "M62 17c-28 17-39 39-31 59 7 18 26 24 43 12 18-13 19-40-12-71Z"
LEAF_STROKES = ["M62 18c-2 27-1 49 10 70", "M63 49c-12-1-20-7-24-17", "M67 64c12-2 20-8 24-18"]
LEAF_BASE = "M43 91c13 8 28 9 42 1"


def path_points(d, steps=40):
    """Points d'un chemin SVG limité à M (absolu) + c (cubiques relatives)."""
    nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]
    x, y = nums[0], nums[1]
    points = [(x, y)]
    for i in range(2, len(nums) - 5, 6):
        c1 = (x + nums[i], y + nums[i + 1])
        c2 = (x + nums[i + 2], y + nums[i + 3])
        end = (x + nums[i + 4], y + nums[i + 5])
        for s in range(1, steps + 1):
            t = s / steps
            mt = 1 - t
            points.append((
                mt ** 3 * x + 3 * mt * mt * t * c1[0] + 3 * mt * t * t * c2[0] + t ** 3 * end[0],
                mt ** 3 * y + 3 * mt * mt * t * c1[1] + 3 * mt * t * t * c2[1] + t ** 3 * end[1],
            ))
        x, y = end
    return points


def main():
    big = SIZE * SS
    img = Image.new("RGB", (big, big), CREAM)
    draw = ImageDraw.Draw(img)

    # Feuille : boîte d'origine ≈ x 27-96, y 12-100 ; centrée en haut de l'image.
    scale = 5.2 * SS
    ox, oy = big / 2 - 62 * scale, 150 * SS - 12 * scale

    def tr(points):
        return [(ox + px * scale, oy + py * scale) for px, py in points]

    width = int(4 * scale * 0.9)

    def stroke(points, color):
        # trait « au pinceau rond » : disques rapprochés, extrémités et jointures arrondies
        r = width / 2
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / 2))
            for k in range(n + 1):
                px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                draw.ellipse((px - r, py - r, px + r, py + r), fill=color)

    outline = tr(path_points(LEAF_OUTLINE))
    draw.polygon(outline, fill=LEAF_FILL)
    stroke(outline + [outline[0]], PLUM)
    for d in LEAF_STROKES:
        stroke(tr(path_points(d)), PLUM)
    stroke(tr(path_points(LEAF_BASE)), ROSE)
    cx, cy = ox + 61 * scale, oy + 18 * scale
    draw.ellipse((cx - 5 * scale, cy - 5 * scale, cx + 5 * scale, cy + 5 * scale), fill=ROSE)

    title = ImageFont.truetype(str(FONTS / "playfair-display-latin-500-normal.woff2"), 104 * SS)
    small = ImageFont.truetype(str(FONTS / "dm-sans-latin-600-normal.woff2"), 30 * SS)
    draw.text((big / 2, 760 * SS), "Analyse de peau", font=title, fill=PLUM, anchor="mm")
    draw.text((big / 2, 862 * SS), "ALYA SKIN · PREMIUM", font=small, fill=ROSE, anchor="mm")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.resize((SIZE, SIZE), Image.LANCZOS).save(OUT, optimize=True)
    print(f"Image écrite : {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
