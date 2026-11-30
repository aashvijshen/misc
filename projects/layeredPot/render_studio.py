#!/usr/bin/env python3
"""Studio & Cross-Section Cutaway Renderer for 'layeredPot' using FreeCAD + Headless Blender.

Generates:
  1. previews/studio_2tier_and_3tier.png : Side-by-side glazed cream 2-tier & cream+terracotta 3-tier
  2. previews/cutaway_cross_section.png  : True OpenCASCADE CAD cross-section of 3-tier assembly
                                           showing internal 45° seat, drain holes, central drip spout,
                                           and 989 mL water reservoir.
"""

import os
import subprocess
import sys
import tempfile

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Mesh
import Part

from design import PARAMS, PROJECT_DIR, seat_step_offset

PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")


def export_sectioned_stls(tmp_dir):
    """Uses OpenCASCADE exact B-Rep boolean cut to slice the front half (Y < 0) cleanly."""
    cutter = Part.makeBox(400.0, 200.0, 400.0, App.Vector(-200.0, -200.0, -50.0))
    for name in ["reservoir_base", "middle_tier", "planter_bowl"]:
        doc = App.openDocument(os.path.join(PROJECT_DIR, f"{name}.FCStd"))
        sh = doc.Objects[0].Shape.copy()
        App.closeDocument(doc.Name)
        sliced = sh.cut(cutter)
        m = Mesh.Mesh()
        m.addFacets(sliced.tessellate(0.03))
        m.write(os.path.join(tmp_dir, f"{name}_half.stl"))


