#!/usr/bin/env python3
"""Diagnostic & side-by-side assembly preview generator for The Ghost Balloon (Iteration 3.0).

Generates:
1. 4-view orthographic + isometric diagnostic sheets for every component:
   - rope_riser_diagnostic.png (Option 1A: Dead-straight smooth Ø4.00mm riser)
   - rope_monolithic_diagnostic.png (Option 1A: 1-piece smooth straight rope)
   - rope_base_twisted_diagnostic.png (Option 1B: 3-strand helical twisted fallen rope base)
   - rope_riser_twisted_diagnostic.png (Option 1B: Dead-straight 3-strand twisted riser)
   - ghost_enlarged_hand_diagnostic.png (Universal sculpted solid-paw C-clip ghost)
   - rope_base_diagnostic.png & balloon_diagnostic.png
2. Full 3D studio assembly renders:
   - ghost_balloon_assembly_1a_smooth.png (Option 1A assembly)
   - ghost_balloon_assembly_1b_twisted.png (Option 1B assembly)
   - ghost_balloon_assembly.png (Side-by-side Option 1A vs Option 1B comparison sheet + close-up inset!)
"""

import os
import sys
import shutil
import subprocess
import tempfile
import math
from PIL import Image, ImageDraw

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import MeshPart

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/ghost_balloon"
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)


