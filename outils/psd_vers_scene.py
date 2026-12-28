# Transforme un PSD (export Procreate) en pièce pour le site.
#
#   uv run --exclude-newer "7 days" --with psd-tools --with pillow \
#       python outils/psd_vers_scene.py <fichier.psd> <pièce>
#
# Règles :
#  - seuls les calques VISIBLES sont pris ;
#  - un calque visible qui couvre toute la page devient le fond ;
#  - les calques voisins qui se superposent (le trait et sa couleur) sont
#    fusionnés en un seul objet ;
#  - l'objet prend le nom de son calque nommé (« Lit 2 » -> lit). Si aucun de
#    ses calques n'a de vrai nom, il s'appelle objet-N : renomme alors un des
#    calques dans Procreate, ou ajoute une ligne dans NOMS ci-dessous.
#
# Écrit src/assets/scene/<pièce>/ (fond.jpg + un PNG recadré par objet)
# et src/scene/<pièce>.calques.json (place et ordre de chaque objet).

import json
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

# Nom de calque dans le PSD -> nom de l'objet sur le site.
NOMS = {
    "Lit 2": "lit",
    "Couleur Lit": "lit",
    "Table De Chevet 2": "chevet",
    "Calque 21": "lampe",
    "Calque 30": "fenetre",
    "Calque 31": "fenetre",
    "Calque 26": "clavier",
    "Clavier Souris": "clavier",
    "Calque 14": "chaise",
    "Calque 24": "chaise",
}

RACINE = Path(__file__).resolve().parent.parent


def slug(nom):
    s = unicodedata.normalize("NFD", nom).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def recouvrement(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    aire = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return inter / (aire(a) + aire(b) - inter) if inter else 0.0


def main(chemin_psd, piece):
    psd = PSDImage.open(chemin_psd)
    L, H = psd.size
    dossier = RACINE / "src" / "assets" / "scene" / piece
    dossier.mkdir(parents=True, exist_ok=True)

    fond = None
    groupes = []  # [{noms, boite, image}]
    for calque in psd:
        if not calque.visible:
            continue
        brut = calque.topil()
        if brut is None:
            continue
        image = Image.new("RGBA", (L, H), (0, 0, 0, 0))
        image.paste(brut.convert("RGBA"), (calque.left, calque.top))
        boite = image.getchannel("A").getbbox()
        if boite is None:
            continue
        opaque = sum(image.getchannel("A").histogram()[128:]) / (L * H)
        if boite == (0, 0, L, H) and opaque > 0.9:
            fond = image
            continue
        if groupes and recouvrement(groupes[-1]["boite"], boite) > 0.5:
            g = groupes[-1]
            g["image"].alpha_composite(image)
            g["boite"] = g["image"].getchannel("A").getbbox()
            g["noms"].append(calque.name.strip())
        else:
            groupes.append({"noms": [calque.name.strip()], "boite": boite, "image": image})

    if fond is None:
        fond = Image.new("RGBA", (L, H), (255, 255, 255, 255))
    fond.convert("RGB").save(dossier / "fond.jpg", quality=88)
    # Couleur moyenne du fond : elle remplit les bords quand l'écran est plus large.
    couleur = "#%02x%02x%02x" % fond.convert("RGB").resize((1, 1)).getpixel((0, 0))

    calques, vus = [], set()
    for n, g in enumerate(groupes, 1):
        ident = next((NOMS[x] for x in g["noms"] if x in NOMS), None)
        if ident is None:
            vrai = next((x for x in g["noms"] if not re.fullmatch(r"Calque \d+", x)), None)
            ident = slug(vrai) if vrai else f"objet-{n}"
        if ident in vus:
            ident = f"{ident}-{n}"
        vus.add(ident)
        x0, y0, x1, y1 = g["boite"]
        g["image"].crop(g["boite"]).save(dossier / f"{ident}.png", optimize=True)
        calques.append({"id": ident, "x": x0, "y": y0, "l": x1 - x0, "h": y1 - y0})
        marque = "  <- à nommer" if ident.startswith("objet-") else ""
        print(f"{ident:12} {g['noms']}{marque}")

    sortie = RACINE / "src" / "scene" / f"{piece}.calques.json"
    sortie.write_text(
        json.dumps(
            {"largeur": L, "hauteur": H, "couleurFond": couleur, "calques": calques},
            indent="\t",
        )
        + "\n"
    )
    print(f"{len(calques)} objets -> {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
