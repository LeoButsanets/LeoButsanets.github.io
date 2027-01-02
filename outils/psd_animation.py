"""Sort les dessins d'une animation depuis un seul PSD.

uv run --exclude-newer "7 days" --with psd-tools --with pillow python outils/psd_animation.py \
    <fichier.psd> <nom> --images "Perso 1,Perso 2,Perso 3" [--masquer "Original.,Original :"]

Le décor = les calques visibles, moins ceux de --images et de --masquer.
Pour chaque calque de --images, écrit src/assets/scenes/<nom>-<n>.jpg : le décor
avec ce seul calque, à sa place dans la pile. Tous les calques sont posés en mode
normal (les modes de fusion du PSD sont ignorés), ramenés à 2360 px de large.
"""
import argparse
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

a = argparse.ArgumentParser()
a.add_argument("psd")
a.add_argument("nom")
a.add_argument("--images", required=True)
a.add_argument("--masquer", default="")
o = a.parse_args()
images = [n.strip() for n in o.images.split(",")]
masques = {n.strip() for n in o.masquer.split(",") if n.strip()}

psd = PSDImage.open(o.psd)
dossier = Path(__file__).resolve().parent.parent / "src/assets/scenes"
for n, courant in enumerate(images, 1):
    page = Image.new("RGBA", psd.size, (255, 255, 255, 255))
    for calque in psd:
        nom = calque.name.strip()
        if nom in masques or (nom in images and nom != courant):
            continue
        if not calque.visible and nom != courant:
            continue
        brut = calque.topil()
        if brut is None:
            continue
        c = Image.new("RGBA", psd.size, (0, 0, 0, 0))
        c.paste(brut.convert("RGBA"), (calque.left, calque.top))
        if calque.opacity < 255:
            c.putalpha(c.getchannel("A").point(lambda v: v * calque.opacity // 255))
        page.alpha_composite(c)
    page = page.convert("RGB").resize((2360, round(2360 * psd.height / psd.width)), Image.LANCZOS)
    sortie = dossier / f"{o.nom}-{n}.jpg"
    page.save(sortie, quality=86)
    print(sortie.name, page.size, "coin #%02x%02x%02x" % page.getpixel((page.width - 40, 40)))
