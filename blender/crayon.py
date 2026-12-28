# Rend une pièce au trait, façon croquis : pas de couleurs, pas de murs,
# lignes tremblées, meubles un peu de travers.
# Ne modifie pas le fichier .blend : tout se passe en mémoire.
#
# Lancer :
#   /Applications/Blender.app/Contents/MacOS/Blender --background blender/chambre.blend \
#       --python blender/crayon.py
#
# Réglages en tête de fichier.

import math
import os
import random
import re

import bpy
from mathutils import Matrix, Vector

GRAINE = 7          # changer ce nombre donne un autre « coup de main »
DE_TRAVERS = 4.0    # degrés : de combien les meubles penchent au maximum
TREMBLEMENT = 1.8   # amplitude du tremblé du trait, en pixels
FOCALE = 15        # millimètres : plus c'est petit, plus la perspective est exagérée
EPAISSEUR = 1.5     # épaisseur du trait, en pixels

random.seed(GRAINE)
scene = bpy.context.scene
nom_piece = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
DOSSIER = os.path.dirname(os.path.abspath(__file__))

# ---------- tout en blanc, sans ombres ----------
blanc = bpy.data.materials.new("papier")
blanc.use_nodes = True
noeuds = blanc.node_tree.nodes
noeuds.clear()
emission = noeuds.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = (1, 1, 1, 1)
sortie = noeuds.new("ShaderNodeOutputMaterial")
blanc.node_tree.links.new(emission.outputs["Emission"], sortie.inputs["Surface"])

for o in scene.objects:
    if o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(blanc)
    elif o.type == "LIGHT":
        o.hide_render = True
    # Le croquis ne montre ni murs ni sol : seulement les objets.
    if o.name.startswith(("mur_", "sol")):
        o.hide_render = True

scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

# ---------- perspective exagérée, meubles un peu désaccordés ----------
# Pour chaque groupe : taille (x, y, z), penché (de combien le haut part de côté,
# en x et en y), et rotation en degrés autour de la verticale.
# Les objets posés sur un meuble bougent avec lui.
GROUPES = {
    "bureau": ["bureau", "ecran", "clavier", "souris"],
    "table": ["table", "cartes", "carte"],
    "etagere": ["etagere", "livre", "vinyle"],
    "lit": ["lit"],
    "chevet": ["chevet", "lampe"],
    "chaise": ["chaise"],
    "fenetre": ["fenetre", "tringle", "rideau"],
    "porte": ["porte"],
    "tapis": ["tapis"],
}
AU_MUR = {"etagere", "fenetre", "porte"}  # grandissent depuis leur centre, pas depuis le sol

DEFORMATIONS = {
    #            taille (x, y, z)   penché (x, y)   tourne
    # Tailles normales : seule l'orientation de chaque meuble diffère un peu,
    # pour que leurs lignes de fuite ne s'accordent pas, comme dans un croquis.
    "lit":     ((1, 1, 1),         (0.0, 0.0),     -7),
    "chevet":  ((1, 1, 1),         (0.0, 0.0),      0),
    "bureau":  ((1, 1, 1),         (0.0, 0.0),      9),
    "chaise":  ((1, 1, 1),         (0.0, 0.0),     25),
    "table":   ((1, 1, 1),         (0.0, 0.0),    -14),
    "tapis":   ((1, 1, 1),         (0.0, 0.0),     12),
}
# Objets à grossir sur leur meuble (aucun : tailles normales).
DETAILS = {}


def prefixe(nom):
    return re.match(r"[a-z]+", nom).group(0)


def objets_de(prefixes):
    return [o for o in scene.objects if o.type == "MESH" and prefixe(o.name) in prefixes]


def boite_englobante(objets):
    pts = [o.matrix_world @ Vector(c) for o in objets for c in o.bound_box]
    mini = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    maxi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mini, maxi