BLENDER_STUDIO_SCRIPT = r"""
import bpy
import math
import os

project_dir = os.environ["LAYERED_POT_DIR"]
tmp_dir = os.environ["LAYERED_POT_TMP"]
previews_dir = os.path.join(project_dir, "previews")
os.makedirs(previews_dir, exist_ok=True)

Z_MID_3T = float(os.environ["Z_MID_3T"])
Z_BOWL_3T = float(os.environ["Z_BOWL_3T"])
Z_BOWL_2T = float(os.environ["Z_BOWL_2T"])

def reset_scene(res_x=1600, res_y=1100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
    vt_items = [e.identifier for e in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in vt_items else 'Standard'
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("WorkshopWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        # Warm moody ceramic studio backdrop matching @aaron.ceramics workshop
        bg.inputs[0].default_value = (0.13, 0.125, 0.12, 1.0)
        bg.inputs[1].default_value = 0.55
    return scene

def make_mat(name, rgba, roughness=0.22, spec=0.55):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat

def import_stl(filepath, obj_name, loc, mat, smooth=True):
    bpy.ops.wm.stl_import(filepath=filepath)
    obj = bpy.context.selected_objects[0]
    obj.name = obj_name
    obj.location = loc
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if smooth:
        bpy.ops.object.shade_smooth()
    return obj

def setup_lights_and_table():
    # Warm natural plywood workbench surface
    bpy.ops.mesh.primitive_plane_add(size=2400.0, location=(0, 0, 0))
    table = bpy.context.active_object
    table.name = "Workbench"
    table.data.materials.append(make_mat("Plywood", (0.36, 0.27, 0.18, 1.0), roughness=0.68, spec=0.20))

    lights = [
        ("KeySun", (52, 22, 35), 2.1, (1.0, 0.96, 0.90)),
        ("FillSun", (60, -35, -35), 0.75, (0.90, 0.94, 1.0)),
        ("RimSun", (-55, 50, 145), 1.35, (1.0, 0.95, 0.88)),
    ]
    for name, rot_deg, energy, col in lights:
        ld = bpy.data.lights.new(name=name, type='SUN')
        ld.energy = energy
        ld.color = col
        lo = bpy.data.objects.new(name=name, object_data=ld)
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        bpy.context.collection.objects.link(lo)

# ==============================================================================
# RENDER 1: Side-by-Side 2-Tier & 3-Tier Ceramic Studio Comparison
# ==============================================================================
scene = reset_scene(1600, 1050)
setup_lights_and_table()

mat_cream_base = make_mat("GlazedCream", (0.72, 0.68, 0.52, 1.0), roughness=0.16, spec=0.72)
mat_cream_bowl = make_mat("GlazedSand", (0.64, 0.58, 0.43, 1.0), roughness=0.18, spec=0.68)
mat_terracotta = make_mat("RawTerracotta", (0.48, 0.20, 0.12, 1.0), roughness=0.62, spec=0.28)

import_stl(os.path.join(project_dir, "reservoir_base.stl"), "Base_2T", (-118.0, 0.0, 0.0), mat_cream_base)
import_stl(os.path.join(project_dir, "planter_bowl.stl"), "Bowl_2T", (-118.0, 0.0, Z_BOWL_2T), mat_cream_bowl)

import_stl(os.path.join(project_dir, "reservoir_base.stl"), "Base_3T", (118.0, 0.0, 0.0), mat_cream_base)
import_stl(os.path.join(project_dir, "middle_tier.stl"), "Mid_3T", (118.0, 0.0, Z_MID_3T), mat_terracotta)
import_stl(os.path.join(project_dir, "planter_bowl.stl"), "Bowl_3T", (118.0, 0.0, Z_BOWL_3T), mat_cream_bowl)

target = bpy.data.objects.new("CamTarget", None)
bpy.context.collection.objects.link(target)
target.location = (0.0, 0.0, 98.0)

cam_data = bpy.data.cameras.new("StudioCam")
cam_data.lens = 58.0
cam_obj = bpy.data.objects.new("StudioCam", object_data=cam_data)
cam_obj.location = (0.0, -960.0, 175.0)
bpy.context.collection.objects.link(cam_obj)
scene.camera = cam_obj

trk = cam_obj.constraints.new(type='TRACK_TO')
trk.target = target
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

scene.render.filepath = os.path.join(previews_dir, "studio_2tier_and_3tier.png")
bpy.ops.render.render(write_still=True)

# ==============================================================================
# RENDER 2: OpenCASCADE B-Rep Cutaway Cross-Section of 3-Tier Assembly
# ==============================================================================
scene = reset_scene(1300, 1300)
setup_lights_and_table()

mat_cream_base2 = make_mat("GlazedCream2", (0.72, 0.68, 0.52, 1.0), roughness=0.22, spec=0.55)
mat_cream_bowl2 = make_mat("GlazedSand2", (0.64, 0.58, 0.43, 1.0), roughness=0.24, spec=0.55)
mat_terracotta2 = make_mat("RawTerracotta2", (0.48, 0.20, 0.12, 1.0), roughness=0.60, spec=0.28)

import_stl(os.path.join(tmp_dir, "reservoir_base_half.stl"), "Cut_Base", (0.0, 0.0, 0.0), mat_cream_base2, smooth=False)
import_stl(os.path.join(tmp_dir, "middle_tier_half.stl"), "Cut_Mid", (0.0, 0.0, Z_MID_3T), mat_terracotta2, smooth=False)
import_stl(os.path.join(tmp_dir, "planter_bowl_half.stl"), "Cut_Bowl", (0.0, 0.0, Z_BOWL_3T), mat_cream_bowl2, smooth=False)

target2 = bpy.data.objects.new("CutTarget", None)
bpy.context.collection.objects.link(target2)
target2.location = (0.0, 15.0, 104.0)

cam_data2 = bpy.data.cameras.new("CutCam")
cam_data2.lens = 62.0
cam_obj2 = bpy.data.objects.new("CutCam", object_data=cam_data2)
cam_obj2.location = (55.0, -560.0, 165.0)
bpy.context.collection.objects.link(cam_obj2)
scene.camera = cam_obj2

trk2 = cam_obj2.constraints.new(type='TRACK_TO')
trk2.target = target2
trk2.track_axis = 'TRACK_NEGATIVE_Z'
trk2.up_axis = 'UP_Y'

scene.render.filepath = os.path.join(previews_dir, "cutaway_cross_section.png")
bpy.ops.render.render(write_still=True)
"""


def main():
    z_mid = seat_step_offset(PARAMS["base_total_h"])
    z_bowl = z_mid + seat_step_offset(PARAMS["mid_total_h"])

    with tempfile.TemporaryDirectory() as tmp_dir:
        export_sectioned_stls(tmp_dir)
        env = os.environ.copy()
        env["LAYERED_POT_DIR"] = PROJECT_DIR
        env["LAYERED_POT_TMP"] = tmp_dir
        env["Z_MID_3T"] = f"{z_mid:.4f}"
        env["Z_BOWL_3T"] = f"{z_bowl:.4f}"
        env["Z_BOWL_2T"] = f"{z_mid:.4f}"
        res = subprocess.run(
            ["blender", "--background", "--python-expr", BLENDER_STUDIO_SCRIPT],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if res.returncode != 0:
            print("Blender error:", res.stderr)
            sys.exit(1)

    print("Generated studio & cutaway renders:")
    print("  ->", os.path.join(PREVIEWS_DIR, "studio_2tier_and_3tier.png"))
    print("  ->", os.path.join(PREVIEWS_DIR, "cutaway_cross_section.png"))


if __name__ == "__main__":
    main()
