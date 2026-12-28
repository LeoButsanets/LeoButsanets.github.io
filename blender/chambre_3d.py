# La chambre en 3D, aux couleurs du dessin Procreate, façon maquette :
# aplats sans reflets, contour noir, sol et deux murs seulement.
# Rend plusieurs angles de vue sous plusieurs lumières dans blender/rendus/3d/
# et enregistre blender/chambre-3d.blend.
#
# Lancer :
#   /Applications/Blender.app/Contents/MacOS/Blender --background --python blender/chambre_3d.py
#
# Unités : mètres. x = gauche/droite, y = profondeur (mur du fond en y = +2.25), z = hauteur.

import math
import os

import bpy
from mathutils import Vector

DOSSIER = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(DOSSIER, "rendus", "3d")

# ---------- réglages ----------
# Couleurs relevées sur le dessin (sauf mur et sol, absents du dessin : proposition).
COULEURS = {
    "mur": "#e6d9b8",
    "sol": "#bbaee7",
    "papier": "#ccbb9c",
    "bleu": "#2f5fc0",
    "orange": "#e0562a",
    "matelas": "#3d8f84",
    "rouge": "#d9261c",
    "abat_jour": "#f1ead0",
    "jaune": "#e3b63a",
    "rose": "#f08a9a",
    "bordeaux": "#8c1f33",
    "ecran": "#1c2a2a",
    "vert": "#2f8a72",
    "metal": "#b9bcc0",
    "cadre": "#d94a45",
    "vitre": "#c9bdb0",
    "ciel": "#9db4e6",
    "clavier": "#3a3f44",
    "casque": "#b9a7d9",
}
EPAISSEUR_TRAIT = 1.3
LARGEUR, HAUTEUR = 1500, 1000

# Les angles de vue : position de la caméra, point visé, focale (ou largeur en vue de dessus).
VUES = {
    "face": {"pos": (0.1, -5.5, 2.3), "cible": (0.0, 0.6, 1.0), "focale": 30},
    "trois-quarts": {"pos": (5.4, -4.8, 3.8), "cible": (-0.3, 0.5, 0.5), "focale": 36},
    "dessus": {"pos": (0.0, 0.0, 10.0), "cible": (0.0, 0.0, 0.0), "ortho": 7.4},
}
# Les lumières : force du ciel, du soleil (ou de la lune), lampe et écran allumés ou non.
LUMIERES = {
    "jour": {"ciel": ("#ffffff", 0.75), "astre": ("#fff1d6", 3.2), "lampe": 0, "ecran": 0,
             "fenetre": ("#9db4e6", 1.0)},
    "nuit-lampe": {"ciel": ("#3a4a9a", 0.10), "astre": ("#9fb4ff", 0.25), "lampe": 30, "ecran": 0,
                   "fenetre": ("#1b2560", 0.6)},
    "nuit-lune": {"ciel": ("#3a4a9a", 0.13), "astre": ("#aebfff", 1.6), "lampe": 0, "ecran": 2.5,
                  "fenetre": ("#2a3a8a", 1.0)},
}
# Ce qu'on rend : (vue, lumière).
RENDUS = [
    ("face", "jour"), ("trois-quarts", "jour"), ("dessus", "jour"),
    ("face", "nuit-lampe"), ("trois-quarts", "nuit-lune"), ("dessus", "nuit-lampe"),
]

# ---------- remise à zéro ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def lineaire(hexa):
    """Couleur d'écran (#rrggbb) vers les valeurs que Blender attend."""
    def canal(v):
        v = v / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    h = hexa.lstrip("#")
    return tuple(canal(int(h[i:i + 2], 16)) for i in (0, 2, 4)) + (1,)


def matiere(nom):
    if nom in bpy.data.materials:
        return bpy.data.materials[nom]
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = lineaire(COULEURS[nom])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    return m


