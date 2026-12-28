"""Assemble des images en une planche légendée.

uv run --exclude-newer "7 days" --with pillow python outils/planche.py <sortie.jpg> <colonnes> <image>...
La légende de chaque image est son nom de fichier.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sortie, colonnes, fichiers = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
L, MARGE, BANDE = 900, 24, 44
images = [Image.open(f).convert("RGB") for f in fichiers]
H = round(L * images[0].height / images[0].width)
lignes = -(-len(images) // colonnes)
planche = Image.new("RGB", (colonnes * (L + MARGE) + MARGE, lignes * (H + BANDE + MARGE) + MARGE), "#ffffff")
police = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
dessin = ImageDraw.Draw(planche)
for i, (im, f) in enumerate(zip(images, fichiers)):
    x = MARGE + (i % colonnes) * (L + MARGE)
    y = MARGE + (i // colonnes) * (H + BANDE + MARGE)
    planche.paste(im.resize((L, H)), (x, y + BANDE))
    dessin.text((x, y + 6), Path(f).stem.replace("-", " "), fill="#222222", font=police)
planche.save(sortie, quality=88)
print(sortie, planche.size)
