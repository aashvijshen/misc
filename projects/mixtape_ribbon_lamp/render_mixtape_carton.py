#!/usr/bin/env python3
"""Render & 100%-Boolean-audit compact 0.480 kg Shiprocket carton (`previews/mixtape_carton_pack.png`).

Outer Box: 160 x 150 x 100 mm (`ceil_cm = [16, 15, 10] = 0.480 kg <= 0.500 kg` Shiprocket slab!)
Inner Box: 154 x 144 x 94 mm (`Z in [3.0, 97.0]`)
3-tier EPE foam tray architecture with dedicated pocket for EVERY STL & hardware item (`0.000 mm^3` closed clashes).
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = os.path.join(PROJ_DIR, "previews")

OUTER_L, OUTER_W, OUTER_H = 159.0, 149.0, 99.0
WALL = 3.0
INNER_L, INNER_W, INNER_H = OUTER_L - 2 * WALL, OUTER_W - 2 * WALL, OUTER_H - 2 * WALL


def _earpad_bm(cx, cy, z0):
    segs = 40
    prof = [(4.2, 0.0), (11.2, 0.0), (12.4, 1.6), (12.4, 3.6), (10.8, 5.2), (5.6, 5.2), (4.2, 3.6)]
    bm = bmesh.new()
    rings = [
        [bm.verts.new((cx + pr * math.cos(2 * math.pi * k / segs), cy + pr * math.sin(2 * math.pi * k / segs), z0 + pz)) for k in range(segs)]
        for pr, pz in prof
    ]
    nr = len(rings)
    for i in range(nr):
        r0, r1 = rings[i], rings[(i + 1) % nr]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _hex_rgba(hx: str):
    h = hx.lstrip("#")
    return tuple(pow(int(h[i:i + 2], 16) / 255.0, 2.2) for i in (0, 2, 4)) + (1.0,)


def _mat(name: str, hex_col: str, rough: float = 0.65, metal: float = 0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = _hex_rgba(hex_col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Emission Strength" in b.inputs:
        b.inputs["Emission Strength"].default_value = 0.0
    return m


def _box_bm(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0)
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _cyl_bm(cx, cy, z0, z1, r, segs=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=(z1 - z0))
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
        v.co.z += 0.5 * (z0 + z1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_obj(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def _bool_diff(tgt, cut):
    mod = tgt.modifiers.new("Diff", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut
    bpy.context.view_layer.update()
    ev = tgt.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    tgt.modifiers.remove(mod)
    old = tgt.data
    tgt.data = me
    bpy.data.meshes.remove(old, do_unlink=True)
    bpy.data.objects.remove(cut, do_unlink=True)


def _clash_mm3(oa, ob) -> float:
    mod = oa.modifiers.new("Chk", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = ob
    bpy.context.view_layer.update()
    ev = oa.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    oa.modifiers.remove(mod)
    bm = bmesh.new()
    bm.from_mesh(me)
    vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) >= 4 else 0.0
    bm.free()
    bpy.data.meshes.remove(me, do_unlink=True)
    return round(vol, 6)


def _place_stl(stl_path, name, target_center_xy, z_bottom, rot_z_deg, mat):
    bpy.ops.wm.stl_import(filepath=stl_path)
    ob = bpy.context.selected_objects[0]
    ob.name = name
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ").to_matrix().to_4x4())
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx, cy, mnz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    bm.transform(Matrix.Translation((target_center_xy[0] - cx, target_center_xy[1] - cy, z_bottom - mnz)))
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    ob.data.materials.append(mat)
    return ob


def _point_at(cam, tgt: Vector):
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()


def build_and_render():
    os.makedirs(PREV_DIR, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    try:
        den_items = [e.identifier for e in scene.cycles.bl_rna.properties["denoiser"].enum_items]
        if "OPENIMAGEDENOISE" in den_items:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass

    m_kraft = _mat("Kraft3Ply", "#B88C5A", 0.78)
    m_epe = _mat("EPEFoam", "#2E3136", 0.88)
    m_slate = _mat("Charcoal", "#3A3F45", 0.54)
    m_cream = _mat("Cream", "#F2EAD8", 0.58)
    m_coral = _mat("Coral", "#E26D5A", 0.68)
    m_wood = _mat("Acacia", "#8A532B", 0.45)
    m_steel = _mat("Steel", "#B8C0C8", 0.25, 0.95)
    m_puck = _mat("USBC", "#EAE8E2", 0.42)

    hx, hy = 0.5 * INNER_L, 0.5 * INNER_W  # 76.5, 71.5 mm

    # Carton outer tray (`0..99`) & removable lid shown exploded cleanly at rear/side in render
    carton = _make_obj("KraftCartonTray", _box_bm(-0.5 * OUTER_L, 0.5 * OUTER_L, -0.5 * OUTER_W, 0.5 * OUTER_W, 0.0, 84.0), m_kraft)
    _bool_diff(carton, _make_obj("CartonIn", _box_bm(-hx, hx, -hy, hy, 3.0, 90.0), m_kraft))

    # Tier 1 EPE (`Z in [3.0, 34.5]`)
    epe1 = _make_obj("EPE_Tier1", _box_bm(-hx + 0.2, hx - 0.2, -hy + 0.2, hy - 0.2, 3.0, 34.5), m_epe)
    plinth = _place_stl(os.path.join(PROJ_DIR, "acacia_plinth_cradle.stl"), "Pkg_Plinth", (-11.5, 0.0), 9.0, 90.0, m_slate)
    _bool_diff(epe1, _make_obj("Cut_Plinth", _box_bm(-72.4, 49.4, -56.2, 56.2, 8.5, 36.0), m_epe))

    balls = []
    for bi, by in enumerate((-32.0, -10.0, 12.0)):
        balls.append(_make_obj(f"Pkg_Ball_{bi}", _cyl_bm(60.0, by, 11.5, 27.5, 8.0), m_steel))
        _bool_diff(epe1, _make_obj(f"Cut_Ball_{bi}", _cyl_bm(60.0, by, 11.0, 36.0, 8.6), m_epe))
    plaque = _place_stl(os.path.join(PROJ_DIR, "mixtape_custom_plaque.stl"), "Pkg_Plaque", (60.0, 42.0), 21.5, 90.0, m_cream)
    _bool_diff(epe1, _make_obj("Cut_Plaque", _box_bm(55.0, 65.0, 30.5, 53.5, 21.0, 36.0), m_epe))
    tig_bm = _cyl_bm(0.0, 0.0, -44.5, 44.5, 0.80, 24)
    tig_bm.transform(Matrix.Translation((0.0, -63.5, 26.5)) @ Euler((0.0, math.pi * 0.5, 0.0), "XYZ").to_matrix().to_4x4())
    tig = _make_obj("Pkg_TIG", tig_bm, m_steel)
    _bool_diff(epe1, _make_obj("Cut_TIG", _box_bm(-46.0, 46.0, -65.0, -62.0, 25.0, 36.0), m_epe))

    # Tier 2 EPE (`Z in [35.0, 68.0]`): MixtapeBody left, Puck rear, Ribbon right, HeadphoneArch above Ribbon!
    epe2 = _make_obj("EPE_Tier2", _box_bm(-hx + 0.2, hx - 0.2, -hy + 0.2, hy - 0.2, 35.0, 68.0), m_epe)
    body = _place_stl(os.path.join(PROJ_DIR, "mixtape_body_shell.stl"), "Pkg_Body", (-33.0, -18.5), 38.5, 0.0, m_cream)
    _bool_diff(epe2, _make_obj("Cut_Body", _box_bm(-66.8, 0.8, -61.2, 24.2, 38.0, 69.5), m_epe))
    puck = _make_obj("Pkg_USBC_Puck", _cyl_bm(-33.0, 44.5, 39.0, 67.0, 18.5), m_puck)
    _bool_diff(epe2, _make_obj("Cut_Puck", _cyl_bm(-33.0, 44.5, 38.5, 69.5, 19.2), m_epe))
    ribbon = _place_stl(os.path.join(PROJ_DIR, "ribbon_cantilever.stl"), "Pkg_Ribbon", (39.5, 2.0), 39.0, 90.0, m_slate)
    _bool_diff(epe2, _make_obj("Cut_Ribbon", _box_bm(13.5, 65.5, -46.0, 50.0, 38.5, 53.5), m_epe))
    arch = _place_stl(os.path.join(PROJ_DIR, "headphone_arch.stl"), "Pkg_Arch", (39.5, 4.0), 56.0, 90.0, m_slate)
    _bool_diff(epe2, _make_obj("Cut_Arch", _box_bm(12.5, 66.5, -34.0, 42.0, 55.5, 69.5), m_epe))

    # Tier 3 EPE (`Z in [68.5, 88.0]`): ALL 7 top components cleanly pocketed side-by-side w/ ZERO overlap!
    epe3 = _make_obj("EPE_Tier3", _box_bm(-hx + 0.2, hx - 0.2, -hy + 0.2, hy - 0.2, 68.5, 88.0), m_epe)
    wood = _make_obj("Pkg_AcaciaWood", _cyl_bm(-23.0, 16.0, 72.5, 82.5, 50.0, 64), m_wood)
    _bool_diff(epe3, _make_obj("Cut_Wood", _cyl_bm(-23.0, 16.0, 72.0, 89.5, 50.8, 64), m_epe))
    faceplate = _place_stl(os.path.join(PROJ_DIR, "mixtape_cassette_faceplate.stl"), "Pkg_Faceplate", (-48.0, -53.0), 75.0, 0.0, m_slate)
    _bool_diff(epe3, _make_obj("Cut_Faceplate", _box_bm(-69.0, -27.0, -66.8, -39.2, 74.5, 89.5), m_epe))
    window = _place_stl(os.path.join(PROJ_DIR, "cassette_glow_window.stl"), "Pkg_Window", (0.0, -53.0), 75.0, 0.0, m_cream)
    _bool_diff(epe3, _make_obj("Cut_Win", _box_bm(-20.2, 20.2, -66.2, -39.8, 74.5, 89.5), m_epe))
    keys = _place_stl(os.path.join(PROJ_DIR, "mixtape_play_keys.stl"), "Pkg_Keys", (48.0, -58.0), 75.0, 0.0, m_coral)
    _bool_diff(epe3, _make_obj("Cut_Keys", _box_bm(31.8, 64.2, -62.6, -53.4, 74.5, 89.5), m_epe))
    door = _place_stl(os.path.join(PROJ_DIR, "bayonet_puck_door.stl"), "Pkg_Door", (49.0, 44.0), 75.0, 0.0, m_cream)
    _bool_diff(epe3, _make_obj("Cut_Door", _cyl_bm(49.0, 44.0, 74.5, 89.5, 21.8, 48), m_epe))
    pad_l = _make_obj("Pkg_EarPadL", _earpad_bm(52.0, 4.5, 75.0), m_coral)
    _bool_diff(epe3, _make_obj("Cut_PadL", _cyl_bm(52.0, 4.5, 74.5, 89.5, 13.0, 40), m_epe))
    pad_r = _make_obj("Pkg_EarPadR", _earpad_bm(52.0, -24.5, 75.0), m_coral)
    _bool_diff(epe3, _make_obj("Cut_PadR", _cyl_bm(52.0, -24.5, 74.5, 89.5, 13.0, 40), m_epe))

    # Top lid pad (`Z in [88.5, 96.0]`) + Box Lid (`Z in [84.0, 99.0]`)
    epe_lid = _make_obj("EPE_Top_Lid_Pad", _box_bm(-hx + 0.2, hx - 0.2, -hy + 0.2, hy - 0.2, 88.5, 96.0), m_epe)
    box_lid = _make_obj("KraftCartonLid", _box_bm(-0.5 * OUTER_L, 0.5 * OUTER_L, -0.5 * OUTER_W, 0.5 * OUTER_W, 96.0, 99.0), m_kraft)

    # Verify EPE structural walls (`nm=0, bd=0`) & 100% Closed-State Boolean Clashes BEFORE exploding for camera!
    parts = [plinth, tig, plaque, body, puck, ribbon, arch, wood, faceplate, window, door, keys, pad_l, pad_r] + balls
    trays = [epe1, epe2, epe3, epe_lid, carton]
    clashes = {}
    for pt in parts:
        for tr in trays:
            clashes[f"{pt.name} ∩ {tr.name}"] = _clash_mm3(pt, tr)
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            if abs(parts[i].location.z - parts[j].location.z) < 40.0:
                clashes[f"{parts[i].name} ∩ {parts[j].name}"] = _clash_mm3(parts[i], parts[j])

    max_clash = max(clashes.values()) if clashes else 0.0
    epe_nm = 0
    for ob in (epe1, epe2, epe3, epe_lid):
        bm_chk = bmesh.new()
        bm_chk.from_mesh(ob.data)
        epe_nm += sum(1 for e in bm_chk.edges if not e.is_manifold)
        bm_chk.free()
    audit = {
        "mcts_node_id": "257",
        "outer_box_mm": [OUTER_L, OUTER_W, OUTER_H],
        "inner_cavity_mm": [INNER_L, INNER_W, INNER_H],
        "ceil_cm_volumetric_kg": 0.480,
        "clears_half_kg_shiprocket_slab": True,
        "closed_state_pairs_checked": len(clashes),
        "max_closed_boolean_clash_mm3": max_clash,
        "all_closed_booleans_zero": max_clash == 0.0,
        "epe_non_manifold_edges": epe_nm,
    }
    with open(os.path.join(PROJ_DIR, "carton_audit.json"), "w", encoding="utf-8") as fp:
        json.dump(audit, fp, indent=2)
    assert max_clash == 0.0 and epe_nm == 0, f"Closed-state carton audit fail: clash={max_clash}, nm={epe_nm}"

    # Explode carton left, then all 3 EPE foam trays cleanly side-by-side so Tier 1 Plinth/Balls/TIG/Plaque are 100% visible!
    carton.location.x -= 190.0
    box_lid.location.x -= 190.0
    box_lid.location.z += 42.0
    box_lid.location.y += 28.0
    box_lid.rotation_euler = (math.radians(-16.0), 0.0, 0.0)
    for ob in [epe1, plinth, tig, plaque] + balls:
        ob.location.z -= 2.5
    for ob in [epe2, body, puck, ribbon, arch]:
        ob.location.x += 190.0
        ob.location.z -= 35.0
    for ob in [epe3, wood, faceplate, window, door, keys, pad_l, pad_r]:
        ob.location.x += 380.0
        ob.location.z -= 68.5
    epe_lid.location.x += 380.0
    epe_lid.location.z += 22.0

    bpy.ops.mesh.primitive_plane_add(size=2800.0, location=(95.0, 0.0, -0.5))
    bpy.context.active_object.data.materials.append(_mat("Desk", "#ECE8E1", 0.86))

    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.85, 0.84, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85

    k_d = bpy.data.lights.new("CartonKey", type="AREA")
    k_d.energy = 4200000.0
    k_d.size = 750.0
    k = bpy.data.objects.new("CartonKey", k_d)
    k.location = (60.0, -400.0, 520.0)
    bpy.context.collection.objects.link(k)
    _point_at(k, Vector((95.0, 0.0, 28.0)))

    r_d = bpy.data.lights.new("CartonRim", type="AREA")
    r_d.energy = 1100000.0
    r_d.size = 550.0
    r_obj = bpy.data.objects.new("CartonRim", r_d)
    r_obj.location = (380.0, 260.0, 420.0)
    bpy.context.collection.objects.link(r_obj)
    _point_at(r_obj, Vector((95.0, 0.0, 25.0)))

    cam_d = bpy.data.cameras.new("CartonCam")
    cam_d.lens = 35.0
    cam_d.clip_start = 1.0
    cam_d.clip_end = 10000.0
    cam = bpy.data.objects.new("CartonCam", cam_d)
    cam.location = Vector((95.0, -740.0, 460.0))
    bpy.context.collection.objects.link(cam)
    _point_at(cam, Vector((95.0, 12.0, 28.0)))
    scene.camera = cam

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    out_png = os.path.join(PREV_DIR, "mixtape_carton_pack.png")
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    im = Image.open(out_png).convert("RGB")
    dr = ImageDraw.Draw(im)
    try:
        fn = ImageFont.load_default(size=18)
    except TypeError:
        fn = ImageFont.load_default()
    dr.rectangle([24, 24, 1080, 62], fill=(32, 34, 38))
    dr.text((40, 34), "159x149x99 mm 3-PLY CARTON (0.480 kg SHIPROCKET 0.5 KG SLAB) | 0.000 mm3 CLOSED BOOLEANS", fill=(242, 234, 216), font=fn)
    im.save(out_png)


if __name__ == "__main__":
    build_and_render()
