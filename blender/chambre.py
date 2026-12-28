# Construit la chambre en 3D (blocage : volumes simples, couleurs unies),
# enregistre blender/chambre.blend et rend blender/rendus/chambre.png.
#
# Lancer :
#   /Applications/Blender.app/Contents/MacOS/Blender --background --python blender/chambre.py
#
# Unités : mètres. x = gauche/droite, y = profondeur (le mur du fond est en y = +2.25),
# z = hauteur. Chaque objet cliquable du site a sa collection (lit, ordinateur…).

import math
import os

import bpy
from mathutils import Vector

DOSSIER = os.path.dirname(os.path.abspath(__file__))

# ---------- remise à zéro ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- couleurs (provisoires) ----------
COULEURS = {
    "mur": (0.80, 0.84, 0.88),
    "sol": (0.72, 0.55, 0.40),
    "bois": (0.55, 0.38, 0.24),
    "bois_clair": (0.85, 0.72, 0.55),
    "drap": (0.93, 0.90, 0.84),
    "couverture": (0.25, 0.38, 0.62),
    "tapis": (0.86, 0.45, 0.33),
    "noir": (0.06, 0.06, 0.07),
    "ecran": (0.35, 0.60, 0.95),
    "metal": (0.55, 0.57, 0.60),
    "blanc": (0.95, 0.95, 0.95),
    "rideau": (0.95, 0.80, 0.45),
    "ciel": (0.60, 0.80, 1.00),
    "rouge": (0.80, 0.22, 0.20),
    "vert": (0.25, 0.55, 0.40),
    "jaune": (0.95, 0.75, 0.20),
    "porte": (0.90, 0.88, 0.82),
}


def matiere(nom, emission=0.0):
    cle = nom + ("_lum" if emission else "")
    if cle in bpy.data.materials:
        return bpy.data.materials[cle]
    m = bpy.data.materials.new(cle)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    r, g, b = COULEURS[nom]
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1)
    bsdf.inputs["Roughness"].default_value = 0.8
    if emission:
        bsdf.inputs["Emission Color"].default_value = (r, g, b, 1)
        bsdf.inputs["Emission Strength"].default_value = emission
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
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def boite(nom, centre, taille, couleur, coll, rot=(0, 0, 0), emission=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=centre, rotation=rot)
    o = bpy.context.active_object
    o.scale = taille
    return ranger(o, nom, coll, matiere(couleur, emission))


def cylindre(nom, centre, rayon, hauteur, couleur, coll, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=rayon, depth=hauteur, location=centre, rotation=rot, vertices=48
    )
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    return ranger(o, nom, coll, matiere(couleur))


def pieds(nom, cx, cy, lx, ly, h, couleur, coll, ep=0.05):
    for i, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        boite(f"{nom}_pied{i}", (cx + sx * (lx / 2 - ep), cy + sy * (ly / 2 - ep), h / 2),
              (ep, ep, h), couleur, coll)


# ---------- la pièce ----------
L, P, H = 5.2, 4.5, 2.7  # largeur, profondeur, hauteur
# Sol et murs dépassent vers la caméra et vers le haut pour remplir l'image.
HM, PM = 4.5, 12.0
boite("sol", (0, P / 2 - PM / 2, -0.05), (L, PM, 0.1), "sol", "decor")
boite("mur_fond", (0, P / 2 + 0.05, HM / 2), (L, 0.1, HM), "mur", "decor")
boite("mur_gauche", (-L / 2 - 0.05, P / 2 - PM / 2, HM / 2), (0.1, PM, HM), "mur", "decor")
boite("mur_droite", (L / 2 + 0.05, P / 2 - PM / 2, HM / 2), (0.1, PM, HM), "mur", "decor")

# tapis
bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=0.02, location=(0.3, -0.9, 0.01), vertices=64)
tapis = bpy.context.active_object
tapis.scale = (1.5, 0.8, 1)
ranger(tapis, "tapis", "decor", matiere("tapis"))

# ---------- porte (mur de gauche, vers le salon) ----------
boite("porte_cadre", (-L / 2 + 0.02, 0.9, 1.05), (0.06, 1.0, 2.1), "bois", "porte")
boite("porte_battant", (-L / 2 + 0.05, 0.9, 1.02), (0.05, 0.86, 2.0), "porte", "porte")
cylindre("porte_poignee", (-L / 2 + 0.1, 0.55, 1.0), 0.03, 0.06, "metal", "porte",
         rot=(0, math.pi / 2, 0))

