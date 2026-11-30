#!/usr/bin/env python3
"""Parametric FreeCAD generator & 3D collision verifier for `wall_station` (Iteration 2.1).

Iteration 2.1 Complete Architectural Spec (from Physical Test-Fit v1 + Bottom-Edge USB-C Fix):
  1. Raised PICO-PI-GL on 14.54mm M2.5 pillars (Z_pcb = 17.06..18.66mm) so the 5" Display
     (at Z = 25.80..31.08mm) has only a 5.3mm Z-step -> flat 12.7mm golden ribbon (<= 16.92mm max,
     zero 3D diagonal!), and Rainbow HAT A/B/C touch pads (Z = 31.26mm) sit flush with the screen
     above back_plate's bottom wall (never blocked!).
  2. Built-in vertical-walled Upright 5" Display Gravity Cradle & OV5645 Camera Cradle directly
     on `back_plate` + Bolt-in `SDS011` Shelf Lid (`retainer_clips`), so the screen, camera, board,
     sensor, and antenna all mount steadily upright in `back_plate` BEFORE `front_shell` drops on.
  3. True Photo-3 `SDS011` chamber (73x74mm interior, 30mm top intake U-slot + trim-pot relief,
     32mm right radial-blower exhaust window out the Bambu Orange louver, and 34mm bottom JST slot)
     plus +26mm right clearance past the intact CH340 USB dongle's 5-pin JST plug.
  4. Straight Bottom-Edge Open-Top USB-C Power U-Slot (16.4mm wide centered at X = +9.20mm — port
     starts 11.20mm right of PICO-PI-GL's bottom-left corner, Z = 13.2..22.0mm, passing >4mm above
     the lower-rear Wi-Fi whip channel; left side wall 100% sealed!).
  5. Uninterrupted 189mm lower rear Wi-Fi whip channel with 3x true 230-deg over-center snap C-clips.
  6. True modeled ISO M6 x 1.0 helical female threads (+0.30mm FDM clearance) in all 4 Ø19mm corner
     lugs (compatible with M6 x 10, 12, 16, and 20mm bolts).
  7. Dual Toadstool Mushroom rear weight-relief cutouts + interior-accessible 3M Command Strip
     pull-tab windows, and captive 45-deg dovetail Bambu Orange 14-Segment LED Binnacle Hood (so
     `front_shell` prints 100% flat face-down on the textured PEI plate with ZERO supports).
"""

import math
import os
import subprocess
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import Part

from fc_builder import export_all
from mesh_audit import audit_stl


# ==============================================================================
# 1. TOP-LEVEL PARAMETRIC VARIABLES (ALL UNITS IN MM)
# ==============================================================================
PARAMS = {
    # Bambu Lab A1 extrusion multiples (0.40mm nozzle, 0.42mm line width)
    "line_w": 0.42,
    "wall_3": 1.26,
    "wall_4": 1.68,
    "wall_6": 2.52,

    # Clearances & Fasteners
    "fit_clearance": 0.25,
    "snap_clearance": 0.18,
    "disp_xy_clearance": 0.40,
    "cam_xy_clearance": 1.15,       # Generous ±1.15mm centering play in camera cradle
    "m6_thru_dia": 6.45,
    "m6_head_dia": 13.20,
    "m6_head_depth": 3.80,          # Leaves 3.80mm flange (Z=25.80..29.60) -> fits M6x10/12/16/20mm!
    "m3_thru_dia": 3.30,
    "m3_tap_dia": 2.85,
    "m25_tap_dia": 2.25,            # For the 4x Android Things Kit M2.5 screws

    # Z-Stackup (Z=0.00 at wall -> Z=33.40 main front bezel -> Z=46.50 14-seg binnacle hood)
    "z_back_floor": 2.52,
    "z_split": 25.80,               # Main mating plane & 5" Display resting shelf!
    "z_main_front": 33.40,          # Flat main front face (31.08mm display + 2.32mm bezel lip)
    "z_binnacle_front": 46.50,      # Captive 45-deg 14-seg LED binnacle hood top (clears 45.74mm LEDs)

    # 5" Capacitive Touch Display (user caliper: 128.58 x 85.34 x 5.28 mm)
    # Global XY Origin (0, 0) = bottom-left outer corner of 5" Display glass
    "disp_w": 128.58,
    "disp_h": 85.34,
    "disp_t": 5.28,
    "disp_active_x0": 9.80,
    "disp_active_y0": 10.27,
    "disp_active_w": 108.00,
    "disp_active_h": 64.80,
    "z_disp_bot": 25.85,            # 0.05mm above Z=25.80 shelf -> top of glass = 31.13mm

    # CAM-OV5645 Camera Module in Left Column (25.0 x 38.5 x 8.58 mm)
    "cam_w": 25.00,
    "cam_h": 38.50,
    "cam_t": 8.58,
    "cam_x0": -37.60,               # [-37.60, -12.60] -> clears left waist rib (-40.90) by 0.47mm!
    "cam_y0": 23.42,                # [23.42, 61.92]

    # PICO-PI-GL (85.6 x 56.5 mm) + Rainbow HAT (65.0 x 56.5 mm)
    # Raised by +8.74mm so HAT A/B/C pads sit at Z=31.26mm (coplanar with 5" display!)
    "fpc_gap_y": 11.50,             # 11.5mm Y-gap + 5.3mm Z-step = 12.66mm ribbon (<= 16.92mm max!)
    "hat_x0": -6.50,
    "hat_w": 65.00,
    "hat_h": 56.50,
    "pico_w": 85.60,
    "pico_h": 56.50,
    "z_board_lowest": 16.00,
    "z_pico_pcb_bot": 17.06,        # 14.54mm tall M2.5 pillars above Z=2.52mm floor
    "hat_pcb_offset": 15.26,        # -> Z_hat_top = 31.26 mm
    "hat_seg_offset": 29.74,        # -> Z_seg_top = 45.74 mm

    # Nova SDS011 PM2.5 Sensor in True Photo-3 Orientation (71 x 70 x 23 mm)
    "sds_w": 71.00,
    "sds_h": 70.00,
    "sds_t": 23.00,
    "sds_x0": 76.00,                # [76.00, 147.00]; pocket [75.00, 148.00] (73.0mm)
    "sds_y0": 12.00,                # [12.00, 82.00]; pocket [10.00, 84.00] (74.0mm)
    "z_sds_bot": 1.26,              # Recessed 1.26mm into floor -> top of SDS011 = 24.26mm!

    # Outer FolloUp Faceted Envelope (224.00 x 193.00 mm -> fits 256x256mm Bambu A1 with 32mm margin!)
    "out_x0": -48.00,
    "out_x1": 164.00,               # Core width = 212.00 mm (gives +26.5mm right slack past CH340 JST!)
    "out_y0": -85.50,               # Keeps YMin=-89.00 unchanged while giving full 11mm rear antenna corridor!
    "out_y1": 98.00,                # Core height = 183.50 mm (lug-to-lug height = 193.00 mm)
    "waist_y0": 8.00,               # Notched 45-deg side waists [8.0, 58.0] beside display & SDS011 blower
    "waist_y1": 58.00,
    "waist_inset": 3.50,
    "corner_chamfer": 8.00,
    "lug_r": 9.50,                  # Ø19.0mm sculpted M6 corner lugs
    "lug_x0": -44.50,               # Max X: [-54.00, +170.00] = 224.00 mm
    "lug_x1": 160.50,
    "lug_y0": -79.50,               # Max Y: [-89.00, +104.00] = 193.00 mm
    "lug_y1": 94.50,
}


# ==============================================================================
# 2. GEOMETRIC PRIMITIVE & HELICAL THREAD HELPERS
# ==============================================================================
def make_poly_prism(pts_xy, z0, z1):
    vecs = [App.Vector(x, y, z0) for (x, y) in pts_xy]
    vecs.append(vecs[0])
    return Part.Face(Part.makePolygon(vecs)).extrude(App.Vector(0, 0, z1 - z0))


def make_chamfered_rect_prism(x0, y0, x1, y1, ch, z0, z1):
    pts = [
        (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch), (x1, y1 - ch),
        (x1 - ch, y1), (x0 + ch, y1), (x0, y1 - ch), (x0, y0 + ch),
    ]
    return make_poly_prism(pts, z0, z1)


def make_frustum_window(x0, y0, x1, y1, z_inner, z_outer, flare):
    w1 = Part.makePolygon([
        App.Vector(x0, y0, z_inner), App.Vector(x1, y0, z_inner),
        App.Vector(x1, y1, z_inner), App.Vector(x0, y1, z_inner), App.Vector(x0, y0, z_inner),
    ])
    w2 = Part.makePolygon([
        App.Vector(x0 - flare, y0 - flare, z_outer), App.Vector(x1 + flare, y0 - flare, z_outer),
        App.Vector(x1 + flare, y1 + flare, z_outer), App.Vector(x0 - flare, y1 + flare, z_outer),
        App.Vector(x0 - flare, y0 - flare, z_outer),
    ])
    return Part.makeLoft([w1, w2], True, True)


def build_m6_helical_thread_cutter(depth=17.50):
    """Builds a true ISO M6 x 1.0 female helical thread cutter (+0.30mm FDM clearance) at origin Z=[0..depth].

    Minor bore D1 = 5.24mm (R=2.62mm), Major root D = 6.38mm (R=3.19mm), 45-deg top entry chamfer.
    """
    pitch = 1.00
    r_min = 2.62
    r_maj = 3.19
    core = Part.makeCylinder(r_min, depth + 0.6, App.Vector(0, 0, 0))
    helix = Part.makeHelix(pitch, depth - 0.8, r_min)
    p1 = App.Vector(r_min - 0.22, 0, -0.42)
    p2 = App.Vector(r_maj,        0, -0.08)
    p3 = App.Vector(r_maj,        0, +0.08)
    p4 = App.Vector(r_min - 0.22, 0, +0.42)
    prof = Part.Wire([Part.makeLine(p1, p2), Part.makeLine(p2, p3), Part.makeLine(p3, p4), Part.makeLine(p4, p1)])
    pipe = Part.Wire(helix).makePipeShell([prof], True, True)
    pipe.translate(App.Vector(0, 0, 0.5))
    # Top 45-deg lead-in cone so M6 steel bolt self-centers effortlessly on the first turn:
    lead = Part.makeCone(r_min, r_maj + 0.35, 1.20, App.Vector(0, 0, depth - 0.90))
    return core.fuse(pipe).fuse(lead)


