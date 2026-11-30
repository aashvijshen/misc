#!/usr/bin/env python3
"""OpenImageDenoise Cycles Exploded CAD Assembly Preview v4 (`baya_nest_lamp`)."""
import math
import os
import sys

import bmesh
import bpy

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/baya_nest_lamp"
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
sys.path.insert(0, PROJECT_DIR)
import render_baya_hero as h


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJECT_DIR, "model.blend"))
    scene = bpy.context.scene
    m_walnut = h.make_walnut_wood_pla_mat()
    m_woven = h.make_woven_nest_mat(glow_on=False)
    m_eye = h.make_pla_mat("CharcoalEyePLA", (0.032, 0.036, 0.044, 1.0), roughness=0.14, coat=0.55)
    mats = {
        "acacia_pebble_plinth": m_walnut,
        "baya_arch_bough": m_walnut,
        "baya_woven_nest": m_woven,
        "baya_nest_cap": m_woven,
        "baya_bird_body": h.make_pla_mat("SageBirdPLA", (0.42, 0.72, 0.54, 1.0), roughness=0.34, subsurf=0.14),
        "baya_bird_belly": h.make_pla_mat("CreamBellyPLA", (0.97, 0.94, 0.86, 1.0), roughness=0.40, subsurf=0.10),
        "baya_bird_beak": h.make_pla_mat("CoralBeakPLA", (0.761, 0.153, 0.102, 1.0), roughness=0.36),
        "baya_bird_eye_l": m_eye,
        "baya_bird_eye_r": m_eye,
        "baya_custom_plaque": h.make_plaque_mat(),
    }
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name in mats:
            ob.data.materials.clear()
            ob.data.materials.append(mats[ob.name])
            for p in ob.data.polygons:
                p.use_smooth = True

    m_acacia = h.make_acacia_wood_mat()
    m_brass = h.make_brass_mat()
    m_steel = h.make_pla_mat("ChromeSteel", (0.85, 0.87, 0.90, 1.0), roughness=0.14, metallic=0.98)
    m_tea = h.make_pla_mat("LEDTealight", (1.0, 0.82, 0.42, 1.0), roughness=0.28)

    acacia_ob = h.add_cylinder_mesh("StudioAcaciaCoaster", (6.0, 0.0, 42.0), 50.0, 10.0, m_acacia)
    bev = acacia_ob.modifiers.new("AcaciaChamfer", "BEVEL")
    bev.width = 1.2
    bev.segments = 3
    bpy.context.view_layer.objects.active = acacia_ob
    bpy.ops.object.modifier_apply(modifier=bev.name)

    bpy.data.objects["acacia_pebble_plinth"].location = (0.0, 0.0, 0.0)
    for idx, (bx, by) in enumerate([(-32.0, 0.0), (-19.5, 21.5), (-19.5, -21.5)]):
        bm_s = bmesh.new()
        bmesh.ops.create_uvsphere(bm_s, u_segments=20, v_segments=14, radius=8.0)
        m_s = bpy.data.meshes.new(f"SB_{idx}")
        bm_s.to_mesh(m_s)
        bm_s.free()
        sb = bpy.data.objects.new(f"SteelBall_{idx}", m_s)
        sb.location = (bx, by, 24.0)
        bpy.context.collection.objects.link(sb)
        sb.data.materials.append(m_steel)

    h.add_cylinder_mesh("BrassBaseBolt", (-52.0, 0.0, -14.0), 2.0, 20.0, m_brass)
    bpy.data.objects["baya_arch_bough"].location = (-28.0, 0.0, 24.0)
    bpy.data.objects["baya_bird_body"].location = (-8.0, -34.0, 46.0)
    bpy.data.objects["baya_bird_belly"].location = (6.0, -48.0, 46.0)
    bpy.data.objects["baya_bird_beak"].location = (8.0, -52.0, 46.0)
    if "baya_bird_eye_l" in bpy.data.objects:
        bpy.data.objects["baya_bird_eye_l"].location = (10.0, -46.0, 46.0)
    if "baya_bird_eye_r" in bpy.data.objects:
        bpy.data.objects["baya_bird_eye_r"].location = (-24.0, -42.0, 46.0)
    if "baya_custom_plaque" in bpy.data.objects:
        bpy.data.objects["baya_custom_plaque"].location = (-6.0, -34.0, -26.0)
    bpy.data.objects["baya_woven_nest"].location = (22.0, 0.0, -8.0)
    h.add_cylinder_mesh("TealightProxy", (28.0, 0.0, 158.0), 18.5, 28.0, m_tea)
    bpy.data.objects["baya_nest_cap"].location = (22.0, 0.0, 48.0)
    h.add_cylinder_mesh("BrassHangRod", (28.0, 0.0, 232.0), 2.1, 29.0, m_brass)

    h.configure_cycles(scene, 1100, 1100, samples=48)
    h.clear_lights()
    world = bpy.data.worlds.new("ExpW")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.86, 0.84, 0.80, 1.0)
    bg.inputs[1].default_value = 0.80
    h.add_area_light("EK", (-280.0, -260.0, 320.0), (-15.0, 0.0, 120.0), 88000.0, (1.0, 0.96, 0.90), size=240.0)
    h.add_area_light("EF", (300.0, -180.0, 220.0), (-15.0, 0.0, 120.0), 26000.0, (0.88, 0.94, 1.0), size=320.0)

    tgt = bpy.data.objects.new("ExpT", None)
    bpy.context.collection.objects.link(tgt)
    tgt.location = (-10.0, -4.0, 120.0)
    cd = bpy.data.cameras.new("ExpCam")
    cd.lens = 46.0
    cam = bpy.data.objects.new("ExpCam", cd)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    tc = cam.constraints.new(type="TRACK_TO")
    tc.target = tgt
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    cam.location = (118.0, -480.0, 175.0)
    bpy.context.view_layer.update()
    out_p = os.path.join(PREVIEWS_DIR, "exploded_cad_render.png")
    scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"EXPLODED_DONE: {out_p}")


if __name__ == "__main__":
    main()
