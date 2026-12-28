# Reconstruit la chambre dessinée dans Blender, façon décor en carton :
# chaque objet du PSD devient un plan découpé, placé à sa propre profondeur.
# Vue de face, l'image est identique au dessin ; dès que la caméra bouge,
# les objets glissent les uns devant les autres (parallaxe).
#
# Lancer (après outils/psd_vers_scene.py, qui fournit les images) :
#   /Applications/Blender.app/Contents/MacOS/Blender --background --python blender/chambre_dessin.py
#
# Produit blender/chambre-dessin.blend et deux rendus dans blender/rendus/.

import json
import math
import os

import bpy
from mathutils import Vector

PIECE = "chambre"
DOSSIER = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(DOSSIER)
IMAGES = os.path.join(RACINE, "src", "assets", "scene", PIECE)

ECHELLE = 0.001        # 1 pixel du dessin = 1 mm : la page fait 2,36 m de large
DISTANCE = 5.0         # distance de la caméra à l'avant de la scène, en mètres
PROFONDEUR = 3.0       # profondeur de la pièce : le fond est à cette distance derrière
# Objets accrochés au mur : collés au fond quel que soit leur place dans le dessin.
AU_MUR = {"fenetre"}
MARGE_FOND = 1.8       # le fond est 1,8 fois plus grand que la page
# Animation : la caméra se balance de gauche à droite en regardant la pièce.
IMAGES_PAR_SECONDE = 24
DUREE = 6              # secondes ; l'animation boucle
BALANCEMENT = 0.9      # mètres, de chaque côté
AVANCEE = 0.6          # mètres : la caméra s'approche un peu à mi-parcours

with open(os.path.join(RACINE, "src", "scene", f"{PIECE}.calques.json")) as f:
    scene_dessin = json.load(f)
L, H = scene_dessin["largeur"], scene_dessin["hauteur"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def matiere(nom, chemin, marge=1.0):
    """Image affichée telle quelle (sans ombre ni lumière), avec sa transparence."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    n, liens = m.node_tree.nodes, m.node_tree.links
    n.clear()
    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(chemin)
    tex.extension = "CLIP"
    if marge != 1.0:
        # Plan plus grand que l'image : on répète le papier en miroir autour.
        tex.extension = "MIRROR"
        coord = n.new("ShaderNodeTexCoord")
        place = n.new("ShaderNodeMapping")
        place.inputs["Scale"].default_value = (marge, marge, 1)
        place.inputs["Location"].default_value = ((1 - marge) / 2, (1 - marge) / 2, 0)
        liens.new(coord.outputs["UV"], place.inputs["Vector"])
        liens.new(place.outputs["Vector"], tex.inputs["Vector"])
    emission = n.new("ShaderNodeEmission")
    transparent = n.new("ShaderNodeBsdfTransparent")
    melange = n.new("ShaderNodeMixShader")
    sortie = n.new("ShaderNodeOutputMaterial")
    liens.new(tex.outputs["Color"], emission.inputs["Color"])
    liens.new(tex.outputs["Alpha"], melange.inputs["Fac"])
    liens.new(transparent.outputs["BSDF"], melange.inputs[1])
    liens.new(emission.outputs["Emission"], melange.inputs[2])
    liens.new(melange.outputs["Shader"], sortie.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


def plan(nom, x, y, l, h, profondeur, chemin, marge=1.0):
    """Pose un plan pour le rectangle (x, y, l, h) du dessin, à la profondeur donnée.
    Plus un plan est loin, plus il est agrandi, pour garder sa taille à l'image."""
    k = (DISTANCE + profondeur) / DISTANCE
    cx = (x + l / 2 - L / 2) * ECHELLE * k
    cz = (H / 2 - (y + h / 2)) * ECHELLE * k
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, profondeur, cz),
                                     rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.name = nom
    o.scale = (l * ECHELLE * k * marge, h * ECHELLE * k * marge, 1)
    o.data.materials.append(matiere(nom, chemin, marge))
    return o


