"""Mise au carré des photos produit, partagée par les scripts d'import."""

import io

from PIL import Image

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
    try:
        fmt = (Image.open(io.BytesIO(raw)).format or "png").lower()
    except Exception:  # contenu non reconnu : on garde la sauvegarde brute
        fmt = "bin"
    return {"jpeg": "jpg"}.get(fmt, fmt)
