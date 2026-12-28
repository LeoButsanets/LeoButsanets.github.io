# Transforme le PSD de l'écran d'ordinateur en images pour le site.
#
#   uv run --exclude-newer "7 days" --with psd-tools --with pillow \
#       python outils/psd_ecran.py "<chemin>/écran.psd"
#
# Règles (calques visibles seulement) :
#  - un calque opaque qui couvre toute la page (le papier) est ignoré ;
#  - un petit calque (moins de 60 px) est une croix ;
#  - un calque large et bas dans la barre du haut est un onglet ;
#  - tout le reste forme le cadre de l'écran.
# Les onglets sont numérotés de gauche à droite ; chaque croix est rattachée
# à l'onglet dans lequel elle se trouve.
#
# Écrit src/assets/ecran/ (cadre.png, onglet-N.png, croix-N.png)
# et src/scene/ecran.json (places, en pixels du cadre recadré).

import json
import sys
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

RACINE = Path(__file__).resolve().parent.parent


def main(chemin):
    psd = PSDImage.open(chemin)
    L, H = psd.size
    cadre = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    onglets, croix = [], []
    for calque in psd:
        brut = calque.topil()
        if not calque.visible or brut is None:
            continue
        image = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        image.paste(brut.convert("RGBA"), (calque.left, calque.top))
        boite = image.getchannel("A").getbbox()
        if boite is None:
            continue
        l, h = boite[2] - boite[0], boite[3] - boite[1]
        opaque = sum(image.getchannel("A").histogram()[128:]) / (L * H)
        if boite == (0, 0, L, H) and opaque > 0.9:
            continue
        if l < 60 and h < 60:
            croix.append((boite, image))
        elif 200 < l < L / 2 and h < 200:
            onglets.append((boite, image))
        else:
            cadre.alpha_composite(image)

    dossier = RACINE / "src" / "assets" / "ecran"
    dossier.mkdir(parents=True, exist_ok=True)
    ox, oy, x1, y1 = cadre.getchannel("A").getbbox()
    cadre.crop((ox, oy, x1, y1)).save(dossier / "cadre.png", optimize=True)

    def place(b):
        return {"x": b[0] - ox, "y": b[1] - oy, "l": b[2] - b[0], "h": b[3] - b[1]}

    sortie = []
    for n, (boite, image) in enumerate(sorted(onglets, key=lambda o: o[0][0]), 1):
        image.crop(boite).save(dossier / f"onglet-{n}.png", optimize=True)
        entree = {"n": n, **place(boite)}
        for bc, ic in croix:
            cx, cy = (bc[0] + bc[2]) / 2, (bc[1] + bc[3]) / 2
            if boite[0] <= cx <= boite[2] and boite[1] <= cy <= boite[3]:
                ic.crop(bc).save(dossier / f"croix-{n}.png", optimize=True)
                entree["croix"] = place(bc)
        sortie.append(entree)
        print(f"onglet {n}: {boite}  croix: {'oui' if 'croix' in entree else 'NON'}")

    (RACINE / "src" / "scene" / "ecran.json").write_text(
        json.dumps({"largeur": x1 - ox, "hauteur": y1 - oy, "onglets": sortie}, indent="\t") + "\n"
    )
    print(f"cadre {x1 - ox} x {y1 - oy}, {len(sortie)} onglets")


if __name__ == "__main__":
    main(sys.argv[1])