def appliquer(objets, pivot, m):
    t = Matrix.Translation(pivot) @ m @ Matrix.Translation(-pivot)
    for o in objets:
        o.matrix_world = t @ o.matrix_world
    bpy.context.view_layer.update()


for nom, facteur in DETAILS.items():
    objets = objets_de([nom])
    if objets:
        mini, maxi = boite_englobante(objets)
        pivot = Vector(((mini.x + maxi.x) / 2, (mini.y + maxi.y) / 2, mini.z))
        appliquer(objets, pivot, Matrix.Scale(facteur, 4))

for groupe, prefixes in GROUPES.items():
    objets = objets_de(prefixes)
    if not objets:
        continue
    (tx, ty, tz), (px, py), tourne = DEFORMATIONS.get(groupe, ((1, 1, 1), (0, 0), 0))
    mini, maxi = boite_englobante(objets)
    pivot = (mini + maxi) / 2
    if groupe not in AU_MUR:
        pivot.z = mini.z
    taille = Matrix.Diagonal((tx, ty, tz, 1))
    penche = Matrix.Identity(4)
    penche[0][2] = px
    penche[1][2] = py
    a = math.radians(DE_TRAVERS)
    hasard = Matrix.Identity(4)
    if groupe not in AU_MUR:
        hasard = Matrix.Rotation(random.uniform(-a, a), 4, "Y") @ Matrix.Rotation(
            random.uniform(-a, a), 4, "X"
        )
    rot = Matrix.Rotation(math.radians(tourne), 4, "Z")
    appliquer(objets, pivot, rot @ hasard @ penche @ taille)

# Caméra : très grand angle, près et en plongée. C'est elle qui exagère la
# perspective : ce qui est proche gonfle, le fond fuit vite.
cam = scene.camera
cam.data.lens = FOCALE
cam.location = (0.2, -3.3, 3.4)
cible = Vector((0.0, 0.7, 0.6))
cam.rotation_euler = (cible - cam.location).to_track_quat("-Z", "Y").to_euler()

# ---------- le trait (Freestyle) ----------
scene.render.use_freestyle = True
scene.render.line_thickness_mode = "ABSOLUTE"
scene.render.line_thickness = 1.0
couche = bpy.context.view_layer
couche.use_freestyle = True
reglages = couche.freestyle_settings
reglages.crease_angle = math.radians(120)
for ls in list(reglages.linesets):
    reglages.linesets.remove(ls)
traits = reglages.linesets.new("traits")
traits.select_silhouette = True
traits.select_border = True
traits.select_crease = True
traits.select_contour = True
traits.select_external_contour = True

style = traits.linestyle
style.color = (0.08, 0.08, 0.1)
style.thickness = EPAISSEUR
# Le trait dépasse un peu aux coins et tremble, comme au crayon.
depasse = style.geometry_modifiers.new("depasse", "BACKBONE_STRETCHER")
depasse.backbone_length = 4
tremble = style.geometry_modifiers.new("tremble", "PERLIN_NOISE_1D")
tremble.amplitude = TREMBLEMENT
tremble.frequency = 12
tremble.octaves = 3
tremble.seed = GRAINE
ondule = style.geometry_modifiers.new("ondule", "SINUS_DISPLACEMENT")
ondule.amplitude = TREMBLEMENT * 0.6
ondule.wavelength = 180
# Trait plus fin aux extrémités.
fin = style.thickness_modifiers.new("fin", "ALONG_STROKE")
fin.value_min = EPAISSEUR * 0.6
fin.value_max = EPAISSEUR

# ---------- rendu ----------
scene.view_settings.view_transform = "Standard"
scene.render.film_transparent = False
scene.render.filepath = os.path.join(DOSSIER, "rendus", f"{nom_piece}-crayon.png")
bpy.ops.render.render(write_still=True)

# Garde aussi la scène au trait dans son propre fichier, pour l'ouvrir dans Blender.
bpy.ops.wm.save_as_mainfile(
    filepath=os.path.join(DOSSIER, f"{nom_piece}-crayon.blend"), copy=True
)