def make_voron_m6_counterbore_cutter(lx, ly, z_split, z_front, head_d, head_depth, thru_d):
    """Support-free upside-down M6 counterbore cutter with 2-layer Voron sequential straight bridges."""
    z_seat = z_front - head_depth  # 33.40 - 3.80 = 29.60 mm
    hr = head_d / 2.0
    tr = thru_d / 2.0
    head_cyl = Part.makeCylinder(hr, head_depth + 0.6, App.Vector(lx, ly, z_seat))
    rim_cone = Part.makeCone(hr, hr + 1.2, 1.2, App.Vector(lx, ly, z_front - 1.15))
    b1 = Part.makeBox(head_d, thru_d, 0.42, App.Vector(lx - hr, ly - tr, z_seat - 0.40))
    b2 = Part.makeBox(thru_d, thru_d, 0.42, App.Vector(lx - tr, ly - tr, z_seat - 0.80))
    shaft = Part.makeCylinder(tr, (z_seat - 0.78) - (z_split - 2.0), App.Vector(lx, ly, z_split - 2.0))
    return head_cyl.fuse(rim_cone).fuse(b1).fuse(b2).fuse(shaft)


def make_folloup_outer_profile_pts(p, inset_offset=0.0):
    d = inset_offset
    k = 0.41421356 * d
    x0 = p["out_x0"] + d
    x1 = p["out_x1"] - d
    y0 = p["out_y0"] + d
    y1 = p["out_y1"] - d
    ch = max(2.0, p["corner_chamfer"] - 0.5858 * d)
    wi = p["waist_inset"]
    wy0 = p["waist_y0"]
    wy1 = p["waist_y1"]

    return [
        (x0 + ch, y0),
        (-10.0 - k, y0),
        (-6.5 - k, y0 + 3.5),
        (56.5 + k, y0 + 3.5),
        (60.0 + k, y0),
        (x1 - ch, y0),
        (x1, y0 + ch),
        (x1, wy0 - wi - k),
        (x1 - wi, wy0 - k),
        (x1 - wi, wy1 + k),
        (x1, wy1 + wi + k),
        (x1, y1 - ch),
        (x1 - ch, y1),
        (x0 + ch, y1),
        (x0, y1 - ch),
        (x0, wy1 + wi + k),
        (x0 + wi, wy1 + k),
        (x0 + wi, wy0 - k),
        (x0, wy0 - wi - k),
        (x0, y0 + ch),
    ]


def make_outer_blank(p, z0, z1):
    core = make_poly_prism(make_folloup_outer_profile_pts(p, 0.0), z0, z1)
    r = p["lug_r"]
    for (lx, ly, sx, sy) in [
        (p["lug_x0"], p["lug_y0"], +1, +1),
        (p["lug_x1"], p["lug_y0"], -1, +1),
        (p["lug_x1"], p["lug_y1"], -1, -1),
        (p["lug_x0"], p["lug_y1"], +1, -1),
    ]:
        cyl = Part.makeCylinder(r, z1 - z0, App.Vector(lx, ly, z0))
        gx0, gx1 = min(lx - sx * r, lx + sx * 13.5), max(lx - sx * r, lx + sx * 13.5)
        gy0, gy1 = min(ly, ly + sy * 13.5), max(ly, ly + sy * 13.5)
        gusset = make_chamfered_rect_prism(gx0, gy0, gx1, gy1, 3.0, z0, z1)
        core = core.fuse(cyl).fuse(gusset)
    return core


def make_mushroom_cutout_solid(cx, cap_rx, cap_y0, cap_h, stem_w_bot, stem_w_top, stem_y0, stem_y1, z0, z1, spot_mode="hero"):
    cap_pts = []
    for i in range(33):
        theta = math.pi * (i / 32.0)
        cap_pts.append((cx + cap_rx * math.cos(theta), cap_y0 + cap_h * (math.sin(theta) ** 0.88)))
    for j in range(1, 12):
        u = j / 12.0
        cap_pts.append(((cx - cap_rx) + 2.0 * cap_rx * u, cap_y0 + 3.0 * math.sin(math.pi * u)))
    cap_cutter = make_poly_prism(cap_pts, z0, z1)

    if spot_mode == "hero":
        c_spot = Part.makeCylinder(8.2, (z1 - z0) + 1.0, App.Vector(cx, cap_y0 + 0.52 * cap_h, z0 - 0.5))
        v_rib = Part.makeBox(4.8, cap_h + 6.0, (z1 - z0) + 1.0, App.Vector(cx - 2.4, cap_y0 - 1.0, z0 - 0.5))
        keep = c_spot.fuse(v_rib)
        for side in (-1, +1):
            sx, sy = cx + side * 0.56 * cap_rx, cap_y0 + 0.37 * cap_h
            s_cyl = Part.makeCylinder(6.4, (z1 - z0) + 1.0, App.Vector(sx, sy, z0 - 0.5))
            bar = Part.makeBox(20.0, 4.6, (z1 - z0) + 1.0, App.Vector(-2.0 if side > 0 else -18.0, -2.3, z0 - 0.5))
            bar.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 28.0 * side)
            bar.translate(App.Vector(sx, sy, 0.0))
            keep = keep.fuse(s_cyl).fuse(bar)
        cap_cutter = cap_cutter.cut(keep)
    elif spot_mode == "mini":
        c_spot = Part.makeCylinder(5.6, (z1 - z0) + 1.0, App.Vector(cx, cap_y0 + 0.50 * cap_h, z0 - 0.5))
        v_rib = Part.makeBox(4.4, cap_h + 4.0, (z1 - z0) + 1.0, App.Vector(cx - 2.2, cap_y0 - 1.0, z0 - 0.5))
        cap_cutter = cap_cutter.cut(c_spot.fuse(v_rib))

    ch, r0, r1 = 3.5, stem_w_bot / 2.0, stem_w_top / 2.0
    stem_pts = [
        (cx - r0 + ch, stem_y0), (cx + r0 - ch, stem_y0), (cx + r0, stem_y0 + ch),
        (cx + r1, stem_y1 - 2.2), (cx + r1 - 2.2, stem_y1),
        (cx - r1 + 2.2, stem_y1), (cx - r1, stem_y1 - 2.2), (cx - r0, stem_y0 + ch),
    ]
    return cap_cutter.fuse(make_poly_prism(stem_pts, z0, z1))


