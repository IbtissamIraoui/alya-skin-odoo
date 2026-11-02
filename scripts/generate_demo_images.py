"""Create original, generic Alya Skin package illustrations for the 49 demo products."""

import csv
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "demo"
OUT = DATA / "images"
OUT.mkdir(parents=True, exist_ok=True)

PALETTES = {
    "cat_cleanser": (127, 190, 183),
    "cat_serums": (182, 155, 209),
    "cat_moisturizers": (227, 177, 150),
    "cat_solar": (241, 194, 92),
    "cat_body": (202, 169, 119),
    "cat_hair": (137, 167, 119),
    "cat_sets": (113, 139, 184),
}
FONT_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Verdana.ttf",
]


def font(size):
    for path in FONT_PATHS:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def centered(draw, xy, text, chosen_font, fill):
    box = draw.textbbox((0, 0), text, font=chosen_font)
    draw.text((xy[0] - (box[2] - box[0]) / 2, xy[1]), text, font=chosen_font, fill=fill)


def draw_package(draw, category, color):
    dark = tuple(max(channel - 45, 0) for channel in color)
    light = tuple(min(channel + 45, 255) for channel in color)
    if category == "cat_sets":
        draw.rounded_rectangle((145, 155, 255, 355), radius=16, fill=color, outline=dark, width=4)
        draw.rounded_rectangle((260, 190, 360, 355), radius=14, fill=light, outline=dark, width=4)
        draw.rectangle((178, 130, 222, 157), fill=dark)
        draw.rectangle((288, 165, 332, 192), fill=dark)
    elif category == "cat_moisturizers":
        draw.rounded_rectangle((150, 205, 355, 345), radius=28, fill=color, outline=dark, width=5)
        draw.rounded_rectangle((175, 177, 330, 220), radius=12, fill=dark)
    elif category in {"cat_solar", "cat_body"}:
        draw.rounded_rectangle((180, 130, 330, 375), radius=38, fill=color, outline=dark, width=5)
        draw.rounded_rectangle((225, 95, 285, 138), radius=8, fill=dark)
    else:
        draw.rounded_rectangle((178, 145, 332, 380), radius=42, fill=color, outline=dark, width=5)
        draw.rectangle((220, 112, 290, 153), fill=dark)
        if category == "cat_serums":
            draw.rounded_rectangle((236, 88, 275, 117), radius=6, fill=(71, 75, 79))
            draw.rectangle((250, 74, 261, 94), fill=(71, 75, 79))
    draw.rounded_rectangle((198, 220, 312, 314), radius=8, fill=(250, 248, 241))
    return dark


with (DATA / "products.csv").open(encoding="utf-8-sig", newline="") as stream:
    products = list(csv.DictReader(stream))

for product in products:
    image = Image.new("RGB", (512, 512), (248, 246, 239))
    draw = ImageDraw.Draw(image)
    category = product["categ_id"]
    color = PALETTES[category]
    draw.ellipse((100, 95, 412, 417), fill=(239, 234, 221))
    dark = draw_package(draw, category, color)
    centered(draw, (255, 235), "ALYA SKIN", font(14), dark)
    code = product["default_code"]
    centered(draw, (255, 272), code, font(17), (66, 71, 70))
    name = re.sub(r"\s+", " ", product["name"]).strip()
    words = name.split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font(16))[2] > 430 and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    for line_number, line in enumerate(lines[:2]):
        centered(draw, (256, 434 + line_number * 22), line, font(16), (65, 68, 67))
    centered(draw, (256, 486), "ILLUSTRATION DE DEMONSTRATION", font(10), (120, 120, 113))
    image.save(OUT / f"{code}.png", optimize=True)

if len(products) != 49 or len(list(OUT.glob("ALY-*.png"))) != 49:
    raise RuntimeError("Il faut générer exactement 49 illustrations de produits.")
print(f"49 illustrations Alya originales générées dans {OUT}")
