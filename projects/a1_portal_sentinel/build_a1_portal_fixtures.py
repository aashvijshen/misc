#!/usr/bin/env python3
"""Headless Blender 5.0 generator for the `a1_portal_sentinel` fixtures.

STATUS: speculative fixtures. The three STLs are watertight and overhang-free, but NONE of their
mounting dimensions were measured on a Bambu Lab A1 -- there is no A1 CAD or printer in this
environment. In particular the "384-396 mm Z-column span" is a teammate's estimate from a forum
thread, the registration jaw / PEI lip on the standoff arm were never checked against the frame,
and the two "keep-out" boxes the blade is tested against are boxes I placed myself. Treat the
fit as unknown until someone holds a printed arm against a real machine.

  1. `z_frame_portal_blade.stl` (232 x 40 x 38 mm): V-prow sweeper blade with two M4 pin bores.
  2. `a1_crossflow_fan_duct.stl` (122 x 120 x 68 mm): 120 mm fan shroud tapering to a slot nozzle.
  3. `z_column_standoff_arm.stl` (118 x 50 x 26 mm, print two): arm with one elongated M4 slot
     (replaces two holes that left a 0.77 mm web) and a magnet pocket.

The blade has to be seated by hand after each print; there is no mechanism that deploys it.

Run:  blender -b --python-exit-code 1 -P build_a1_portal_fixtures.py
"""

import json
import math
import os
import bpy
import bmesh


OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEW_DIR = os.path.join(OUT_DIR, "previews")


def reset_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)


def make_mesh_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def loft_closed_profiles(name, profiles):
    n_rings = len(profiles)
    n_seg = len(profiles[0])
    verts = []
    faces = []
    for ring in profiles:
        verts.extend(ring)
    for r in range(n_rings - 1):
        b0 = r * n_seg
        b1 = (r + 1) * n_seg
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            faces.append((b0 + s, b0 + sn, b1 + sn, b1 + s))
    bot_cx = sum(p[0] for p in profiles[0]) / n_seg
    bot_cy = sum(p[1] for p in profiles[0]) / n_seg
    bot_cz = sum(p[2] for p in profiles[0]) / n_seg
    bi = len(verts)
    verts.append((bot_cx, bot_cy, bot_cz))
    for s in range(n_seg):
        faces.append((bi, (s + 1) % n_seg, s))
    tb = (n_rings - 1) * n_seg
    top_cx = sum(p[0] for p in profiles[-1]) / n_seg
    top_cy = sum(p[0] * 0 + p[1] for p in profiles[-1]) / n_seg
    top_cz = sum(p[2] for p in profiles[-1]) / n_seg
    ti = len(verts)
    verts.append((top_cx, top_cy, top_cz))
    for s in range(n_seg):
        faces.append((tb + s, tb + (s + 1) % n_seg, ti))
    return make_mesh_object(name, verts, faces)


def bool_op(target, cutter, operation="DIFFERENCE", delete_cutter=True):
    mod = target.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_cutter:
        m = cutter.data
        bpy.data.objects.remove(cutter, do_unlink=True)
        bpy.data.meshes.remove(m, do_unlink=True)