# ==============================================================================
# 3. VIRTUAL 3D HARDWARE & CABLE MODELS (FOR EXACT COLLISION CHECKING)
# ==============================================================================
def build_virtual_hardware(p):
    hw = {}

    # 1. 5" Touch Display (128.58 x 85.34 x 5.28 mm) + flat 12.7mm 40-pin ribbon!
    zd0 = p["z_disp_bot"]           # 25.85 mm
    zd1 = zd0 + p["disp_t"]         # 31.13 mm
    disp = Part.makeBox(p["disp_w"], p["disp_h"], p["disp_t"], App.Vector(0.0, 0.0, zd0))
    # Angled 3D 40-pin golden ribbon from Display (Y=0, Z=26.2) to PICO-PI-GL (Y=-11.5, Z=20.2):
    r_pts = [
        App.Vector(24.0, 1.0, 26.2), App.Vector(64.0, 1.0, 26.2),
        App.Vector(64.0, -11.8, 20.2), App.Vector(24.0, -11.8, 20.2), App.Vector(24.0, 1.0, 26.2),
    ]
    fpc = Part.Face(Part.makePolygon(r_pts)).extrude(App.Vector(0, 0, 1.2))
    hw["hw_display_5in"] = disp.fuse(fpc)

    # 2. CAM-OV5645 Camera Module (25.0 x 38.5 x 8.58 mm; lens front at Z=31.13mm!)
    z_cam_front = zd1               # 31.13 mm
    z_cam_pcb_front = z_cam_front - 5.20  # 25.93 mm
    z_cam_pcb_back = z_cam_pcb_front - 1.60  # 24.33 mm
    z_cam_back = z_cam_front - p["cam_t"]  # 22.55 mm
    cam_pcb = Part.makeBox(p["cam_w"], p["cam_h"], 1.60, App.Vector(p["cam_x0"], p["cam_y0"], z_cam_pcb_back))
    lens_cx, lens_cy = p["cam_x0"] + 12.50, p["cam_y0"] + 8.90
    cam_lens = Part.makeBox(9.0, 9.0, 5.70, App.Vector(lens_cx - 4.5, lens_cy - 4.5, z_cam_pcb_front - 0.50))
    cam_conn = Part.makeBox(6.0, 29.0, 2.28, App.Vector(p["cam_x0"] + p["cam_w"] - 6.0, p["cam_y0"] + 4.75, z_cam_back))
    hw["hw_camera_ov5645"] = cam_pcb.fuse(cam_lens).fuse(cam_conn)

    # 3. Raised PICO-PI-GL (Z_pcb = 17.06..18.66 mm) + SOM + RJ45 + USB-A + Audio barrel under C
    px0 = p["hat_x0"]               # -6.50 mm
    py1 = -p["fpc_gap_y"]           # -11.50 mm
    py0 = py1 - p["pico_h"]         # -68.00 mm
    zp0 = p["z_pico_pcb_bot"]       # 17.06 mm
    pico_pcb = Part.makeBox(p["pico_w"], p["pico_h"], 1.60, App.Vector(px0, py0, zp0))
    pico_som = Part.makeBox(50.0, 38.0, 1.56, App.Vector(px0 + 14.0, py0 + 9.0, p["z_board_lowest"]))
    rj45 = Part.makeBox(21.5, 16.0, 13.5, App.Vector(px0 + 70.0, py0 + 2.0, zp0 + 1.1))
    usba = Part.makeBox(17.0, 14.5, 8.0, App.Vector(px0 + 70.0, py0 + 22.0, zp0 + 1.1))
    usbc_rec = Part.makeBox(9.00, 7.50, 3.20, App.Vector(px0 + 11.20, py0 - 0.60, zp0 + 1.60))
    audio = Part.makeCylinder(3.2, 5.6, App.Vector(px0 + 44.0, py0 + 1.0, zp0 + 4.5), App.Vector(0, -1, 0))
    pico_full = pico_pcb.fuse(pico_som).fuse(rj45).fuse(usba).fuse(usbc_rec).fuse(audio)
    for hx in [px0 + 3.50, px0 + 61.50]:
        for hy in [py1 - 3.50, py1 - 52.50]:
            pico_full = pico_full.cut(Part.makeCylinder(1.375, 10.0, App.Vector(hx, hy, zp0 - 2.0)))
    hw["hw_pico_pi_gl"] = pico_full

    # 4. Pimoroni Rainbow HAT (photogrammetrically calibrated from `ultra_zoom_hat_p1.jpg`!)
    #    - PCB A/B/C pads at Z = 31.26 mm; 14-seg block X=[-1.65, +49.70], Y=[-58.40, -38.45], Z_top = 45.74 mm
    #    - 7x APA102-5050 LEDs along true arc center (24.35, -62.30), R = 40.20 mm, angles 120..57.4 deg
    #    - BMP280 at (24.78, -33.59); left-edge horizontal breakout pins X=[-10.5, -6.5]
    zh_top = p["z_board_lowest"] + p["hat_pcb_offset"]      # 31.26 mm
    zh_bot = zh_top - 1.60                                  # 29.66 mm
    z_seg_top = p["z_board_lowest"] + p["hat_seg_offset"]   # 45.74 mm
    hat_pcb = Part.makeBox(p["hat_w"], p["hat_h"], 1.60, App.Vector(px0, py0, zh_bot))
    seg_blk = Part.makeBox(51.35, 19.95, (z_seg_top - zh_top) + 0.50, App.Vector(-1.65, -58.40, zh_top - 0.50))
    bmp_blk = Part.makeBox(3.2, 3.2, 1.60, App.Vector(24.78 - 1.6, -33.59 - 1.6, zh_top - 0.40))
    hdr_pins = Part.makeBox(4.0, 40.0, 2.8, App.Vector(px0 - 4.0, -61.0, zh_bot - 1.6))
    hat_full = hat_pcb.fuse(seg_blk).fuse(bmp_blk).fuse(hdr_pins)
    for ang_deg in [119.9, 109.7, 99.4, 88.6, 77.9, 67.3, 57.4]:
        ar = math.radians(ang_deg)
        lx = 24.35 + 40.20 * math.cos(ar)
        ly = -62.30 + 40.20 * math.sin(ar)
        led = Part.makeBox(5.4, 5.4, 2.00, App.Vector(-2.7, -2.7, zh_top - 0.40))
        led.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang_deg - 90.0)
        led.translate(App.Vector(lx, ly, 0.0))
        hat_full = hat_full.fuse(led)
    for hx in [px0 + 3.50, px0 + 61.50]:
        for hy in [py1 - 3.50, py1 - 52.50]:
            hat_full = hat_full.cut(Part.makeCylinder(1.375, 6.0, App.Vector(hx, hy, zh_bot - 1.0)))
    hw["hw_rainbow_hat"] = hat_full

    # 5. Intact CH340 USB-A Dongle + White 5-pin JST + 20mm Wire Bend + Bent 050-2 Touch FPC Keep-Out
    ch340 = Part.makeBox(53.0, 18.5, 9.5, App.Vector(px0 + 87.0, py0 + 20.0, zp0 + 1.0))
    wire_bend = Part.makeBox(20.0, 14.0, 7.0, App.Vector(px0 + 139.0, py0 + 22.0, zp0 + 2.0))
    touch_fpc = Part.makeBox(44.0, 48.0, 9.0, App.Vector(88.0, -56.0, zp0 + 1.5))
    hw["hw_ch340_and_touch_fpc"] = ch340.fuse(wire_bend).fuse(touch_fpc)

    # 6. Straight Bottom-Edge USB-C Power Plug/Cable (starts 11.2mm right of bottom-left corner -> X_center = +9.20mm!)
    # 12.6mm wide x 7.2mm thick plug/cable passing straight down (-Y) through the 16.4mm bottom U-slot above Wi-Fi whip!
    usbc_x_center = px0 + 11.20 + 4.50  # -6.50 + 15.70 = +9.20 mm
    hw["hw_usbc_power"] = Part.makeBox(12.60, 45.00, 7.20, App.Vector(usbc_x_center - 6.30, py0 - 45.80, (zp0 + 3.20) - 3.60))

    # 7. Nova SDS011 in True Photo-3 Orientation (Z = 1.30 .. 24.30 mm)
    #    - Top Chrome Intake Barb + Brass Pot at X=[93..115], Y=[82..89]
    #    - Bottom-Left 19.5mm Wide White 5-Pin JST Plug at X=[77..96.5], Y=[6..16]
    sds_box = Part.makeBox(p["sds_w"], p["sds_h"], p["sds_t"], App.Vector(p["sds_x0"], p["sds_y0"], p["z_sds_bot"] + 0.04))
    sds_barb = Part.makeCylinder(4.2, 8.0, App.Vector(p["sds_x0"] + 21.0, p["sds_y0"] + p["sds_h"] - 1.0, p["z_sds_bot"] + 13.0), App.Vector(0, 1, 0))
    sds_pot = Part.makeBox(9.0, 4.5, 8.0, App.Vector(p["sds_x0"] + 28.0, p["sds_y0"] + p["sds_h"] - 1.0, p["z_sds_bot"] + 11.0))
    sds_jst = Part.makeBox(19.5, 9.0, 9.5, App.Vector(p["sds_x0"] + 2.0, p["sds_y0"] - 6.5, p["z_sds_bot"] + 1.5))
    hw["hw_sds011"] = sds_box.fuse(sds_barb).fuse(sds_pot).fuse(sds_jst)

    # 8. Uninterrupted 172mm Wi-Fi Whip + RP-SMA in Lower Rear Channel (Y = -73.80, Z = 8.0, X = [-32 .. +140])
    hw["hw_wifi_antenna"] = Part.makeCylinder(4.60, 172.0, App.Vector(-32.0, -73.80, 8.00), App.Vector(1, 0, 0))

    # 9. 4x M6 x 16mm Steel Corner Bolts (core inside helical M6 threads)
    bolts = None
    for (lx, ly) in [
        (p["lug_x0"], p["lug_y0"]), (p["lug_x1"], p["lug_y0"]),
        (p["lug_x1"], p["lug_y1"]), (p["lug_x0"], p["lug_y1"]),
    ]:
        z_seat = p["z_main_front"] - p["m6_head_depth"]  # 29.60 mm
        b_head = Part.makeCylinder(5.0, 3.7, App.Vector(lx, ly, z_seat + 0.05))
        b_shaft = Part.makeCylinder(2.55, 16.0, App.Vector(lx, ly, z_seat - 15.95))
        b = b_head.fuse(b_shaft)
        bolts = b if bolts is None else bolts.fuse(b)
    hw["hw_m6_bolts_core"] = bolts

    return hw


