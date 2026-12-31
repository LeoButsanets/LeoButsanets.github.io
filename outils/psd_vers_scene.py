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
    "Couleur Lit": "lit",
    "Lit": "lit",
    "Table Chevet Couleur": "chevet",
    "Table Chevet": "chevet",
    # Lampe de chevet : son calque de trait s'appelle « Lampe » suivi d'une espace,
    # ce qui le distingue de la lampe du guéridon (« Lampe » tout court).
    "Lampe Col": "lampe-chevet",
    "Lampe ": "lampe-chevet",
    "Calque 25": "bureau",
    "Calque 24": "bureau",
    "Table Chevet 2 Color": "gueridon",
    "Table De Chevet 2": "gueridon",
    "Lampe 2 Color": "lampe",
    "Lampe": "lampe",
    "Calque 31": "cadre",
    "Calque 30": "cadre",
    "Calque 34": "cadre",
    "Calque 33": "cadre",
    "Ordi Coloré": "ordinateur",
    "Ordi i": "ordinateur",
    "Clavier Color": "clavier",
    "Clavier": "clavier",
    "Livre Color": "livre",
    "Livre": "livre",
    "Fenetre": "fenetre",
    "Chaise Bureau Couleurs": "chaise",
    "Chaise Bureau": "chaise",
    "Couleur Casque": "casque",
    "Casque": "casque",
}

# Les mesures écrites pour le site sont ramenées à cette largeur, quelle que soit
# la taille de la toile : agrandir la toile rend le dessin plus net sans rien décaler.
LARGEUR_REFERENCE = 2360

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


def boite_utile(alpha):
    """La boîte du dessin sans les petites traces isolées (un coup de crayon perdu loin de l'objet)."""
    pas = 16
    l, h = max(1, alpha.width // pas), max(1, alpha.height // pas)
    grille = alpha.point(lambda v: 255 if v > 32 else 0).resize((l, h), Image.BOX).load()
    vu, taches = set(), []
    for y in range(h):
        for x in range(l):
            if grille[x, y] == 0 or (x, y) in vu:
                continue
            pile, cases = [(x, y)], []
            vu.add((x, y))
            while pile:
                cx, cy = pile.pop()
                cases.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        v = (cx + dx, cy + dy)
                        if 0 <= v[0] < l and 0 <= v[1] < h and v not in vu and grille[v] > 0:
                            vu.add(v)
                            pile.append(v)
            taches.append(cases)
    if not taches:
        return alpha.getbbox()
    seuil = max(len(t) for t in taches) * 0.03
    gardees = [c for t in taches if len(t) >= seuil for c in t]
    x0 = min(c[0] for c in gardees) * pas
    y0 = min(c[1] for c in gardees) * pas
    x1 = min(alpha.width, (max(c[0] for c in gardees) + 1) * pas)
    y1 = min(alpha.height, (max(c[1] for c in gardees) + 1) * pas)
    # On resserre au pixel près à l'intérieur de cette zone.
    b = alpha.crop((x0, y0, x1, y1)).getbbox()
    return (x0 + b[0], y0 + b[1], x0 + b[2], y0 + b[3])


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
        if image.getchannel("A").getbbox() is None:
            continue
        boite = boite_utile(image.getchannel("A"))
        opaque = sum(image.getchannel("A").histogram()[128:]) / (L * H)
        if opaque > 0.9:
            # Presque toute la page est couverte : c'est le fond (posé sur du blanc
            # au cas où il ne va pas tout à fait jusqu'aux bords).
            fond = Image.new("RGBA", (L, H), (255, 255, 255, 255))
            fond.alpha_composite(image)
            continue
        nom = calque.name.strip()
        ident = NOMS.get(calque.name, NOMS.get(nom))
        dernier = groupes[-1] if groupes else None
        # Même objet que le calque précédent : même nom dans NOMS, ou, faute de nom,
        # deux calques qui se superposent (le trait et sa couleur).
        if dernier and (
            (ident and dernier["ident"] == ident)
            or ((ident is None or dernier["ident"] is None) and recouvrement(dernier["boite"], boite) > 0.5)
        ):
            dernier["image"].alpha_composite(image)
            dernier["boite"] = boite_utile(dernier["image"].getchannel("A"))
            dernier["noms"].append(nom)
            dernier["ident"] = dernier["ident"] or ident
        else:
            groupes.append({"noms": [nom], "ident": ident, "boite": boite, "image": image})

    if fond is None:
        fond = Image.new("RGBA", (L, H), (255, 255, 255, 255))
    fond.convert("RGB").save(dossier / "fond.jpg", quality=88)
    # Couleur moyenne du fond : elle remplit les bords quand l'écran est plus large.
    couleur = "#%02x%02x%02x" % fond.convert("RGB").resize((1, 1)).getpixel((0, 0))

    k = L / LARGEUR_REFERENCE
    u = lambda v: round(v / k, 1)
    calques, vus = [], set()
    for n, g in enumerate(groupes, 1):
        ident = g["ident"]
        if ident is None:
            vrai = next((x for x in g["noms"] if not re.fullmatch(r"Calque \d+", x)), None)
            ident = slug(vrai) if vrai else f"objet-{n}"
        if ident in vus:
            ident = f"{ident}-{n}"
        vus.add(ident)
        x0, y0, x1, y1 = g["boite"]
        g["image"].crop(g["boite"]).save(dossier / f"{ident}.png", optimize=True)
        calques.append({"id": ident, "x": u(x0), "y": u(y0), "l": u(x1 - x0), "h": u(y1 - y0)})
        marque = "  <- à nommer" if ident.startswith("objet-") else ""
        print(f"{ident:12} {g['noms']}{marque}")

    sortie = RACINE / "src" / "scene" / f"{piece}.calques.json"
    sortie.write_text(
        json.dumps(
            {"largeur": u(L), "hauteur": u(H), "couleurFond": couleur, "calques": calques},
            indent="\t",
        )
        + "\n"
    )
    print(f"{len(calques)} objets -> {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