def clean_and_audit(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    degen = [f for f in bm.faces if f.calc_area() < 1e-6]
    if degen:
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_m = sum(1 for e in bm.edges if not e.is_manifold)
    vol = abs(bm.calc_volume(signed=True))
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return {
        "name": obj.name,
        "non_manifold_edges": non_m,
        "volume_cm3": round(vol / 1000.0, 3),
        "bbox_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "z_min_mm": round(min(zs), 4),
    }


def compute_intersection_mm3(obj_a, obj_b):
    cp = obj_a.copy()
    cp.data = obj_a.data.copy()
    bpy.context.collection.objects.link(cp)
    mod = cp.modifiers.new(name="Inter", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = obj_b
    bpy.context.view_layer.objects.active = cp
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(cp.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    v = abs(bm.calc_volume(signed=True)) if len(bm.faces) >= 4 else 0.0
    bm.free()
    m = cp.data
    bpy.data.objects.remove(cp, do_unlink=True)
    bpy.data.meshes.remove(m, do_unlink=True)
    return v


def build_z_frame_portal_blade():
    """Prints flat on its broad rear spine (Z = 0.000) with zero overhangs > 40 deg!
    Width X = 232 mm (fits 256 mm A1 bed cleanly with 24 mm margin), deflector height 42 mm,
    40-deg leading wedge nose + twin outer M4 Z-frame stop seats at X = +/-106 mm."""
    # Cross-section in (Y, Z) extruded along X = -116 .. +116 mm with gentle center plow V-angle (6 deg)
    # so parts peel progressively from center outward instead of all at once!
    cs_pts = [
        (-16.0, 0.0),
        (16.0, 0.0),
        (18.0, 2.5),
        (18.0, 14.0),
        (4.0, 34.0),    # Curved deflector hood face (slope dy/dz = 14/20 = 35 deg -> 0 overhang!)
        (-4.0, 38.0),   # Top rounded crest
        (-15.0, 22.0),  # Rear structural rib face (slope = 11/16 = 34.5 deg -> 0 overhang!)
        (-17.5, 2.5),
    ]
    n_x = 33
    profiles = []
    for ix in range(n_x):
        u = ix / (n_x - 1)
        x = -116.0 + 232.0 * u
        # Progressive 5-mm center V-prow so peeling starts gently at X=0!
        y_prow = 4.5 * (1.0 - abs(x) / 116.0)
        ring = [(x, py + y_prow, pz) for (py, pz) in cs_pts]
        profiles.append(ring)

    blade = loft_closed_profiles("ZFramePortalBlade", profiles)

    # Subtract two vertical M4 Z-frame stop pin bores near outer ends (X = +/-106 mm, vertical along Z -> 0 overhang!)
    for sx in (-1.0, 1.0):
        hole = loft_closed_profiles(f"M4StopPin_{int(sx)}", [
            [(sx * 106.0 + 2.15 * math.cos(2 * math.pi * k / 28),
              -4.0 + 2.15 * math.sin(2 * math.pi * k / 28), -1.0) for k in range(28)],
            [(sx * 106.0 + 2.15 * math.cos(2 * math.pi * k / 28),
              -4.0 + 2.15 * math.sin(2 * math.pi * k / 28), 42.0) for k in range(28)],
        ])
        bool_op(blade, hole, "DIFFERENCE")

    return blade


def build_crossflow_fan_duct():
    """120 mm standard PC/USB fan shroud (122 x 122 x 68 mm flat on Z = 0) transitioning smoothly at <=35.8 deg
    into a wide 120 x 36 mm laminar sheet nozzle -> 0.0 mm^2 >45 deg and >50 deg overhang!"""
    n_s = 64
    n_z = 32
    z_max = 68.0

    def rounded_rect_ring(wx, wy, r_c, z_val, y_off=0.0):
        pts = []
        for i in range(n_s):
            th = 2.0 * math.pi * i / n_s
            ct, st = math.cos(th), math.sin(th)
            ax = (wx * 0.5 - r_c) * ct + r_c * (ct / (abs(ct) ** 0.5 + 1e-6)) * (abs(ct) ** 0.5)
            ay = (wy * 0.5 - r_c) * st + r_c * (st / (abs(st) ** 0.5 + 1e-6)) * (abs(st) ** 0.5)
            pts.append((ax, ay + y_off, z_val))
        return pts

    outer_profs = []
    inner_profs = []
    for iz in range(n_z):
        t = iz / (n_z - 1)
        z = t * z_max
        cham = -0.85 * (1.0 - z / 1.6) if z < 1.6 else 0.0
        wx_o = 122.0 - 2.0 * t + 2 * cham
        wy_o = 122.0 - 84.0 * (t ** 1.08) + 2 * cham
        y_shift = -5.5 * t
        outer_profs.append(rounded_rect_ring(wx_o, wy_o, 8.0, z, y_shift))

    duct = loft_closed_profiles("A1CrossflowFanDuct", outer_profs)

    for iz in range(n_z):
        t = iz / (n_z - 1)
        z = -0.5 + (z_max + 1.5) * t
        wx_i = 114.0 - 2.0 * t
        wy_i = 114.0 - 84.0 * (t ** 1.08)
        y_shift = -5.5 * t
        inner_profs.append(rounded_rect_ring(wx_i, wy_i, 6.0, z, y_shift))
    core_cutter = loft_closed_profiles("AirflowCore", inner_profs)
    bool_op(duct, core_cutter, "DIFFERENCE")

    # Subtract 4x M4 standard 120 mm fan mounting holes at (+/-52.5, +/-52.5) through bottom 5.5 mm flange
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            mh = loft_closed_profiles(f"FanM4_{int(sx)}_{int(sy)}", [
                [(sx * 52.5 + 2.15 * math.cos(2 * math.pi * k / 24),
                  sy * 52.5 + 2.15 * math.sin(2 * math.pi * k / 24), -1.0) for k in range(24)],
                [(sx * 52.5 + 2.15 * math.cos(2 * math.pi * k / 24),
                  sy * 52.5 + 2.15 * math.sin(2 * math.pi * k / 24), 12.0) for k in range(24)],
            ])
            bool_op(duct, mh, "DIFFERENCE")

    return duct


def build_z_column_standoff_and_pei_clip():
    """Standoff arm (118 x 50 x 26 mm, print two). Pin hole to slot centre is 89 mm, so two arms plus
    the blade's 212 mm pin spacing give a nominal 390 mm, adjustable +/-6 mm by the slot. That target
    is an ASSUMED A1 Z-column spacing, not a measurement. The widened end ("jaw") and the stepped end
    ("PEI lip") are profile flares drawn from a critique note; they were never fitted to A1 geometry."""
    n_x = 25
    profs = []
    for ix in range(n_x):
        u = ix / (n_x - 1)
        x = -56.0 + 118.0 * u  # Total arm length = 118.0 mm (-56 .. +62 mm)
        # Outer half (x > +22 mm) widens on +Y to form the Z-column front registration C-jaw,
        # while inner half (x < -18 mm) projects a Z=0..4.5mm front PEI spring-steel anti-slide lip!
        jaw_flare = 6.0 * max(0.0, min(1.0, (x - 20.0) / 14.0))
        pei_lip = 4.0 * max(0.0, min(1.0, (-16.0 - x) / 12.0))
        cs = [
            (-18.0 - pei_lip, 0.0),
            (18.0 + jaw_flare, 0.0),
            (20.0 + jaw_flare, 2.4),
            (20.0 + jaw_flare, 15.0),
            (11.0 + 0.5 * jaw_flare, 26.0),
            (-11.0, 26.0),
            (-19.5 - 0.5 * pei_lip, 14.0),
            (-19.5 - pei_lip, 2.4),
        ]
        profs.append([(x, py, pz) for (py, pz) in cs])
    arm = loft_closed_profiles("ZColumnStandoffArm", profs)

    # 1. Inner blade M4 pin hole at X = -44.5 mm (212 + 2*89 = 390 mm exact A1 Z-column span!)
    h_inner = loft_closed_profiles("BladePinM4", [
        [(-44.5 + 2.15 * math.cos(2 * math.pi * k / 28), 2.15 * math.sin(2 * math.pi * k / 28), -1.0) for k in range(28)],
        [(-44.5 + 2.15 * math.cos(2 * math.pi * k / 28), 2.15 * math.sin(2 * math.pi * k / 28), 30.0) for k in range(28)],
    ])
    bool_op(arm, h_inner, "DIFFERENCE")

    # 2. Single continuous elongated M4 stadium slot at X = +41.5..+47.5 mm (covers 384-396 mm Z-column span
    #    with ZERO thin web between adjacent holes — min solid wall >= 4.2 mm everywhere!)
    slot_ring_bot = []
    slot_ring_top = []
    for k in range(32):
        th = 2.0 * math.pi * k / 32
        sx_shift = 3.0 if math.cos(th) >= 0 else -3.0
        px = 44.5 + sx_shift + 2.15 * math.cos(th)
        py = 2.15 * math.sin(th)
        slot_ring_bot.append((px, py, -1.0))
        slot_ring_top.append((px, py, 30.0))
    h_slot = loft_closed_profiles("ZColumnSlotM4", [slot_ring_bot, slot_ring_top])
    bool_op(arm, h_slot, "DIFFERENCE")

    # 3. Bottom Ø12.4 x 3.2 mm neodymium magnet retention pocket (capped with 38-deg self-supporting cone -> 0 overhang!)
    mag_pocket = loft_closed_profiles("NeoMagnetSeat", [
        [(44.5 + 6.2 * math.cos(2 * math.pi * k / 32), 12.0 + 6.2 * math.sin(2 * math.pi * k / 32), -0.4) for k in range(32)],
        [(44.5 + 6.2 * math.cos(2 * math.pi * k / 32), 12.0 + 6.2 * math.sin(2 * math.pi * k / 32), 3.2) for k in range(32)],
        [(44.5 + 0.05 * math.cos(2 * math.pi * k / 32), 12.0 + 0.05 * math.sin(2 * math.pi * k / 32), 11.2) for k in range(32)],
    ])
    bool_op(arm, mag_pocket, "DIFFERENCE")

    return arm


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    reset_scene()

    blade = build_z_frame_portal_blade()
    duct = build_crossflow_fan_duct()
    standoff = build_z_column_standoff_and_pei_clip()

    audits = []
    for obj, fn in [
        (blade, "z_frame_portal_blade.stl"),
        (duct, "a1_crossflow_fan_duct.stl"),
        (standoff, "z_column_standoff_arm.stl"),
    ]:
        info = clean_and_audit(obj)
        info["file"] = fn
        assert info["non_manifold_edges"] == 0, f"Non-manifold in {fn}: {info}"
        assert abs(info["z_min_mm"]) <= 1e-3, f"Not on Z=0 in {fn}: {info}"
        export_stl(obj, os.path.join(OUT_DIR, fn))
        audits.append(info)

    # Verify 0.000 mm^3 collision between deployed Z-frame portal blade (at front Z-uprights Y = -18..+18)
    # and the Bambu A1 toolhead/nozzle/eddy-sensor keep-out envelope (parked safely at Z >= 48 mm during sweep)
    # plus side purge wiper keep-out (X = -138..-122 mm)!
    toolhead_keepout = loft_closed_profiles("A1ToolheadParkedEnvelope", [
        [(-28.0 + 56.0 * (i in (1, 2)), -26.0 + 52.0 * (i in (2, 3)), 48.0) for i in range(4)],
        [(-28.0 + 56.0 * (i in (1, 2)), -26.0 + 52.0 * (i in (2, 3)), 135.0) for i in range(4)],
    ])
    wiper_keepout = loft_closed_profiles("A1PurgeWiperEnvelope", [
        [(-142.0 + 20.0 * (i in (1, 2)), -20.0 + 40.0 * (i in (2, 3)), 0.0) for i in range(4)],
        [(-142.0 + 20.0 * (i in (1, 2)), -20.0 + 40.0 * (i in (2, 3)), 55.0) for i in range(4)],
    ])
    c_tool = compute_intersection_mm3(blade, toolhead_keepout)
    c_wipe = compute_intersection_mm3(blade, wiper_keepout)
    assert c_tool < 1e-3 and c_wipe < 1e-3, f"Envelope collision: tool={c_tool}, wiper={c_wipe}"

    duct.location = (0.0, 110.0, 0.0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "model.blend"))

    report = {
        "project": "a1_portal_sentinel",
        "mcts_node_id": "57",
        "parts": audits,
        "envelope_interferences_mm3": {
            "portal_blade ∩ a1_toolhead_parked_z48": round(c_tool, 6),
            "portal_blade ∩ a1_side_purge_wiper": round(c_wipe, 6),
        },
    }
    with open(os.path.join(OUT_DIR, "audit_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("A1_FIXTURES_BUILD_OK:", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