# ==============================================================================
# 4. PART 1: BACK PLATE (UNIFIED CHASSIS WITH DISPLAY/CAM CRADLES & M6 THREADS)
# ==============================================================================
def build_back_plate(p):
    """Builds `back_plate` flat on Z = 0.00 (main walls to Z = 25.80, upright Display/Cam rims to Z = 31.10)."""
    z_floor = p["z_back_floor"]  # 2.52 mm
    z_split = p["z_split"]       # 25.80 mm
    wall = p["wall_6"]           # 2.52 mm

    tray = make_outer_blank(p, 0.00, z_split)

    lug_solids = None
    for (lx, ly) in [
        (p["lug_x0"], p["lug_y0"]), (p["lug_x1"], p["lug_y0"]),
        (p["lug_x1"], p["lug_y1"]), (p["lug_x0"], p["lug_y1"]),
    ]:
        lc = Part.makeCylinder(p["lug_r"], z_split + 4.0, App.Vector(lx, ly, 0.00))
        lug_solids = lc if lug_solids is None else lug_solids.fuse(lc)

    cav_pts = make_folloup_outer_profile_pts(p, wall)
    tray = tray.cut(make_poly_prism(cav_pts, z_floor, z_split + 2.0).cut(lug_solids))

    # Inner alignment tongue lip (Z = 25.00 .. 27.10, inset 1.61mm)
    lip_outer = make_poly_prism(make_folloup_outer_profile_pts(p, 1.61), z_split - 0.80, z_split + 1.30)
    lip_inner = make_poly_prism(make_folloup_outer_profile_pts(p, wall), z_split - 1.20, z_split + 2.00)
    lip = lip_outer.cut(lip_inner).cut(lug_solids)
    # Remove lip across bottom A/B/C + USB-C zone, left/right waist insert zones, and top SDS011 intake (left wall stays 100% sealed!):
    lip = lip.cut(Part.makeBox(86.0, 26.0, 5.0, App.Vector(-14.0, p["out_y0"] - 2.0, z_split - 1.0)))
    w_len = (p["waist_y1"] - p["waist_y0"]) + 4.0
    lip = lip.cut(Part.makeBox(14.0, w_len, 5.0, App.Vector(p["out_x0"] - 2.0, p["waist_y0"] - 2.0, z_split - 1.0)))
    lip = lip.cut(Part.makeBox(14.0, w_len, 5.0, App.Vector(p["out_x1"] - 12.0, p["waist_y0"] - 2.0, z_split - 1.0)))
    lip = lip.cut(Part.makeBox(34.0, 14.0, 5.0, App.Vector(88.0, p["out_y1"] - 10.0, z_split - 1.0)))
    tray = tray.fuse(lip).cut(Part.makeBox(320.0, 300.0, 1.0, App.Vector(-80.0, -110.0, z_split - 0.02)).common(lug_solids))

    # 1. Cut True Modeled ISO M6 x 1.0 Helical Female Threads (Z = 8.30 .. 25.80 -> 8.30mm solid wall floor!)
    m6_cutter = build_m6_helical_thread_cutter(depth=17.50)
    for (lx, ly) in [
        (p["lug_x0"], p["lug_y0"]), (p["lug_x1"], p["lug_y0"]),
        (p["lug_x1"], p["lug_y1"]), (p["lug_x0"], p["lug_y1"]),
    ]:
        tray = tray.cut(m6_cutter.translated(App.Vector(lx, ly, z_split - 17.50)))

    # 2. Cut Bottom Wall Down to Z = 22.00 across Rainbow HAT A/B/C Zone (X = [-10 .. +62])
    #    Rainbow HAT A/B/C pads are up at Z = 31.26mm, so back_plate stays >9mm BEHIND your fingers!
    tray = tray.cut(Part.makeBox(72.0, 14.0, 8.0, App.Vector(-10.0, p["out_y0"] - 2.0, 22.00)))

    # 3. Cut Straight Bottom-Edge Open-Top USB-C Power U-Slot (16.40mm wide centered at X = +9.20mm, Z = 13.20..26.00mm!)
    usbc_xc = p["hat_x0"] + 11.20 + 4.50  # +9.20 mm (port starts 11.20mm right of bottom-left corner!)
    tray = tray.cut(Part.makeBox(16.40, 16.00, 15.00, App.Vector(usbc_xc - 8.20, p["out_y0"] - 2.0, 13.20)))

    # 4. 4x Raised 14.54mm M2.5 Pillars for PICO-PI-GL (4x Android Things Kit Screws -> Z_pcb_bot = 17.06mm)
    px0, py1 = p["hat_x0"], -p["fpc_gap_y"]
    for hx in [px0 + 3.50, px0 + 61.50]:
        for hy in [py1 - 3.50, py1 - 52.50]:
            pil_h = (p["z_pico_pcb_bot"] - 0.05) - (z_floor - 0.50)
            pil = Part.makeCone(4.50, 3.40, pil_h, App.Vector(hx, hy, z_floor - 0.50))
            tray = tray.fuse(pil)
            tray = tray.cut(Part.makeCylinder(p["m25_tap_dia"] / 2.0, 6.50,
                                              App.Vector(hx, hy, p["z_pico_pcb_bot"] - 6.20)))

    # 5. Uninterrupted 189mm Lower Rear Wi-Fi Antenna Channel + 3x True 230-deg Over-Center Snap C-Clips!
    #    Centered at Y = -73.80, Z = 8.00 (bore Ø9.70mm, top throat 7.80mm at Z = 8.0..11.20 -> snaps & holds!)
    #    Placed at X = [-24.0, +26.0, +106.0] (away from M2.5 pillars at X=-3.0, +55.0!)
    for ax in [-24.0, 26.0, 106.0]:
        clip = Part.makeBox(7.0, 11.20, 9.20, App.Vector(ax, -79.40, z_floor - 0.50))  # Reaches Z = 11.22 mm
        clip = clip.cut(Part.makeCylinder(4.85, 9.0, App.Vector(ax - 1.0, -73.80, 8.00), App.Vector(1, 0, 0)))
        clip = clip.cut(Part.makeBox(9.0, 7.80, 5.0, App.Vector(ax - 1.0, -77.70, 8.00)))
        lead_w = make_frustum_window(ax - 1.0, -77.70, ax + 8.0, -69.90, 10.20, 11.50, 0.90)
        clip = clip.cut(lead_w)
        tray = tray.fuse(clip)

    # 6. True Photo-3 Nova SDS011 Chamber (Pocket X=[75.0..148.0], Y=[10.0..84.0], recessed floor Z=1.26..24.30)
    sx0, sy0, sx1, sy1 = 75.00, 10.00, 148.00, 84.00
    bw = p["wall_4"]  # 1.68 mm
    z_sds_top = 24.32
    # Recess floor by 1.26mm (leaving 1.26mm = 3 solid layers underneath SDS011):
    tray = tray.cut(Part.makeBox(sx1 - sx0, sy1 - sy0, 1.30, App.Vector(sx0, sy0, 1.26)))
    sds_outer = Part.makeBox((sx1 - sx0) + 2 * bw, (sy1 - sy0) + 2 * bw, (z_sds_top - z_floor) + 0.50,
                             App.Vector(sx0 - bw, sy0 - bw, z_floor - 0.50))
    sds_inner = Part.makeBox(sx1 - sx0, sy1 - sy0, z_sds_top + 1.0, App.Vector(sx0, sy0, 1.26))
    sds_walls = sds_outer.cut(sds_inner)
    # 6A. Wide 34.0mm Bottom JST Opening (X=[75.0..109.0], all the way down to Z=1.26mm!)
    sds_walls = sds_walls.cut(Part.makeBox(34.0, 8.0, 26.0, App.Vector(75.0, sy0 - bw - 1.0, 1.26)))
    # 6B. Top 30.0mm Intake Barb + Brass Trim-Pot Open U-Channel (X=[90.0..120.0])
    sds_walls = sds_walls.cut(Part.makeBox(30.0, 10.0, 20.0, App.Vector(90.0, sy1 - 1.0, 8.00)))
    # 6C. Right 32.0mm Radial Blower Side Exhaust Opening (Y=[12.0..44.0])
    sds_walls = sds_walls.cut(Part.makeBox(10.0, 32.0, 20.0, App.Vector(sx1 - 1.0, 12.0, 7.00)))

    # 2x M3 Bosses on SDS011 walls (top at Z = 24.32mm) for bolting down the SDS011 Display-Shelf Lid!
    sds_bosses = [
        (70.50, 48.00),     # Left of SDS011 wall (70.50 + 3.6 = 74.1 < 75.0; >= 66.9 -> clears 5" display X=0..128.6 @ Z>=25.85!)
        (134.00, 88.20),    # Above SDS011 top-right wall (88.20 - 3.6 = 84.6 > 84.0)
    ]
    tray = tray.fuse(sds_walls)
    for (sbx, sby) in sds_bosses:
        sb = Part.makeCylinder(3.60, (z_sds_top - z_floor) + 0.50, App.Vector(sbx, sby, z_floor - 0.50))
        tray = tray.fuse(sb)
        tray = tray.cut(Part.makeCylinder(p["m3_tap_dia"] / 2.0, 8.0, App.Vector(sbx, sby, z_sds_top - 7.8)))

    # Cut matching Top Intake U-Channel & Right Waist Exhaust Window through outer tray walls:
    tray = tray.cut(Part.makeBox(30.0, 18.0, 19.0, App.Vector(90.0, 83.0, 9.00)))
    tray = tray.cut(Part.makeBox(16.0, 32.0, 19.5, App.Vector(p["out_x1"] - p["waist_inset"] - 5.0, 12.0, 8.00)))

    # 7. Built-In Vertical-Walled Upright 5" Display Cradle & Gravity Shelf on Left Half of back_plate!
    #    (Grows 100% straight up from Z=2.52 floor -> ZERO floating bridges, ZERO supports!)
    dcl = p["disp_xy_clearance"]  # 0.40 mm -> Display pocket X=[-0.40, 128.98], Y=[-0.40, 85.74]
    # 7A. Left Vertical Column (X=[-2.52..+4.20], Y=[-2.52..+87.86]):
    #     - Z=2.52..25.80: supports left 4.20mm margin of display glass
    #     - Z=25.80..31.05: upright 2.12mm guide wall at X=[-2.52..-0.40]
    disp_col_l = Part.makeBox(6.72, 90.38, 25.80 - (z_floor - 0.50), App.Vector(-2.52, -2.52, z_floor - 0.50))
    disp_wall_l = Part.makeBox(2.12, 90.38, 5.75, App.Vector(-2.52, -2.52, 25.30))
    # Cut two slots in disp_wall_l (Y=[17.0..30.0] & [54.0..67.0], Z>=29.20) for Left M3 Retainer Clip fingers:
    disp_wall_l = disp_wall_l.cut(Part.makeBox(4.0, 13.0, 4.0, App.Vector(-3.0, 17.0, 29.20)))
    disp_wall_l = disp_wall_l.cut(Part.makeBox(4.0, 13.0, 4.0, App.Vector(-3.0, 54.0, 29.20)))

    # 7B. Top Vertical Cradle Wall (X=[-2.52..+73.32], Y=[+81.80..+87.86]):
    disp_col_t = Part.makeBox(75.84, 6.06, 25.80 - (z_floor - 0.50), App.Vector(-2.52, 81.80, z_floor - 0.50))
    disp_wall_t = Part.makeBox(75.84, 2.12, 5.75, App.Vector(-2.52, 85.74, 25.30))
    disp_wall_t = disp_wall_t.cut(Part.makeBox(44.4, 4.0, 4.0, App.Vector(13.8, 85.0, 29.10)))  # Clears c1_base & lip!

    # 7C. Bottom-Left & Bottom-Mid Upright Gravity Stops (holds 5" Display upright on wall, leaving X=[18..66] wide open for 40-pin FPC!):
    disp_grav_bl = Part.makeBox(20.52, 5.52, 25.80 - (z_floor - 0.50), App.Vector(-2.52, -2.52, z_floor - 0.50))
    disp_lip_bl = Part.makeBox(20.52, 2.12, 5.75, App.Vector(-2.52, -2.52, 25.30))
    disp_grav_bm = Part.makeBox(7.32, 6.00, 25.80 - (z_floor - 0.50), App.Vector(66.00, -2.52, z_floor - 0.50))
    disp_lip_bm = Part.makeBox(7.32, 2.12, 5.75, App.Vector(66.00, -2.52, 25.30))

    # 7D. 4x M3 Bosses on back_plate (top at Z = 29.15mm) so Display & Camera Retainer Clips bolt DIRECTLY to back_plate!
    ret_bosses_bp = [
        (20.0, 90.5), (52.0, 90.5),     # Top Display Retainer Clip bosses
        (-6.6, 15.0), (-6.6, 70.0),     # Shared Left Display + Camera Retainer Clip bosses
    ]
    tray = (tray.fuse(disp_col_l).fuse(disp_wall_l)
                .fuse(disp_col_t).fuse(disp_wall_t)
                .fuse(disp_grav_bl).fuse(disp_lip_bl)
                .fuse(disp_grav_bm).fuse(disp_lip_bm))
    for (rbx, rby) in ret_bosses_bp:
        rb = Part.makeCylinder(3.60, 29.15 - (z_floor - 0.50), App.Vector(rbx, rby, z_floor - 0.50))
        tray = tray.fuse(rb)
        tray = tray.cut(Part.makeCylinder(p["m3_tap_dia"] / 2.0, 8.5, App.Vector(rbx, rby, 29.15 - 8.2)))

    # 8. Built-In Vertical-Walled Adjustable OV5645 Camera Cradle in Left Column!
    #    Pocket X=[-39.65, -12.35], Y=[22.27, 63.07]; 4 corner PCB ledges at Z=24.28mm -> lens front at Z=31.13mm!
    ccl = p["cam_xy_clearance"]
    cx0, cy0 = p["cam_x0"] - ccl, p["cam_y0"] - ccl
    cx1, cy1 = p["cam_x0"] + p["cam_w"] + ccl, p["cam_y0"] + p["cam_h"] + ccl
    cw = p["wall_4"]  # 1.68mm -> X_outer in [-41.33, -10.67] (fits inside -41.98 waist wall & clears -10.20 clip!)
    cam_out = Part.makeBox((cx1 - cx0) + 2 * cw, (cy1 - cy0) + 2 * cw, 29.15 - (z_floor - 0.50),
                           App.Vector(cx0 - cw, cy0 - cw, z_floor - 0.50))
    cam_in = Part.makeBox(cx1 - cx0, cy1 - cy0, 30.0, App.Vector(cx0, cy0, z_floor))
    # Wide right-side ribbon exit slot (Y=[25.8..59.5], Z=[14.0..30.0]) so 33-pin ribbon sweeps in unobstructed:
    cam_rib = Part.makeBox(8.0, 33.7, 17.0, App.Vector(cx1 - 2.0, 25.8, 14.0))
    cam_cradle = cam_out.cut(cam_in).cut(cam_rib)
    # 4 vertical corner support pillars inside camera pocket up to Z=24.28mm (zero overhangs!):
    for pdx in [-0.2, (cx1 - cx0) - 3.6]:
        for pdy in [-0.2, (cy1 - cy0) - 4.0]:
            cpad = Part.makeBox(3.8, 4.2, 24.28 - (z_floor - 0.50), App.Vector(cx0 + pdx, cy0 + pdy, z_floor - 0.50))
            cam_cradle = cam_cradle.fuse(cpad)
    tray = tray.fuse(cam_cradle)

    # 9. Sculpted Dual Toadstool Mushroom Cutouts (strictly inside X=[+7.5..+63.5] & X=[+82..+126], clearing all cradle walls & M2.5 pillars!)
    hero_mush = make_mushroom_cutout_solid(
        cx=35.50, cap_rx=27.50, cap_y0=14.00, cap_h=62.00,
        stem_w_bot=33.00, stem_w_top=25.00, stem_y0=-55.00, stem_y1=8.00,
        z0=-0.50, z1=z_floor + 0.50, spot_mode="hero",
    )
    mini_mush = make_mushroom_cutout_solid(
        cx=104.00, cap_rx=21.00, cap_y0=-26.00, cap_h=28.00,
        stem_w_bot=20.00, stem_w_top=15.00, stem_y0=-64.00, stem_y1=-30.50,
        z0=-0.50, z1=z_floor + 0.50, spot_mode="mini",
    )
    tray = tray.cut(hero_mush).cut(mini_mush)

    # 10. 4x Large 3M Command Strip Hairline Guides + 2x Interior Pull-Tab Access Windows!
    #     Left rail X=[-36.0..-16.0] (below/above camera cradle? Wait: at X=[-36..-16], camera cradle inner cavity is OPEN floor at Y=[27..58]!)
    #     Better: put Left Command Strips at X=[-36..-16], Bottom Y=[-68..-8] (pull-tab window Y=[-8..+14]), and Top-Center/Right!
    #     Look at Right rail X=[134.0..154.0]:
    #       - Top-Right Strip: Y=[+22.0..+82.0] (pull-tab points DOWN into window Y=[0..+20])
    #       - Bot-Right Strip: Y=[-66.0..-6.0]  (pull-tab points UP into window Y=[-6..+20])
    #     And on Left:
    #       - Bot-Left Strip:  X=[-38.0..-18.0], Y=[-66.0..-6.0] (pull-tab points UP into window Y=[-6..+16] below cam_cradle Y=20.6!)
    #       - Top-Left Strip:  X=[+4.5..+64.5] horizontal strip along solid top bar Y=[+78..+95]? Or vertical at X=[-38..-18], Y=[+26..+86] (inside cam pocket is solid Z=0..2.52 floor — YES! cam_in started at z_floor=2.52, so Z=0..2.52 under camera pocket IS 100% SOLID FLAT FLOOR!!)!
    #     Pull-tab access windows at Y=[-5.0..+16.0] on Left (X=[-36.0..-20.0]) and Right (X=[136.0..152.0])!
    tray = tray.cut(make_chamfered_rect_prism(-36.0, -4.5, -20.0, 16.5, 2.5, -0.5, z_floor + 0.5))
    tray = tray.cut(make_chamfered_rect_prism(136.0, -4.5, 152.0, 16.5, 2.5, -0.5, z_floor + 0.5))

    strip_zones = [
        (-38.0, -66.0, 20.0, 60.0),   # Bot-Left (pull-tab extends UP into [-4.5..+16.5] window!)
        (-38.0,  25.0, 20.0, 60.0),   # Top-Left (pull-tab extends DOWN; accessible via cam pocket / window)
        (134.0, -66.0, 20.0, 60.0),   # Bot-Right (pull-tab extends UP into [-4.5..+16.5] window!)
        (134.0,  23.0, 20.0, 60.0),   # Top-Right (pull-tab extends DOWN into [-4.5..+16.5] window!)
    ]
    gw, gd = 0.84, 0.40
    for (zx, zy, sw, sh) in strip_zones:
        og = Part.makeBox(sw, sh, gd + 0.1, App.Vector(zx, zy, -0.1))
        ig = Part.makeBox(sw - 2 * gw, sh - 2 * gw, gd + 0.2, App.Vector(zx + gw, zy + gw, -0.15))
        tray = tray.cut(og.cut(ig))

    return tray