def matiere_rayee(nom, fond, rayure, nombre, part):
    """Rayures dans la longueur de l'objet, comme la couette du dessin."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    coord = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    fois = n.new("ShaderNodeMath"); fois.operation = "MULTIPLY"; fois.inputs[1].default_value = nombre
    frac = n.new("ShaderNodeMath"); frac.operation = "FRACT"
    seuil = n.new("ShaderNodeMath"); seuil.operation = "GREATER_THAN"; seuil.inputs[1].default_value = 1 - part
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = lineaire(COULEURS[fond])
    mix.inputs["B"].default_value = lineaire(COULEURS[rayure])
    l.new(coord.outputs["Object"], sep.inputs[0])
    l.new(sep.outputs["X"], fois.inputs[0])
    l.new(fois.outputs[0], frac.inputs[0])
    l.new(frac.outputs[0], seuil.inputs[0])
    l.new(seuil.outputs[0], mix.inputs["Factor"])
    l.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return m


def matiere_lumineuse(nom, couleur):
    """Matière qui peut s'allumer : on règle sa force selon la lumière choisie."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = lineaire(COULEURS[couleur])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = lineaire(COULEURS[couleur])
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return m


def collection(nom):
    c = bpy.data.collections.get(nom)
    if c is None:
        c = bpy.data.collections.new(nom)
        scene.collection.children.link(c)
    return c


def ranger(obj, nom, coll, mat):
    obj.name = nom
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection(coll).objects.link(obj)
    obj.data.materials.append(mat if not isinstance(mat, str) else matiere(mat))
    return obj


def boite(nom, centre, taille, mat, coll, rot=(0, 0, 0), arrondi=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre, rotation=rot)
    o = bpy.context.active_object
    o.scale = taille
    if arrondi:
        bpy.ops.object.transform_apply(scale=True)
        b = o.modifiers.new("arrondi", "BEVEL")
        b.width, b.segments = arrondi, 6
        bpy.ops.object.shade_smooth()
    return ranger(o, nom, coll, mat)


def cylindre(nom, centre, rayon, hauteur, mat, coll, rot=(0, 0, 0), rayon_haut=None):
    if rayon_haut is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=rayon, depth=hauteur, location=centre,
                                            rotation=rot, vertices=48)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=rayon, radius2=rayon_haut, depth=hauteur,
                                        location=centre, rotation=rot, vertices=48)
    bpy.ops.object.shade_smooth()
    o = bpy.context.active_object
    return ranger(o, nom, coll, mat)


def pieds(nom, cx, cy, lx, ly, h, mat, coll, ep=0.06):
    for i, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        boite(f"{nom}_pied{i}", (cx + sx * (lx / 2 - ep), cy + sy * (ly / 2 - ep), h / 2),
              (ep, ep, h), mat, coll)


# ---------- la pièce : un sol et deux murs, comme une maquette ----------
L, P, H = 5.2, 4.5, 2.7
EP = 0.12
boite("sol", (0, 0, -EP / 2), (L, P, EP), "sol", "decor")
boite("mur_gauche", (-L / 2 - EP / 2, 0, H / 2 - EP / 2), (EP, P, H + EP), "mur", "decor")

# Le mur du fond est percé par la fenêtre.
FX, FZ, FL, FH = 1.85, 1.55, 1.0, 1.3
MY = P / 2 + EP / 2
g, d = -L / 2 - EP, L / 2
boite("mur_fond_gauche", ((g + FX - FL / 2) / 2, MY, H / 2 - EP / 2), (FX - FL / 2 - g, EP, H + EP), "mur", "decor")
boite("mur_fond_droite", ((FX + FL / 2 + d) / 2, MY, H / 2 - EP / 2), (d - FX - FL / 2, EP, H + EP), "mur", "decor")
bas = FZ - FH / 2
boite("mur_fond_bas", (FX, MY, (bas - EP) / 2), (FL, EP, bas + EP), "mur", "decor")
haut = FZ + FH / 2
boite("mur_fond_haut", (FX, MY, (haut + H) / 2), (FL, EP, H - haut), "mur", "decor")