def se_touchent(a, b):
    return not (a["x"] + a["l"] <= b["x"] or b["x"] + b["l"] <= a["x"]
                or a["y"] + a["h"] <= b["y"] or b["y"] + b["h"] <= a["y"])


# ---------- profondeurs ----------
# Règle de dessin : plus le pied d'un objet est bas dans l'image, plus il est proche.
# Et un calque posé au-dessus d'un autre dans le PSD doit rester devant lui.
calques = scene_dessin["calques"]
for i, c in enumerate(calques):
    bas = (c["y"] + c["h"]) / H
    p = PROFONDEUR - 0.05 if c["id"] in AU_MUR else (1 - bas) * PROFONDEUR
    for avant in calques[:i]:
        if se_touchent(c, avant):
            p = min(p, avant["profondeur"] - 0.05)
    c["profondeur"] = max(p, 0.0)

# ---------- les plans ----------
# Le fond dépasse de la page pour que la caméra puisse bouger sans en voir le bord.
plan("fond", 0, 0, L, H, PROFONDEUR, os.path.join(IMAGES, "fond.jpg"), marge=MARGE_FOND)
for c in calques:
    plan(c["id"], c["x"], c["y"], c["l"], c["h"], c["profondeur"],
         os.path.join(IMAGES, f"{c['id']}.png"))
    print(f"{c['id']:12} profondeur {c['profondeur']:.2f} m")

# ---------- caméra ----------
cam = bpy.data.cameras.new("camera")
cam.sensor_width = 36
cam.lens = 36 * DISTANCE / (L * ECHELLE)  # la page remplit exactement l'image
camobj = bpy.data.objects.new("camera", cam)
camobj.location = (0, -DISTANCE, 0)
camobj.rotation_euler = (math.radians(90), 0, 0)
scene.collection.objects.link(camobj)
scene.camera = camobj

monde = bpy.data.worlds.new("monde")
scene.world = monde

# ---------- rendu ----------
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = L // 2
scene.render.resolution_y = H // 2
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"

chemin_blend = os.path.join(DOSSIER, f"{PIECE}-dessin.blend")
bpy.ops.wm.save_as_mainfile(filepath=chemin_blend)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()

# 1. De face : doit être identique au dessin.
scene.render.filepath = os.path.join(DOSSIER, "rendus", f"{PIECE}-dessin-face.png")
bpy.ops.render.render(write_still=True)

# 2. Caméra décalée : montre la profondeur. (Le fichier .blend garde la vue de face.)
camobj.location = (1.1, -DISTANCE, 0.5)
cible = Vector((0, PROFONDEUR / 2, 0))
camobj.rotation_euler = (cible - camobj.location).to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = os.path.join(DOSSIER, "rendus", f"{PIECE}-dessin-cote.png")
bpy.ops.render.render(write_still=True)

# ---------- animation : balancement en boucle ----------
total = IMAGES_PAR_SECONDE * DUREE
scene.frame_start, scene.frame_end = 1, total
scene.render.fps = IMAGES_PAR_SECONDE
cible = Vector((0, PROFONDEUR * 0.45, 0))
for image in range(1, total + 1):
    t = 2 * math.pi * (image - 1) / total
    camobj.location = (
        BALANCEMENT * math.sin(t),
        -DISTANCE + AVANCEE * (1 - math.cos(t)) / 2,
        0.12 * math.sin(2 * t),
    )
    camobj.rotation_euler = (cible - camobj.location).to_track_quat("-Z", "Y").to_euler()
    camobj.keyframe_insert("location", frame=image)
    camobj.keyframe_insert("rotation_euler", frame=image)
scene.frame_set(1)
bpy.ops.wm.save_mainfile()  # le .blend contient l'animation : barre d'espace pour la lire

reglages = scene.render.image_settings
if hasattr(reglages, "media_type"):
    reglages.media_type = "VIDEO"
reglages.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.filepath = os.path.join(DOSSIER, "rendus", f"{PIECE}-dessin-camera.mp4")
bpy.ops.render.render(animation=True)