# ==============================================================================
# 5. PART 2: RETAINER CLIPS & SDS011 DISPLAY-SHELF LID (M3 BOLT-IN ON BACK_PLATE)
# ==============================================================================
def build_retainer_clips(p):
    """Builds the 3 bolt-in internal retainers (all bolting directly onto `back_plate`!):
      1. `sds_shelf_lid`: Seals SDS011 (Z=24.36..25.80) AND forms the upright right/top/bottom-right
         5" Display Cradle walls (Z=25.80..31.05)!
      2. `top_disp_clip`: Bolts to (20.0, 90.5) & (52.0, 90.5) at Z=29.15, capturing top of 5" Display.
      3. `left_shared_clip`: Bolts to (-6.6, 15.0) & (-6.6, 70.0) at Z=29.15, capturing left of 5" Display
         AND top/bottom of adjustable OV5645 Camera PCB!
    """
    th_r = p["m3_thru_dia"] / 2.0

    # 1. SDS011 Display-Shelf Lid (Z = 24.36 .. 25.80 plate + upright Display Cradle rims Z = 25.80 .. 31.05!)
    #    Spans X=[73.40..149.60], Y=[8.40..86.00] + 2 polygonal M3 ears at (70.50, 48.00) & (134.00, 88.20)
    lid_pts = [
        (76.0, 8.4), (147.0, 8.4), (149.6, 11.0), (149.6, 83.4), (147.0, 86.0),
        (139.5, 86.0), (138.0, 92.6), (130.0, 92.6), (128.5, 86.0),
        (76.0, 86.0), (73.4, 83.4),
        (73.4, 53.5), (66.2, 52.0), (66.2, 44.0), (73.4, 42.5),
        (73.4, 11.0),
    ]
    c_lid = make_poly_prism(lid_pts, 24.36, 25.80)
    # Cut top intake pass-through notch (X=[89.5..120.5], Y=[81.5..87.0]) so chrome barb breathes freely:
    c_lid = c_lid.cut(Part.makeBox(31.0, 6.0, 4.0, App.Vector(89.5, 81.5, 23.5)))
    # Add Upright Right & Top-Right Display Guide Walls (Display pocket right X=128.98, top Y=85.74):
    #   - Right wall: X=[129.05..131.50], Y=[8.40..85.80], Z=[25.30..31.05]
    #   - Top-right wall: X=[73.40..89.00], Y=[85.75..86.00]? Keep clean right wall + bottom-right corner stop!
    r_wall = Part.makeBox(2.45, 77.40, 5.75, App.Vector(129.05, 8.40, 25.30))
    t_tab = Part.makeBox(15.00, 2.15, 5.75, App.Vector(73.80, 85.75, 25.30))
    c_lid = c_lid.fuse(r_wall).fuse(t_tab)
    for (sbx, sby) in [(70.50, 48.00), (134.00, 88.20)]:
        c_lid = c_lid.cut(Part.makeCylinder(th_r, 6.0, App.Vector(sbx, sby, 23.0)))

    # 2. Top Display Retainer Clip (sits on Z=29.15 bosses at (20, 90.5) & (52, 90.5); lip overhangs display top Z=31.13 at Z=31.20..32.40)
    c1_base = make_chamfered_rect_prism(14.5, 86.2, 57.5, 94.6, 2.0, 29.20, 32.40)
    c1_lip = Part.makeBox(25.0, 4.8, 1.20, App.Vector(23.5, 82.2, 31.20))  # Overhangs display top glass (31.13) by 0.07mm gap!
    c1 = c1_base.fuse(c1_lip)
    for bx in [20.0, 52.0]:
        c1 = c1.cut(Part.makeCylinder(th_r, 6.0, App.Vector(bx, 90.5, 28.0)))

    # 3. Shared Left Display + Adjustable Camera Retainer Clip (bolts to (-6.6, 15.0) & (-6.6, 70.0) at Z=29.15)
    c2_base = make_chamfered_rect_prism(-10.10, 10.8, -3.10, 74.2, 1.8, 29.20, 32.40)
    for fy in [18.0, 55.0]:
        c2_base = c2_base.fuse(Part.makeBox(6.2, 11.0, 1.20, App.Vector(-3.5, fy, 31.20)))  # Overhangs display left edge @ Z=31.20
    # Two fingers leftward clamping top/bottom margins of OV5645 Camera PCB (cam PCB front = 25.93 -> step down pad or clamp from Z=29.20..32.40 with downward standoff feet to Z=26.10!):
    for cyf in [22.6, 58.6]:
        arm = Part.makeBox(7.2, 3.8, 3.20, App.Vector(-16.8, cyf, 29.20))
        foot = Part.makeBox(3.6, 3.8, 3.60, App.Vector(-16.8, cyf, 26.10))  # Gently holds cam PCB (25.93) within 0.17mm!
        c2_base = c2_base.fuse(arm).fuse(foot)
    c2 = c2_base
    for by in [15.0, 70.0]:
        c2 = c2.cut(Part.makeCylinder(th_r, 6.0, App.Vector(-6.6, by, 28.0)))

    assembled = c_lid.fuse(c1).fuse(c2)

    # Orient all 3 clips flat on Z=0 for zero-support single-plate printing!
    #   - c_lid: flat bottom Z=24.36 rests directly on Z=0!
    #   - c1 & c2: flip 180 deg around X so flat top Z=32.40 rests directly on Z=0 (zero overhangs)!
    lid_p = c_lid.copy()
    bb0 = lid_p.BoundBox
    lid_p.translate(App.Vector(-bb0.XMin, -bb0.YMin, -bb0.ZMin))

    cursor_x = bb0.XLength + 12.0
    placed = [lid_p]
    for clip in [c1, c2]:
        cp = clip.copy()
        cp.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
        bb = cp.BoundBox
        cp.translate(App.Vector(cursor_x - bb.XMin, -bb.YMin, -bb.ZMin))
        placed.append(cp)
        cursor_x += bb.XLength + 12.0

    print_plate = placed[0].fuse(placed[1]).fuse(placed[2])
    return assembled, print_plate