# ---------- fenêtre : cadre rouge, battants ouverts vers l'intérieur ----------
FY = P / 2
for nom, c, t in [
    ("haut", (FX, FY, haut), (FL + 0.12, 0.1, 0.07)),
    ("bas", (FX, FY - 0.02, bas), (FL + 0.2, 0.16, 0.06)),
    ("gauche", (FX - FL / 2, FY, FZ), (0.07, 0.1, FH)),
    ("droite", (FX + FL / 2, FY, FZ), (0.07, 0.1, FH)),
]:
    boite(f"fenetre_{nom}", c, t, "cadre", "fenetre")
OUVERTURE = math.radians(68)
for cote, signe in (("g", 1), ("d", -1)):
    charniere = Vector((FX - signe * FL / 2, FY - 0.05, FZ))
    direction = Vector((signe * math.cos(OUVERTURE), -math.sin(OUVERTURE), 0))
    centre = charniere + direction * (FL / 4)
    rot = (0, 0, -signe * OUVERTURE)
    boite(f"battant_{cote}", centre, (FL / 2, 0.04, FH - 0.04), "cadre", "fenetre", rot=rot)
    for i, dz in enumerate((-FH / 4 + 0.01, FH / 4 - 0.01)):
        boite(f"battant_{cote}_vitre{i}", centre + Vector((0, 0, dz)),
              (FL / 2 - 0.12, 0.05, FH / 2 - 0.14), "vitre", "fenetre", rot=rot)
# Le ciel derrière la fenêtre : il brille mais ne fait pas d'ombre, pour laisser passer le soleil.
mat_ciel = matiere_lumineuse("ciel_dehors", "ciel")
ciel = boite("ciel", (FX - 0.1, P / 2 + EP + 0.02, FZ), (1.5, 0.01, 1.7), mat_ciel, "fenetre")
ciel.visible_shadow = False

# ---------- lit : matelas vert, couette et oreillers rayés ----------
LX, LY, LL, LP = -1.5, 0.35, 2.05, 1.5
boite("lit_sommier", (LX, LY, 0.22), (LL, LP, 0.1), "bordeaux", "lit")
pieds("lit", LX, LY, LL, LP, 0.18, "bordeaux", "lit")
boite("lit_matelas", (LX, LY, 0.38), (LL, LP, 0.22), "matelas", "lit", arrondi=0.05)
rayures = matiere_rayee("couette", "bleu", "orange", 7, 0.32)
boite("lit_couette", (LX + 0.38, LY, 0.42), (1.3, LP + 0.1, 0.22), rayures, "lit", arrondi=0.07)
rayures_oreiller = matiere_rayee("oreiller", "bleu", "orange", 4, 0.3)
for i, dy in enumerate((-0.37, 0.37)):
    boite(f"lit_oreiller{i}", (LX - 0.72, LY + dy, 0.55), (0.45, 0.62, 0.14), rayures_oreiller, "lit",
          rot=(0, math.radians(-8), math.radians(90 + (6 if i else -5))), arrondi=0.06)

# ---------- table de chevet rouge, lampe, livre ----------
CX, CY = -2.25, -0.85
boite("chevet", (CX, CY, 0.27), (0.5, 0.45, 0.46), "rouge", "chevet")
pieds("chevet", CX, CY, 0.5, 0.45, 0.06, "rouge", "chevet", ep=0.05)
for i, z in enumerate((0.16, 0.36)):
    boite(f"chevet_tiroir{i}", (CX, CY - 0.226, z), (0.4, 0.01, 0.15), "rouge", "chevet")
    cylindre(f"chevet_bouton{i}", (CX, CY - 0.24, z), 0.018, 0.02, "jaune", "chevet",
             rot=(math.pi / 2, 0, 0))
cylindre("lampe_pied", (CX - 0.1, CY + 0.08, 0.62), 0.03, 0.24, "jaune", "lampe")
cylindre("lampe_socle", (CX - 0.1, CY + 0.08, 0.51), 0.07, 0.02, "jaune", "lampe")
mat_abat = matiere_lumineuse("abat_jour_lampe", "abat_jour")
cylindre("lampe_abat_jour", (CX - 0.1, CY + 0.08, 0.82), 0.15, 0.2, mat_abat, "lampe", rayon_haut=0.09)
boite("livre", (CX + 0.1, CY - 0.06, 0.53), (0.2, 0.27, 0.035), "rose", "livre",
      rot=(0, 0, math.radians(-25)))