def render_component_views(stl_path, out_png, color_rgb=(0.90, 0.62, 0.30), title=None):
    temp_dir = os.path.join(PREVIEWS_DIR, "_tmp_views")
    os.makedirs(temp_dir, exist_ok=True)

    blender_script = f"""
import bpy
import mathutils
import math

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath={repr(stl_path)})
obj = bpy.context.selected_objects[0]

bbox_corners = [mathutils.Vector(corner) for corner in obj.bound_box]
min_x = min(c.x for c in bbox_corners); max_x = max(c.x for c in bbox_corners)
min_y = min(c.y for c in bbox_corners); max_y = max(c.y for c in bbox_corners)
min_z = min(c.z for c in bbox_corners); max_z = max(c.z for c in bbox_corners)

cx = (min_x + max_x) / 2.0
cy = (min_y + max_y) / 2.0
cz = (min_z + max_z) / 2.0

for v in obj.data.vertices:
    v.co.x -= cx
    v.co.y -= cy
    v.co.z -= cz
obj.data.update()

dx = max_x - min_x
dy = max_y - min_y
dz = max_z - min_z
diagonal = math.sqrt(dx*dx + dy*dy + dz*dz)
d = max(diagonal * 2.5, 60.0)

cam_data = bpy.data.cameras.new("Camera")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = diagonal * 1.28
cam_data.clip_start = 0.5
cam_data.clip_end = 2500.0
cam_obj = bpy.data.objects.new("Camera", object_data=cam_data)
bpy.context.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
shading = scene.display.shading
shading.light = 'STUDIO'
shading.color_type = 'SINGLE'
shading.single_color = {repr(color_rgb)}
shading.show_cavity = True
shading.cavity_type = 'BOTH'

scene.render.film_transparent = True
scene.render.resolution_x = 720
scene.render.resolution_y = 540

target = bpy.data.objects.new("Target", None)
bpy.context.collection.objects.link(target)
track = cam_obj.constraints.new(type='TRACK_TO')
track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

views = [
    ("iso", (d * 0.72, -d * 0.72, d * 0.55)),
    ("top", (0.001, 0.001, d)),
    ("front", (0, -d, 0)),
    ("right", (d, 0, 0)),
]

for name, loc in views:
    cam_obj.location = loc
    bpy.context.view_layer.update()
    scene.render.filepath = f"{temp_dir}/view_{{name}}.png"
    bpy.ops.render.render(write_still=True)
"""
    subprocess.run(
        ["blender", "--background", "--python-expr", blender_script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )

    iso = Image.open(os.path.join(temp_dir, "view_iso.png")).convert("RGBA")
    top = Image.open(os.path.join(temp_dir, "view_top.png")).convert("RGBA")
    front = Image.open(os.path.join(temp_dir, "view_front.png")).convert("RGBA")
    right = Image.open(os.path.join(temp_dir, "view_right.png")).convert("RGBA")

    w, h = iso.size
    sheet = Image.new("RGBA", (w * 2 + 30, h * 2 + 90), (255, 255, 255, 255))
    draw = ImageDraw.Draw(sheet)

    t_text = title or os.path.basename(stl_path)
    draw.text((20, 20), t_text, fill=(25, 25, 25))

    panels = [
        (iso, 10, 60, "Isometric View"),
        (top, w + 20, 60, "Top View (Bed Plane)"),
        (front, 10, h + 75, "Front View"),
        (right, w + 20, h + 75, "Right View"),
    ]
    for img, px, py, label in panels:
        bg = Image.new("RGBA", (w, h), (248, 249, 251, 255))
        bg.paste(img, (0, 0), img)
        sheet.paste(bg, (px, py))
        draw.rectangle([px, py, px + w, py + h], outline=(215, 218, 224), width=1)
        draw.text((px + 12, py + 12), label, fill=(70, 75, 85))

    sheet.convert("RGB").save(out_png)
    print(f"  Rendered diagnostic sheet: {out_png}")


def render_single_assembly(base_stl, riser_stl, raw_png, rope_rgba=(0.86, 0.62, 0.34, 1.0)):
    blender_script = f"""
import bpy
import math
import os

PROJECT_DIR = {repr(PROJECT_DIR)}
bpy.ops.wm.read_factory_settings(use_empty=True)

def imp(fname, name, rgba):
    p = fname if os.path.isabs(fname) else os.path.join(PROJECT_DIR, fname)
    bpy.ops.wm.stl_import(filepath=p)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.color = rgba
    return obj

base = imp({repr(base_stl)}, "Base", {repr(rope_rgba)})
riser = imp({repr(riser_stl)}, "Riser", {repr(rope_rgba)})
ghost = imp("ghost_enlarged_hand.stl", "Ghost", (0.95, 0.96, 0.98, 1.0))
balloon = imp("balloon.stl", "Balloon", (0.90, 0.16, 0.14, 1.0))

# Place ghost at Z_hand = 80.0mm rotated +15° around Z so adorable eyes look forward toward viewer
rot_rad = math.radians(15.0)
bx_rot = 25.10 * math.sin(rot_rad)
by_rot = -25.10 * math.cos(rot_rad)
ghost.rotation_euler = (0.0, 0.0, rot_rad)
ghost.location = (-bx_rot, -by_rot, 80.0 - 2.60)

# Place balloon on Z = 127.50mm riser shoulder
balloon.location = (-0.007, 0.520, 127.50 + 26.5818)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
shading = scene.display.shading
shading.light = 'STUDIO'
shading.color_type = 'OBJECT'
shading.show_cavity = True
shading.cavity_type = 'BOTH'

scene.render.film_transparent = True
scene.render.resolution_x = 950
scene.render.resolution_y = 1200

target = bpy.data.objects.new("Target", None)
bpy.context.collection.objects.link(target)
target.location = (-2.0, 4.0, 86.0)

cam_data = bpy.data.cameras.new("Camera")
cam_data.type = 'PERSP'
cam_data.lens = 42.0
cam_data.clip_start = 1.0
cam_data.clip_end = 2500.0
cam_obj = bpy.data.objects.new("Camera", object_data=cam_data)
bpy.context.collection.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

track = cam_obj.constraints.new(type='TRACK_TO')
track.target = target
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

cam_obj.location = (225.0, -145.0, 118.0)
bpy.context.view_layer.update()

scene.render.filepath = {repr(raw_png)}
bpy.ops.render.render(write_still=True)
"""
    subprocess.run(
        ["blender", "--background", "--python-expr", blender_script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    fg = Image.open(raw_png).convert("RGBA")
    bg = Image.new("RGBA", fg.size, (244, 246, 250, 255))
    bg.paste(fg, (0, 0), fg)
    bg.convert("RGB").save(raw_png)


def render_all():
    print("=== RENDERING ITERATION 3.3 DIAGNOSTIC & COMPARISON PREVIEWS ===")

    render_component_views(
        os.path.join(PROJECT_DIR, "rope_riser.stl"),
        os.path.join(PREVIEWS_DIR, "rope_riser_diagnostic.png"),
        color_rgb=(0.88, 0.64, 0.34),
        title="Option 1A - Rope Riser (Smooth Taut Straight Dia 4.00mm, Zero Crimp, Plugs into Existing Base)",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "rope_monolithic.stl"),
        os.path.join(PREVIEWS_DIR, "rope_monolithic_diagnostic.png"),
        color_rgb=(0.88, 0.64, 0.34),
        title="Option 1A - Rope Monolithic (1-Piece Continuous Smooth Floor Loops + Straight Riser)",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "rope_base_twisted.stl"),
        os.path.join(PREVIEWS_DIR, "rope_base_twisted_diagnostic.png"),
        color_rgb=(0.82, 0.56, 0.28),
        title="Option 1B - Rope Base Twisted (3-Strand Helical Fallen Rope, Flat Z=0 Cut, Hidden Socket)",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "rope_riser_twisted.stl"),
        os.path.join(PREVIEWS_DIR, "rope_riser_twisted_diagnostic.png"),
        color_rgb=(0.82, 0.56, 0.28),
        title="Option 1B - Rope Riser Twisted (Flat Z=0 + Breakaway Mouse-Ears & Pin Keel, Zero Middle Supports)",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "rope_monolithic_twisted.stl"),
        os.path.join(PREVIEWS_DIR, "rope_monolithic_twisted_diagnostic.png"),
        color_rgb=(0.82, 0.56, 0.28),
        title="Option 1B - Rope Monolithic Twisted (1-Piece Continuous 3-Strand Fallen Loops + Full 360° Straight Riser)",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "ghost_enlarged_hand.stl"),
        os.path.join(PREVIEWS_DIR, "ghost_enlarged_hand_diagnostic.png"),
        color_rgb=(0.88, 0.90, 0.96),
        title="Ghost (Active Pinch-Clamp Hand): 3.60x3.80mm Bore, 3.35mm Lip & 6.0mm Micro-Grip Cushions",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "rope_base.stl"),
        os.path.join(PREVIEWS_DIR, "rope_base_diagnostic.png"),
        color_rgb=(0.90, 0.62, 0.30),
        title="Existing Rope Base (Preserved Untouched - Smooth Fallen Loops, Hidden Socket at Z=30mm)",
    )
    render_component_views(
        os.path.join(PROJECT_DIR, "balloon.stl"),
        os.path.join(PREVIEWS_DIR, "balloon_diagnostic.png"),
        color_rgb=(0.90, 0.18, 0.16),
        title="Floating Balloon (6.70mm Nozzle Socket Depth for Direct Seating on Riser Pin)",
    )

    p_1a = os.path.join(PREVIEWS_DIR, "ghost_balloon_assembly_1a_smooth.png")
    p_1b = os.path.join(PREVIEWS_DIR, "ghost_balloon_assembly_1b_twisted.png")
    render_single_assembly("rope_base.stl", "rope_riser.stl", p_1a, rope_rgba=(0.88, 0.65, 0.36, 1.0))

    with tempfile.TemporaryDirectory() as tmpdir:
        doc = App.openDocument(os.path.join(PROJECT_DIR, "rope_riser_twisted.FCStd"))
        riser_asm_shape = doc.Objects[-1].Shape.copy()
        App.closeDocument(doc.Name)
        riser_asm_stl = os.path.join(tmpdir, "riser_1b_assembled.stl")
        MeshPart.meshFromShape(Shape=riser_asm_shape, LinearDeflection=0.04, AngularDeflection=0.10).write(
            riser_asm_stl
        )
        render_single_assembly("rope_base_twisted.stl", riser_asm_stl, p_1b, rope_rgba=(0.80, 0.54, 0.26, 1.0))

    img_1a = Image.open(p_1a).convert("RGB")
    img_1b = Image.open(p_1b).convert("RGB")
    w, h = img_1a.size
    comp = Image.new("RGB", (w * 2 + 30, h + 75), (255, 255, 255))
    draw = ImageDraw.Draw(comp)
    draw.text((20, 18), "The Ghost Balloon (Iteration 3.3) - Side-by-Side Comparison: Option 1A (Smooth Taut) vs Option 1B (3-Strand Twisted Rope)", fill=(25, 25, 25))
    comp.paste(img_1a, (10, 55))
    comp.paste(img_1b, (w + 20, 55))
    draw.rectangle([10, 55, 10 + w, 55 + h], outline=(210, 214, 220), width=1)
    draw.rectangle([w + 20, 55, w * 2 + 20, 55 + h], outline=(210, 214, 220), width=1)
    draw.text((24, 70), "Option 1A: Smooth Taut Riser (Uses Already-Printed Base)", fill=(50, 55, 65))
    draw.text((w + 34, 70), "Option 1B: 3-Strand Helical Twisted Base + Straight Riser", fill=(50, 55, 65))

    comp_path = os.path.join(PREVIEWS_DIR, "ghost_balloon_assembly.png")
    comp.save(comp_path)
    print(f"  Rendered side-by-side assembly comparison: {comp_path}")

    tmp_dir = os.path.join(PREVIEWS_DIR, "_tmp_views")
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)
    print("=== ALL PREVIEWS RENDERED SUCCESSFULLY ===")


if __name__ == "__main__":
    render_all()