# ==============================================================================
# 6. PART 3: FRONT SHELL (100% FLAT FRONT FACE — PRINTS FACE-DOWN ON Z=0!)
# ==============================================================================
def build_front_shell_assembled(p):
    """Builds `front_shell` (Z = 25.85 .. 33.40 mm + downward U-slot caps, 100% flat Z=33.40 top!)."""
    z0 = p["z_split"]           # 25.80 mm
    z1 = p["z_main_front"]      # 33.40 mm
    wall = p["wall_6"]          # 2.52 mm

    shell = make_outer_blank(p, z0, z1)

    lug_solids = None
    for (lx, ly) in [
        (p["lug_x0"], p["lug_y0"]), (p["lug_x1"], p["lug_y0"]),
        (p["lug_x1"], p["lug_y1"]), (p["lug_x0"], p["lug_y1"]),
    ]:
        lc = Part.makeCylinder(p["lug_r"], z1 - z0 + 2.0, App.Vector(lx, ly, z0 - 1.0))
        lug_solids = lc if lug_solids is None else lug_solids.fuse(lc)

    # Hollow interior up to Z = 31.72 (leaving 1.68mm = 4 solid front bezel layers; clears Display/Clips <= 32.40 in dedicated pockets!)
    z_ceil = z1 - p["wall_4"]   # 33.40 - 1.68 = 31.72 mm
    cav_pts = make_folloup_outer_profile_pts(p, wall)
    shell = shell.cut(make_poly_prism(cav_pts, z0 - 1.0, z_ceil).cut(lug_solids))

    # Relief pockets in ceiling (Z = 31.10 .. 32.55) over the two M3 retainer clips (c1 & c2 reach Z=32.40):
    shell = shell.cut(Part.makeBox(46.0, 15.0, 1.45, App.Vector(13.0, 81.0, 31.10)))
    shell = shell.cut(Part.makeBox(21.6, 66.0, 1.45, App.Vector(-18.0, 9.5, 31.10)))

    # Perimeter alignment rabbet (Z = 25.80 .. 27.30) + 0.05mm skirt axial clearance outside corner lugs:
    rabbet = make_poly_prism(make_folloup_outer_profile_pts(p, 1.26), z0 - 0.5, z0 + 1.50).cut(lug_solids)
    skirt_trim = make_poly_prism(make_folloup_outer_profile_pts(p, -2.0), z0 - 0.5, z0 + 0.05).cut(lug_solids)
    shell = shell.cut(rabbet).cut(skirt_trim)

    # Add Downward Cap Tongue for Top SDS011 Intake U-Slot (caps Z = 19.50 .. 26.00 across X=[90.35..119.65], leaving Z=9.0..19.5 open over Ø8mm barb!):
    top_cap = Part.makeBox(29.30, wall, (z0 + 1.0) - 19.50, App.Vector(90.35, p["out_y1"] - wall, 19.50))
    shell = shell.fuse(top_cap)

    # Captive Waist Slots on Left & Right Notched Waists (Z = 25.80 .. 30.80):
    wi = p["waist_inset"]
    wy0, wlen = p["waist_y0"] + 3.0, (p["waist_y1"] - p["waist_y0"]) - 6.0  # 11.0, 44.0
    sc = p["snap_clearance"]
    lw_rib = Part.makeBox(3.60, wlen + 5.0, 5.87, App.Vector(p["out_x0"] + wi, wy0 - 2.5, z0 + 0.05))
    rw_rib = Part.makeBox(3.60, wlen + 5.0, 5.87, App.Vector(p["out_x1"] - wi - 3.60, wy0 - 2.5, z0 + 0.05))
    shell = shell.fuse(lw_rib).fuse(rw_rib)
    shell = shell.cut(Part.makeBox(2.80 + sc, wlen + 2 * sc, (30.80 - z0) + sc + 0.5,
                                   App.Vector(p["out_x0"] + wi - 0.3, wy0 - sc, z0 - 0.5)))
    shell = shell.cut(Part.makeBox(2.80 + sc, wlen + 2 * sc, (30.80 - z0) + sc + 0.5,
                                   App.Vector(p["out_x1"] - wi - 2.50 - sc, wy0 - sc, z0 - 0.5)))

    # Cut All Front Viewing Windows (45-deg support-free chamfers!):
    # 1. 5" Touch Display Window (active X=[9.80, 117.80], Y=[10.27, 75.07]):
    shell = shell.cut(make_frustum_window(9.40, 9.90, 118.20, 75.45, z_ceil - 0.6, z1 + 0.5, 2.10))

    # 2. High-Tolerance 17.0 x 17.0mm FolloUp Camera Visor Window (centered at (-25.10, 32.32)):
    lens_cx, lens_cy = p["cam_x0"] + 12.50, p["cam_y0"] + 8.90
    shell = shell.cut(make_frustum_window(lens_cx - 8.50, lens_cy - 8.50, lens_cx + 8.50, lens_cy + 8.50,
                                          z_ceil - 0.6, z1 + 0.5, 1.90))

    # 3. Rainbow HAT: True Photogrammetric 7x APA102 Rainbow Arc Window (center=(24.35, -62.30), R_mid=40.20mm, 126..51 deg!):
    arc_cx, arc_cy = 24.35, -62.30
    r_in, r_out = 36.20, 44.20
    arc_in, arc_out = [], []
    for i in range(19):
        ang = math.radians(126.0 - i * (75.0 / 18.0))
        arc_in.append((arc_cx + r_in * math.cos(ang), arc_cy + r_in * math.sin(ang)))
        arc_out.append((arc_cx + (r_in - 1.35) * math.cos(ang), arc_cy + (r_in - 1.35) * math.sin(ang)))
    for i in range(19):
        ang = math.radians(51.0 + i * (75.0 / 18.0))
        arc_in.append((arc_cx + r_out * math.cos(ang), arc_cy + r_out * math.sin(ang)))
        arc_out.append((arc_cx + (r_out + 1.45) * math.cos(ang), arc_cy + (r_out + 1.45) * math.sin(ang)))
    arc_in.append(arc_in[0]); arc_out.append(arc_out[0])
    shell = shell.cut(Part.makeLoft([
        Part.makePolygon([App.Vector(x, y, 30.80) for x, y in arc_in]),
        Part.makePolygon([App.Vector(x, y, z1 + 0.5) for x, y in arc_out]),
    ], True, True))

    # 4. BMP280 Room-Air Vent Slot (centered over measured BMP280 at (24.78, -33.59)):
    shell = shell.cut(make_frustum_window(20.5, -35.3, 29.0, -31.8, 30.80, z1 + 0.5, 0.50))

    # 5. Captive 45-deg Dovetail Socket for the Bambu Orange 14-Segment LED Binnacle Hood!
    #    Measured 14-seg block: X=[-1.65, +49.70], Y=[-58.40, -38.45].
    #    Left/Right 45-deg self-supporting captive flange pocket (Z = 25.00..33.32) + neck slot:
    shell = shell.cut(Part.makeBox(58.17 + 2 * sc, 23.15 + 2 * sc, 7.05 + sc,
                                   App.Vector(-5.06 - sc, -60.00 - sc, 25.00)))
    fl_bot = Part.makePolygon([
        App.Vector(-5.06 - sc, -60.00 - sc, 32.00), App.Vector(53.11 + sc, -60.00 - sc, 32.00),
        App.Vector(53.11 + sc, -36.85 + sc, 32.00), App.Vector(-5.06 - sc, -36.85 + sc, 32.00),
        App.Vector(-5.06 - sc, -60.00 - sc, 32.00),
    ])
    fl_top = Part.makePolygon([
        App.Vector(-3.81 - sc, -60.00 - sc, 33.25 + sc), App.Vector(51.86 + sc, -60.00 - sc, 33.25 + sc),
        App.Vector(51.86 + sc, -36.85 + sc, 33.25 + sc), App.Vector(-3.81 - sc, -36.85 + sc, 33.25 + sc),
        App.Vector(-3.81 - sc, -60.00 - sc, 33.25 + sc),
    ])
    shell = shell.cut(Part.makeLoft([fl_bot, fl_top], True, True))
    shell = shell.cut(Part.makeBox(55.67 + 2 * sc, 23.97 + 2 * sc, 9.00,
                                   App.Vector(-3.81 - sc, -60.41 - sc, 25.00)))

    # 6. Flush FolloUp Open Bottom Trapezoidal Finger Cutout over Capacitive Touch Pads A / B / C!
    #    Measured A/B/C pads: X=[0.55, 49.55], Y=[-65.80, -60.33], Z=31.26mm (just 2.14mm behind Z=33.40!).
    #    Leaves a 1.26mm (3-perimeter) solid horizontal Bone-White divider bridge Y=[-61.85, -60.59]!
    trap_in = Part.makePolygon([
        App.Vector(-1.5, -88.0, 24.50), App.Vector(51.5, -88.0, 24.50),
        App.Vector(50.8, -62.65, 24.50), App.Vector(-0.8, -62.65, 24.50), App.Vector(-1.5, -88.0, 24.50),
    ])
    trap_out = Part.makePolygon([
        App.Vector(-6.5, -88.0, z1 + 0.50), App.Vector(56.5, -88.0, z1 + 0.50),
        App.Vector(52.8, -61.85, z1 + 0.50), App.Vector(-2.8, -61.85, z1 + 0.50), App.Vector(-6.5, -88.0, z1 + 0.50),
    ])
    shell = shell.cut(Part.makeLoft([trap_in, trap_out], True, True))

    # 7. 4x Voron Support-Free M6 Corner Counterbores!
    for (lx, ly) in [
        (p["lug_x0"], p["lug_y0"]), (p["lug_x1"], p["lug_y0"]),
        (p["lug_x1"], p["lug_y1"]), (p["lug_x0"], p["lug_y1"]),
    ]:
        shell = shell.cut(make_voron_m6_counterbore_cutter(
            lx, ly, z0, z1, p["m6_head_dia"], p["m6_head_depth"], p["m6_thru_dia"]
        ))

    return shell