# ---------- bureau bordeaux, écran, clavier, casque ----------
BX, BY = 0.55, 1.85
boite("bureau_plateau", (BX, BY, 0.75), (1.5, 0.7, 0.05), "bordeaux", "bureau")
pieds("bureau", BX, BY, 1.5, 0.7, 0.73, "bordeaux", "bureau", ep=0.06)
boite("ecran_dalle", (BX, BY + 0.14, 1.17), (0.82, 0.04, 0.5), "ecran", "ordinateur")
mat_image = matiere_lumineuse("ecran_image", "ecran")
mat_image.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = lineaire("#8fb8ff")
boite("ecran_image", (BX, BY + 0.118, 1.17), (0.76, 0.005, 0.44), mat_image, "ordinateur")
boite("ecran_pied", (BX, BY + 0.17, 0.87), (0.06, 0.04, 0.2), "ecran", "ordinateur")
boite("ecran_socle", (BX, BY + 0.15, 0.785), (0.3, 0.2, 0.015), "ecran", "ordinateur")
boite("clavier", (BX + 0.05, BY - 0.14, 0.79), (0.46, 0.15, 0.02), "clavier", "clavier")
boite("souris", (BX + 0.42, BY - 0.14, 0.795), (0.065, 0.1, 0.03), "clavier", "clavier", arrondi=0.012)
# Casque posé à plat : un arceau et deux écouteurs.
HX, HY = BX - 0.5, BY - 0.12
bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.014, location=(HX, HY, 0.79))
bpy.ops.object.shade_smooth()
ranger(bpy.context.active_object, "casque_arceau", "casque", "casque")
for i, dx in enumerate((-0.1, 0.1)):
    cylindre(f"casque_ecouteur{i}", (HX + dx, HY, 0.805), 0.045, 0.05, "casque", "casque")

# ---------- chaise de bureau verte ----------
SX, SY = 0.75, 1.1
boite("chaise_assise", (SX, SY, 0.48), (0.48, 0.46, 0.08), "vert", "chaise", arrondi=0.03)
boite("chaise_dossier", (SX, SY - 0.24, 0.86), (0.44, 0.07, 0.62), "vert", "chaise",
      rot=(math.radians(-8), 0, 0), arrondi=0.03)
cylindre("chaise_colonne", (SX, SY, 0.26), 0.03, 0.38, "metal", "chaise")
for i in range(5):
    a = i * 2 * math.pi / 5 + 0.3
    boite(f"chaise_branche{i}", (SX + 0.15 * math.cos(a), SY + 0.15 * math.sin(a), 0.085),
          (0.32, 0.04, 0.03), "metal", "chaise", rot=(0, 0, a))
    cylindre(f"chaise_roulette{i}", (SX + 0.3 * math.cos(a), SY + 0.3 * math.sin(a), 0.035),
             0.035, 0.03, "clavier", "chaise", rot=(math.pi / 2, 0, a))

# ---------- lumières ----------
monde = bpy.data.worlds.new("monde")
monde.use_nodes = True
n, l = monde.node_tree.nodes, monde.node_tree.links
fond_lumiere = n["Background"]
# Ce que voit la caméra autour de la maquette : la couleur du papier. Ce qui éclaire : le ciel.
fond_papier = n.new("ShaderNodeBackground")
fond_papier.inputs["Color"].default_value = lineaire(COULEURS["papier"])
chemin = n.new("ShaderNodeLightPath")
melange = n.new("ShaderNodeMixShader")
l.new(chemin.outputs["Is Camera Ray"], melange.inputs["Fac"])
l.new(fond_lumiere.outputs[0], melange.inputs[1])
l.new(fond_papier.outputs[0], melange.inputs[2])
l.new(melange.outputs[0], n["World Output"].inputs["Surface"])
scene.world = monde