# ---------- étagère murale : livres et vinyles ----------
EY = P / 2 - 0.13
boite("etagere_planche", (-1.5, EY, 1.55), (1.5, 0.26, 0.04), "bois", "decor")
x = -2.15
for i, (ep, h, c) in enumerate([(0.07, 0.30, "rouge"), (0.05, 0.26, "vert"), (0.08, 0.32, "jaune"),
                                (0.05, 0.28, "couverture"), (0.06, 0.25, "blanc")]):
    boite(f"livre{i}", (x + ep / 2, EY, 1.57 + h / 2), (ep, 0.2, h), c, "livres")
    x += ep + 0.008
for i, cx in enumerate([-1.35, -0.98]):
    cylindre(f"vinyle{i}", (cx, EY + 0.06, 1.75), 0.17, 0.01, "noir", "vinyles",
             rot=(math.radians(80), 0, 0))
    cylindre(f"vinyle{i}_etiquette", (cx, EY + 0.052, 1.75), 0.055, 0.012,
             "rouge" if i == 0 else "jaune", "vinyles", rot=(math.radians(80), 0, 0))

# ---------- lit ----------
LX, LY = -1.45, -0.55
boite("lit_sommier", (LX, LY, 0.30), (2.05, 1.0, 0.12), "bois", "lit")
pieds("lit", LX, LY, 2.05, 1.0, 0.24, "bois", "lit")
boite("lit_matelas", (LX, LY, 0.46), (2.0, 0.95, 0.2), "drap", "lit")
boite("lit_couverture", (LX + 0.3, LY, 0.565), (1.4, 0.97, 0.03), "couverture", "lit")
boite("lit_oreiller", (LX - 0.75, LY, 0.61), (0.4, 0.65, 0.1), "blanc", "lit")
boite("lit_tete", (LX - 1.05, LY, 0.5), (0.06, 1.0, 1.0), "bois", "lit")

# ---------- chevet : tabouret rond, lampe, livre ----------
CX, CY = -1.6, -1.45
cylindre("chevet_plateau", (CX, CY, 0.42), 0.22, 0.03, "bois_clair", "chevet")
cylindre("chevet_pied", (CX, CY, 0.2), 0.025, 0.4, "metal", "chevet")
cylindre("chevet_base", (CX, CY, 0.01), 0.16, 0.02, "metal", "chevet")
cylindre("lampe_tige", (CX + 0.1, CY + 0.05, 0.62), 0.012, 0.38, "metal", "chevet")
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(CX + 0.1, CY + 0.05, 0.84))
bpy.ops.object.shade_smooth()
ranger(bpy.context.active_object, "lampe_boule", "chevet", matiere("jaune", emission=1.5))
boite("chevet_livre", (CX - 0.05, CY - 0.05, 0.455), (0.14, 0.2, 0.035), "rouge", "chevet",
      rot=(0, 0, math.radians(20)))

# ---------- bureau, ordinateur, chaise ----------
BX, BY = 0.1, 1.55
boite("bureau_plateau", (BX, BY, 0.74), (1.5, 0.7, 0.04), "bois_clair", "decor")
pieds("bureau", BX, BY, 1.5, 0.7, 0.72, "metal", "decor", ep=0.04)
boite("ecran", (BX, BY + 0.12, 1.12), (0.75, 0.03, 0.44), "noir", "ordinateur")
boite("ecran_image", (BX, BY + 0.103, 1.12), (0.70, 0.005, 0.39), "ecran", "ordinateur",
      emission=0.8)
boite("ecran_pied", (BX, BY + 0.14, 0.84), (0.05, 0.03, 0.16), "noir", "ordinateur")
boite("ecran_socle", (BX, BY + 0.12, 0.765), (0.26, 0.18, 0.012), "noir", "ordinateur")
boite("clavier", (BX - 0.05, BY - 0.15, 0.77), (0.42, 0.14, 0.018), "blanc", "ordinateur")
boite("souris", (BX + 0.32, BY - 0.15, 0.775), (0.06, 0.1, 0.03), "blanc", "ordinateur")