# ==============================================================================
# 7. PART 4: BAMBU ORANGE ACCENT INSERTS (LEFT BAR + RIGHT EXHAUST + 14-SEG HOOD!)
# ==============================================================================
def build_accent_inserts(p):
    """Builds the 3 captive Bambu Orange accent pieces (all print 100% flat on Z=0 with ZERO supports!):
      1. Left FolloUp Tactile Ribbed Waist Bar
      2. Right FolloUp SDS011 Radial-Blower Exhaust Louver Grille
      3. Captive 45-deg FolloUp 14-Segment LED Binnacle Hood (drops into front_shell from behind!)
    """
    wi = p["waist_inset"]
    z0 = p["z_split"] + 0.15    # 25.95 mm
    z1 = 30.75                  # 4.80 mm tall in slot
    y0 = p["waist_y0"] + 3.15   # 11.15 mm
    y1 = p["waist_y1"] - 3.15   # 54.85 mm
    bar_len = y1 - y0           # 43.70 mm

    # 1. Left Ribbed Waist Bar
    lx_slot = p["out_x0"] + wi  # -44.50 mm
    l_tongue = Part.makeBox(2.20, bar_len, z1 - z0, App.Vector(lx_slot + 0.10, y0, z0))
    l_head = make_chamfered_rect_prism(lx_slot - 1.60, y0 + 1.5, lx_slot + 0.60, y1 - 1.5, 0.55, z0 + 0.4, z1 - 0.4)
    left_bar = l_tongue.fuse(l_head)
    for gy in [y0 + 11.0, y0 + 21.85, y0 + 32.7]:
        left_bar = left_bar.cut(Part.makeBox(0.9, 2.2, (z1 - z0) + 1.0, App.Vector(lx_slot - 2.0, gy - 1.1, z0 - 0.5)))

    # 2. Right SDS011 Radial-Blower Exhaust Louver Grille (fills right exhaust window Y=[12.2..43.8], Z=[8.20..30.75]!)
    rx_slot = p["out_x1"] - wi  # +160.50 mm
    r_tongue = Part.makeBox(2.20, bar_len, z1 - z0, App.Vector(rx_slot - 2.30, y0, z0))
    r_head = make_chamfered_rect_prism(rx_slot - 0.60, y0 + 1.5, rx_slot + 1.60, y1 - 1.5, 0.55, z0 + 0.4, z1 - 0.4)
    r_grille = Part.makeBox(2.20, 31.40, (z0 + 0.5) - 8.20, App.Vector(rx_slot - 2.30, 12.30, 8.20))
    right_bar = r_tongue.fuse(r_head).fuse(r_grille)
    # Cut 4 wide horizontal exhaust louver slots right across the 25mm blower outlet (Y=[14.5..41.5], Z=[10.5..23.5]):
    for sy_slot in [14.8, 21.6, 28.4, 35.2]:
        right_bar = right_bar.cut(Part.makeBox(6.0, 4.6, 12.5, App.Vector(rx_slot - 4.0, sy_slot, 10.5)))

    # 3. Captive 45-deg FolloUp 14-Segment LED Binnacle Hood (Z = 31.35 .. 46.50 mm)
    #    - Calibrated to exact measured 14-seg block X=[-1.65, +49.70], Y=[-58.40, -38.45], Z_top=45.74mm!
    #    - 45-deg self-supporting dovetail captive flanges (X=[-5.06, +53.11], Z=31.35..33.25 -> ZERO print overhang!)
    #    - Sculpted 3-perimeter hood body: X=[-3.81, +51.86], Y=[-60.41, -36.44], Z=[31.35, 46.50]
    flange_base = Part.makeBox(58.17, 23.15, 0.65, App.Vector(-5.06, -60.00, 31.35))
    fb_w0 = Part.makePolygon([
        App.Vector(-5.06, -60.00, 31.95), App.Vector(53.11, -60.00, 31.95),
        App.Vector(53.11, -36.85, 31.95), App.Vector(-5.06, -36.85, 31.95), App.Vector(-5.06, -60.00, 31.95),
    ])
    fb_w1 = Part.makePolygon([
        App.Vector(-3.75, -60.00, 33.26), App.Vector(51.80, -60.00, 33.26),
        App.Vector(51.80, -36.85, 33.26), App.Vector(-3.75, -36.85, 33.26), App.Vector(-3.75, -60.00, 33.26),
    ])
    flange_wedge = Part.makeLoft([fb_w0, fb_w1], True, True)
    hood_body = make_chamfered_rect_prism(-3.81, -60.41, 51.86, -36.44, 1.4, 31.35, 46.50)
    binnacle = hood_body.fuse(flange_base).fuse(flange_wedge)
    # Hollow interior for 14-seg block ([-2.55, +50.60] x [-59.15, -37.70], Z=[30.35..45.95] -> clears Z=45.74!)
    binnacle = binnacle.cut(Part.makeBox(53.15, 21.45, 15.60, App.Vector(-2.55, -59.15, 30.35)))
    # Front viewing window with crisp 45-deg chamfer:
    binnacle = binnacle.cut(make_frustum_window(-1.45, -58.20, 49.50, -38.65, 45.70, 47.00, 0.65))

    assembled = left_bar.fuse(right_bar).fuse(binnacle)

    # Orient all 3 orange inserts flat on Z=0 for zero-support printing!
    lb_p = left_bar.copy()
    lb_p.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 90)
    bb1 = lb_p.BoundBox
    lb_p.translate(App.Vector(-bb1.XMin, -bb1.YMin, -bb1.ZMin))

    rb_p = right_bar.copy()
    rb_p.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), -90)
    bb2 = rb_p.BoundBox
    rb_p.translate(App.Vector((bb1.XLength + 12.0) - bb2.XMin, -bb2.YMin, -bb2.ZMin))

    # Flip binnacle 180 deg around X so flat Z=46.50 front face rests 100% flat on Z=0 (captive flange at top -> ZERO overhangs!)
    bn_p = binnacle.copy()
    bn_p.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
    bb3 = bn_p.BoundBox
    bn_p.translate(App.Vector((bb1.XLength + 12.0 + bb2.XLength + 12.0) - bb3.XMin, -bb3.YMin, -bb3.ZMin))

    print_plate = lb_p.fuse(rb_p).fuse(bn_p)
    return assembled, print_plate


# ==============================================================================
# 8. MANDATORY OPENCASCADE 3D COLLISION & INTERFERENCE AUDITOR
# ==============================================================================
def run_3d_collision_audit(printed_parts, virtual_hw):
    print("\n" + "=" * 72)
    print("  OPENCASCADE 3D ASSEMBLY & HARDWARE COLLISION AUDIT (ITERATION 2.0)")
    print("=" * 72)
    all_ok = True

    p_names = list(printed_parts.keys())
    for i in range(len(p_names)):
        for j in range(i + 1, len(p_names)):
            n1, n2 = p_names[i], p_names[j]
            vol = printed_parts[n1].common(printed_parts[n2]).Volume
            status = "PASS (0.000 mm³)" if vol < 0.001 else f"FAIL ({vol:.3f} mm³ COLLISION!)"
            print(f"  [Printed x Printed]  {n1:18s} <-> {n2:18s} : {status}")
            if vol >= 0.001:
                all_ok = False

    for pn, pshape in printed_parts.items():
        for hn, hshape in virtual_hw.items():
            vol = pshape.common(hshape).Volume
            status = "PASS (0.000 mm³)" if vol < 0.001 else f"FAIL ({vol:.3f} mm³ COLLISION!)"
            print(f"  [Printed x Hardware] {pn:18s} <-> {hn:23s} : {status}")
            if vol >= 0.001:
                all_ok = False

    print("=" * 72)
    if not all_ok:
        raise AssertionError("CRITICAL: 3D mechanical collision detected! Fix geometry before export.")
    print("  RESULT: 100% PASS — Zero collisions across all printed parts & electronics!")
    print("=" * 72)