# Le soleil (ou la lune) entre par la fenêtre et dessine une tache sur le sol.
astre = bpy.data.lights.new("astre", "SUN")
astre.angle = math.radians(1.5)
o = bpy.data.objects.new("astre", astre)
o.rotation_euler = Vector((-0.55, -1.0, -0.95)).to_track_quat("-Z", "Y").to_euler()
collection("lumieres").objects.link(o)

lampe = bpy.data.lights.new("lampe", "POINT")
lampe.color = lineaire("#ffc76b")[:3]
lampe.shadow_soft_size = 0.12
o = bpy.data.objects.new("lampe", lampe)
o.location = (CX - 0.1, CY + 0.08, 0.84)
collection("lumieres").objects.link(o)
# La lampe éclaire à travers son abat-jour.
bpy.data.objects["lampe_abat_jour"].visible_shadow = False

lueur_ecran = bpy.data.lights.new("lueur_ecran", "AREA")
lueur_ecran.color = lineaire("#8fb8ff")[:3]
lueur_ecran.size = 0.6
o = bpy.data.objects.new("lueur_ecran", lueur_ecran)
o.location = (BX, BY + 0.1, 1.17)
o.rotation_euler = (math.radians(90), 0, 0)
collection("lumieres").objects.link(o)


def eclairer(nom):
    r = LUMIERES[nom]
    fond_lumiere.inputs["Color"].default_value = lineaire(r["ciel"][0])
    fond_lumiere.inputs["Strength"].default_value = r["ciel"][1]
    astre.color = lineaire(r["astre"][0])[:3]
    astre.energy = r["astre"][1]
    lampe.energy = r["lampe"]
    mat_abat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0 if r["lampe"] else 0.0
    lueur_ecran.energy = r["ecran"] * 6
    mat_image.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = r["ecran"]
    b = mat_ciel.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lineaire(r["fenetre"][0])
    b.inputs["Emission Color"].default_value = lineaire(r["fenetre"][0])
    b.inputs["Emission Strength"].default_value = r["fenetre"][1]
    # La nuit, le papier autour de la maquette s'assombrit aussi.
    nuit = nom.startswith("nuit")
    fond_papier.inputs["Color"].default_value = lineaire("#2a2a55" if nuit else COULEURS["papier"])


# ---------- caméras ----------
for nom, v in VUES.items():
    cam = bpy.data.cameras.new(nom)
    if "ortho" in v:
        cam.type = "ORTHO"
        cam.ortho_scale = v["ortho"]
    else:
        cam.lens = v["focale"]
    o = bpy.data.objects.new(f"camera_{nom}", cam)
    o.location = v["pos"]
    o.rotation_euler = (Vector(v["cible"]) - Vector(v["pos"])).to_track_quat("-Z", "Y").to_euler()
    collection("cameras").objects.link(o)

# ---------- rendu : aplats et contour noir ----------
for moteur in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = moteur
        break
    except TypeError:
        continue
scene.eevee.taa_render_samples = 48
scene.render.resolution_x, scene.render.resolution_y = LARGEUR, HAUTEUR
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"

scene.render.use_freestyle = True
scene.render.line_thickness = EPAISSEUR_TRAIT
traits = bpy.context.view_layer.freestyle_settings
traits.crease_angle = math.radians(125)
for ancien in list(traits.linesets):
    traits.linesets.remove(ancien)
lignes = traits.linesets.new("contour")
lignes.select_silhouette = True
lignes.select_border = True
lignes.select_crease = True
lignes.linestyle.color = (0.05, 0.04, 0.06)

os.makedirs(SORTIE, exist_ok=True)
eclairer("jour")
scene.camera = bpy.data.objects["camera_face"]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DOSSIER, "chambre-3d.blend"))

for vue, lumiere in RENDUS:
    eclairer(lumiere)
    scene.camera = bpy.data.objects[f"camera_{vue}"]
    scene.render.filepath = os.path.join(SORTIE, f"{vue}-{lumiere}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDU", vue, lumiere)