SX, SY = 1.0, 0.95
cylindre("chaise_assise", (SX, SY, 0.46), 0.24, 0.06, "noir", "decor")
boite("chaise_dossier", (SX + 0.05, SY - 0.24, 0.8), (0.42, 0.05, 0.5), "noir", "decor",
      rot=(math.radians(-6), 0, math.radians(15)))
cylindre("chaise_colonne", (SX, SY, 0.24), 0.03, 0.42, "metal", "decor")
for i in range(5):
    a = i * 2 * math.pi / 5
    boite(f"chaise_branche{i}", (SX + 0.14 * math.cos(a), SY + 0.14 * math.sin(a), 0.04),
          (0.3, 0.04, 0.03), "metal", "decor", rot=(0, 0, a))

# ---------- fenêtre et rideaux (mur du fond, à droite) ----------
FX, FZ, FL, FH = 1.55, 1.55, 1.5, 1.3
FY = P / 2 - 0.01
boite("fenetre_ciel", (FX, FY, FZ), (FL, 0.02, FH), "ciel", "fenetre", emission=1.0)
for nom, c, t in [
    ("haut", (FX, FY - 0.02, FZ + FH / 2), (FL + 0.1, 0.06, 0.06)),
    ("bas", (FX, FY - 0.04, FZ - FH / 2), (FL + 0.2, 0.12, 0.05)),
    ("gauche", (FX - FL / 2, FY - 0.02, FZ), (0.06, 0.06, FH)),
    ("droite", (FX + FL / 2, FY - 0.02, FZ), (0.06, 0.06, FH)),
    ("milieu", (FX, FY - 0.02, FZ), (0.04, 0.05, FH)),
]:
    boite(f"fenetre_{nom}", c, t, "blanc", "fenetre")
boite("tringle", (FX, FY - 0.1, FZ + FH / 2 + 0.12), (FL + 0.7, 0.025, 0.025), "metal", "fenetre")
for i, cx in enumerate([FX - FL / 2 - 0.15, FX + FL / 2 + 0.15]):
    boite(f"rideau{i}", (cx, FY - 0.1, FZ - 0.15), (0.36, 0.05, FH + 0.5), "rideau", "fenetre")

# ---------- table basse et jeu de cartes ----------
TX, TY = 1.75, -0.9
boite("table_plateau", (TX, TY, 0.40), (0.85, 0.6, 0.04), "bois", "decor")
pieds("table", TX, TY, 0.85, 0.6, 0.38, "bois", "decor", ep=0.035)
boite("cartes_paquet", (TX - 0.05, TY, 0.44), (0.09, 0.13, 0.035), "rouge", "cartes",
      rot=(0, 0, math.radians(25)))
for i in range(3):
    boite(f"carte{i}", (TX + 0.12 + i * 0.07, TY - 0.03 + i * 0.02, 0.423), (0.063, 0.088, 0.002),
          "blanc", "cartes", rot=(0, 0, math.radians(-15 + i * 18)))

# ---------- lumières ----------
monde = bpy.data.worlds.new("monde")
monde.use_nodes = True
monde.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.93, 1.0, 1)
monde.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
scene.world = monde

lum = bpy.data.lights.new("plafond", "AREA")
lum.energy = 45
lum.size = 3.0
o = bpy.data.objects.new("plafond", lum)
o.location = (0, -0.3, 2.65)
collection("lumieres").objects.link(o)

soleil = bpy.data.lights.new("soleil", "SUN")
soleil.energy = 1.2
o = bpy.data.objects.new("soleil", soleil)
o.rotation_euler = (math.radians(55), 0, math.radians(25))
collection("lumieres").objects.link(o)

# ---------- caméra : vue de trois quarts du dessus, comme le croquis ----------
cam = bpy.data.cameras.new("camera")
cam.lens = 34
camobj = bpy.data.objects.new("camera", cam)
camobj.location = (0.4, -6.2, 3.0)
cible = Vector((0.0, 0.4, 0.85))
camobj.rotation_euler = (cible - camobj.location).to_track_quat("-Z", "Y").to_euler()
collection("lumieres").objects.link(camobj)
scene.camera = camobj

# ---------- rendu ----------
for moteur in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
    try:
        scene.render.engine = moteur
        break
    except TypeError:
        continue
if scene.render.engine == "CYCLES":
    scene.cycles.samples = 64
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(DOSSIER, "rendus", "chambre.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DOSSIER, "chambre.blend"))
bpy.ops.render.render(write_still=True)
print("MOTEUR", scene.render.engine)