# ==============================================================================
# 9. TWO-TONE STUDIO ASSEMBLY RENDERER (BLENDER HEADLESS)
# ==============================================================================
def render_assembled_studio_preview(tmp_stl_dir, output_png):
    blender_code = f"""
import bpy, math

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, rgba, rough=0.45, metal=0.0):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

mats = {{
    "front":  make_mat("BoneWhite",   (0.76, 0.74, 0.69, 1.0), 0.48, 0.0),
    "back":   make_mat("WarmStone",   (0.60, 0.58, 0.54, 1.0), 0.50, 0.0),
    "orange": make_mat("BambuOrange", (0.96, 0.30, 0.03, 1.0), 0.35, 0.0),
    "bolts":  make_mat("DarkSteel",   (0.16, 0.17, 0.19, 1.0), 0.25, 0.85),
    "screen": make_mat("DisplayGlass",(0.06, 0.08, 0.11, 1.0), 0.14, 0.1),
    "hat":    make_mat("RainbowPCB",  (0.10, 0.13, 0.12, 1.0), 0.40, 0.1),
    "cam":    make_mat("CamLens",     (0.05, 0.05, 0.06, 1.0), 0.15, 0.2),
}}

objs = []
for fname, mkey in [
    ("asm_front.stl", "front"), ("asm_back.stl", "back"), ("asm_accents.stl", "orange"),
    ("asm_bolts.stl", "bolts"), ("asm_display.stl", "screen"), ("asm_hat.stl", "hat"), ("asm_cam.stl", "cam"),
]:
    bpy.ops.wm.stl_import(filepath={repr(tmp_stl_dir)} + "/" + fname)
    o = bpy.context.selected_objects[0]
    o.data.materials.append(mats[mkey])
    objs.append(o)

mins = [min(o.location.x + v.co.x for o in objs for v in o.data.vertices),
        min(o.location.y + v.co.y for o in objs for v in o.data.vertices),
        min(o.location.z + v.co.z for o in objs for v in o.data.vertices)]
maxs = [max(o.location.x + v.co.x for o in objs for v in o.data.vertices),
        max(o.location.y + v.co.y for o in objs for v in o.data.vertices),
        max(o.location.z + v.co.z for o in objs for v in o.data.vertices)]
cx, cy, cz = [(mins[i]+maxs[i])/2.0 for i in range(3)]
for o in objs:
    for v in o.data.vertices:
        v.co.x -= cx; v.co.y -= cy; v.co.z -= cz
    o.data.update()

diag = math.sqrt(sum((maxs[i]-mins[i])**2 for i in range(3)))
d = diag * 2.4

for name, e, rot in [
    ("Key",     2.4, (math.radians(38),  math.radians(28),  math.radians(20))),
    ("Fill",    1.4, (math.radians(-28), math.radians(-35), math.radians(-15))),
    ("BackKey", 2.6, (math.radians(145), math.radians(-25), math.radians(15))),
]:
    ld = bpy.data.lights.new(name=name, type='SUN')
    ld.energy = e
    lo = bpy.data.objects.new(name=name, object_data=ld)
    lo.rotation_euler = rot
    bpy.context.collection.objects.link(lo)

cam_d = bpy.data.cameras.new("Cam")
cam_d.type = 'ORTHO'
cam_d.clip_end = 5000.0
cam_d.ortho_scale = diag * 1.12
cam = bpy.data.objects.new("Cam", object_data=cam_d)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam

scene = bpy.context.scene
scene.view_settings.view_transform = 'Standard'
scene.render.film_transparent = True
scene.render.resolution_x = 900
scene.render.resolution_y = 720

for vname, loc, erot in [
    ("hero_iso",    (d*0.52, -d*0.52, d*0.78), (math.radians(42), 0.0, math.radians(45))),
    ("front_face",  (0.0, 0.0, d),             (0.0, 0.0, 0.0)),
    ("right_waist", (d*0.82, -d*0.32, d*0.48), (math.radians(60), 0.0, math.radians(68))),
    ("rear_wall",   (0.0, 0.0, -d),            (0.0, math.radians(180), 0.0)),
]:
    cam.location = loc
    cam.rotation_euler = erot
    bpy.context.view_layer.update()
    scene.render.filepath = {repr(tmp_stl_dir)} + f"/studio_{{vname}}.png"
    bpy.ops.render.render(write_still=True)
"""
    subprocess.run(["blender", "-b", "--python-expr", blender_code], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    from PIL import Image, ImageDraw
    imgs = [Image.open(os.path.join(tmp_stl_dir, f"studio_{v}.png")).convert("RGBA")
            for v in ["hero_iso", "front_face", "right_waist", "rear_wall"]]
    w, h = imgs[0].size
    grid = Image.new("RGBA", (w * 2, h * 2), (255, 255, 255, 255))
    for idx, im in enumerate(imgs):
        grid.paste(im, ((idx % 2) * w, (idx // 2) * h), im)
    grid = grid.convert("RGB")
    draw = ImageDraw.Draw(grid)
    for txt, x, y in [
        ("HERO ISOMETRIC (TWO-TONE + ORANGE BINNACLE + M6)", 18, 18),
        ("FRONT ELEVATION (COPLANAR DISPLAY & A/B/C PADS)", w + 18, 18),
        ("RIGHT WAIST (ORANGE SDS011 BLOWER EXHAUST GRILLE)", 18, h + 18),
        ("REAR WALL (MUSHROOMS + 3M PULL-TAB ACCESS WINDOWS)", w + 18, h + 18),
    ]:
        draw.rectangle([x - 6, y - 4, x + 390, y + 24], fill=(24, 24, 24))
        draw.text((x, y), txt, fill=(255, 255, 255))
    grid.save(output_png)
    print(f"[Studio Renderer] Assembled two-tone preview saved: {output_png}")


# ==============================================================================
# 10. MAIN BUILD PIPELINE
# ==============================================================================
def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    previews_dir = os.path.join(out_dir, "previews")
    os.makedirs(previews_dir, exist_ok=True)

    print("Building Iteration 2.0 parametric 3D solids for `wall_station`...")
    back_asm = build_back_plate(PARAMS)
    retainers_asm, retainers_print = build_retainer_clips(PARAMS)
    front_asm = build_front_shell_assembled(PARAMS)
    accents_asm, accents_print = build_accent_inserts(PARAMS)
    virtual_hw = build_virtual_hardware(PARAMS)

    printed_asm = {
        "front_shell": front_asm,
        "back_plate": back_asm,
        "retainer_clips": retainers_asm,
        "accent_inserts": accents_asm,
    }

    # 1. Mandatory 42-Pair OpenCASCADE 3D Collision & Interference Audit!
    run_3d_collision_audit(printed_asm, virtual_hw)

    # 2. Prepare Print-Oriented `front_shell` (flipped 180 deg so 100% flat Z=33.40 face rests on Z=0!)
    front_print = front_asm.copy()
    front_print.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
    bb_f = front_print.BoundBox
    front_print.translate(App.Vector(-bb_f.XMin, -bb_f.YMin, -bb_f.ZMin))

    back_print = back_asm.copy()
    bb_b = back_print.BoundBox
    back_print.translate(App.Vector(-bb_b.XMin, -bb_b.YMin, -bb_b.ZMin))

    # 3. Export All 4 Printable Plates (.FCStd, .stl, diagnostic_views_*.png; NO .step)
    for name, shape in [
        ("front_shell", front_print),
        ("back_plate", back_print),
        ("retainer_clips", retainers_print),
        ("accent_inserts", accents_print),
    ]:
        doc = App.newDocument(name)
        feat = doc.addObject("Part::Feature", name)
        feat.Shape = shape
        doc.recompute()
        info = export_all(doc, shape, out_dir, base_name=name, deflection=0.04, export_step=False)
        App.closeDocument(doc.Name)
        if not audit_stl(info["stl"]):
            raise RuntimeError(f"Mesh audit failed for {name}.stl!")

    # 4. Save Master 3D Assembly Document (`assembly.FCStd`)
    asm_doc = App.newDocument("WallStationAssemblyV2")
    for name, shape in list(printed_asm.items()) + list(virtual_hw.items()):
        f = asm_doc.addObject("Part::Feature", name)
        f.Shape = shape
    asm_doc.recompute()
    asm_fcstd = os.path.join(out_dir, "assembly.FCStd")
    asm_doc.saveAs(asm_fcstd)
    App.closeDocument(asm_doc.Name)
    print(f"[Assembly] Saved full 3D master assembly: {asm_fcstd}")

    # 5. Render Two-Tone Studio Preview of Complete Assembly
    tmp_dir = os.path.join(previews_dir, "_tmp_asm")
    os.makedirs(tmp_dir, exist_ok=True)
    try:
        for fname, sh in [
            ("asm_front.stl", front_asm), ("asm_back.stl", back_asm), ("asm_accents.stl", accents_asm),
            ("asm_bolts.stl", virtual_hw["hw_m6_bolts_core"]), ("asm_display.stl", virtual_hw["hw_display_5in"]),
            ("asm_hat.stl", virtual_hw["hw_rainbow_hat"]), ("asm_cam.stl", virtual_hw["hw_camera_ov5645"]),
        ]:
            m = Mesh.Mesh()
            m.addFacets(sh.tessellate(0.05))
            m.write(os.path.join(tmp_dir, fname))
        render_assembled_studio_preview(tmp_dir, os.path.join(previews_dir, "diagnostic_views_assembly.png"))
    finally:
        for fn in os.listdir(tmp_dir):
            try:
                os.remove(os.path.join(tmp_dir, fn))
            except OSError:
                pass
        try:
            os.rmdir(tmp_dir)
        except OSError:
            pass


if __name__ == "__main__":
    main()
