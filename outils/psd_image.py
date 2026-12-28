"""Aplatit un PSD (calques visibles seulement) en une image pour une scène.

uv run --exclude-newer "7 days" --with psd-tools --with pillow python outils/psd_image.py <fichier.psd> <nom>
écrit src/assets/scenes/<nom>.jpg et affiche la couleur du fond (coin haut droit).
"""
import sys
from pathlib import Path
from psd_tools import PSDImage

psd, nom = sys.argv[1], sys.argv[2]
image = PSDImage.open(psd).composite().convert("RGB")
sortie = Path(__file__).resolve().parent.parent / "src/assets/scenes" / f"{nom}.jpg"
image.save(sortie, quality=90)
r, g, b = image.getpixel((image.width - 40, 40))
print(sortie, image.size, f"fond #{r:02x}{g:02x}{b:02x}")
