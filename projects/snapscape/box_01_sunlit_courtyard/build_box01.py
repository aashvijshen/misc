#!/usr/bin/env python3
"""Snapscape — Box 01: Sunlit Courtyard (v2 Petite Edition — 8x3mm Magnets).

Builds all 100% support-free Bambu Lab A1 parts for Box 01 (v2 Ultra-Petite Scale):
  1. Armless Fluted Amphora Bud Vase (Lemon Yellow, 45 mm tall, contour Fuzzy Skin)
     + compact 26.3 mm 2-magnet slide-in sled + 3-hole dried-flower stem frog
  2. Ribbed Tapered Bud Vase (Terracotta, 43 mm tall, contour Fuzzy Skin)
     + snap-in Cobalt Rim Collar + slide-in sled + stem frog
  3. Wavy-Scalloped Rectangular Mini Photo Frame (52 x 62 x 7.6 mm, clean 30 x 40 mm
     rectangular window for 35 x 45 mm passport/mini prints, Lemon Yellow front + Cobalt back,
     2x trapped 8x3mm magnets) + Matching Mini Caption Plaque (38 x 12.6 mm, 2x 8x3mm magnets)
  4. Sculptural Ribbed Arch Gravity Marble-Pinch Note Holder (38 x 38 x 16.4 mm,
     Lemon Yellow front + Chalk White back, dual 8 mm ball 18-deg chambers + 2x upper 8x3mm magnets)
  5. Snapscape Fit-Test Calibration Coupon (tests 8x3mm magnet clearances, 0.40mm rear-skin pull,
     Ø8.4mm dried-floral bore, and 1.30mm photo slot)

Runs mandatory post-Maker's-Mark OpenCASCADE Boolean collision checks across every mating
assembly and 3-position kinematic ball travel, exports local STLs + consolidated 4-plate
`box_01_sunlit_courtyard_a1_plates.3mf`, and renders 4-view diagnostic & styled hero previews.
"""

import math
import os
import subprocess
import sys
import tempfile

for _fc_dir in ("/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib"):
    if os.path.isdir(_fc_dir) and _fc_dir not in sys.path:
        sys.path.append(_fc_dir)

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
SNAPSCAPE_DIR = os.path.dirname(PROJECT_DIR)
REPO_ROOT = os.path.dirname(os.path.dirname(SNAPSCAPE_DIR))
SHARED_DIR = os.path.join(SNAPSCAPE_DIR, "shared")
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")

for _p in (SHARED_DIR, TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD as App
import Mesh
import Part
from shapely.geometry import Point, box as shp_box
from shapely.ops import unary_union
from maker_mark import apply_maker_mark

import snapscape_hardware as hw
from bambu_3mf_packager import CERAMIC_FUZZY_VASE, ZERO_SUPPORT_SMOOTH, pack_bambu_3mf

PARTS_DIR = os.path.join(PROJECT_DIR, "parts")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
OUT_3MF = os.path.join(PROJECT_DIR, "box_01_sunlit_courtyard_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")
OUT_DIAG = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
OUT_HERO = os.path.join(PREVIEWS_DIR, "box01_hero_assembly.png")

# Box 01 Sunlit Courtyard Palette (4 Bambu Matte PLA Spools)
FILAMENTS = [
    {"id": 1, "name": "Matte Lemon Yellow (Amphora, Mini Frame, Note Arch)", "hex": "#F2D24B"},
    {"id": 2, "name": "Matte Terracotta Clay (Ribbed Vase)",                  "hex": "#C86446"},
    {"id": 3, "name": "Matte Cobalt Blue (Frame Back, Collar, Plaque Back)",  "hex": "#2354A6"},
    {"id": 4, "name": "Matte Chalk White (Sleds, Stem Frogs, Arch Back, Coupon)", "hex": "#F1EDE4"},
]

# Shared Petite Bud Vase Sled Parameters (2x 8x3 mm N52 magnets, fits below amphora neck!)
VASE_SLED_CH_W = 12.20
VASE_SLED_CH_D = 4.00
VASE_SLED_STRAIGHT_H = 26.80
VASE_SLED_LEN = 26.30
VASE_MAGNET_ZS = (8.2, 20.0)


# ==============================================================================
# UTILITY HELPERS
# ==============================================================================
def assert_no_collision(shape_a, shape_b, label, tol_mm3=1e-4):
    """Mandatory OpenCASCADE Boolean intersection check (GEMINI.md Rule #2)."""
    inter = shape_a.common(shape_b)
    vol = float(inter.Volume)
    assert vol <= tol_mm3, f"COLLISION DETECTED [{label}]: {vol:.4f} mm^3!"
    print(f"  [COLLISION OK] {label:58s} -> {vol:.4f} mm^3")


def export_watertight_stl(shape, stl_path, deflection=0.030):
    """Tessellate FreeCAD B-Rep solid -> binary STL and verify strict watertight manifoldness."""
    assert shape.isValid(), f"Invalid B-Rep solid before export: {stl_path}"
    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    assert mesh.isSolid(), f"Exported STL is NOT watertight/solid: {stl_path}"
    assert not mesh.hasNonManifolds(), f"Non-manifold edges detected in STL: {stl_path}"
    mesh.write(stl_path)
    bb = shape.BoundBox
    print(
        f"  [EXPORTED] {os.path.basename(stl_path):32s} | "
        f"{bb.XLength:5.1f} x {bb.YLength:5.1f} x {bb.ZLength:5.1f} mm | "
        f"{shape.Volume / 1000.0:5.2f} cm^3 | facets={mesh.CountFacets:,}"
    )
    return mesh


def make_fluted_loft(z_r_amp_table, center_y, n_flutes, n_pts=144):
    """Build a smooth watertight fluted solid lofted across (z, base_radius, flute_amp) sections."""
    wires = []
    for z, r_base, amp in z_r_amp_table:
        pts = []
        for i in range(n_pts):
            ang = 2.0 * math.pi * i / float(n_pts)
            r = r_base + amp * math.cos(n_flutes * ang)
            pts.append(App.Vector(r * math.cos(ang), center_y + r * math.sin(ang), z))
        bs = Part.BSplineCurve()
        bs.interpolate(pts, PeriodicFlag=True)
        wires.append(Part.Wire([bs.toShape()]))
    return Part.makeLoft(wires, True, False)


def slice_flat_rear(shape, y_back=0.0):
    """Slice away everything at Y < y_back to leave a flush flat rear mounting plane."""
    bb = shape.BoundBox
    cutter = Part.makeBox(
        bb.XLength + 30.0,
        abs(bb.YMin - y_back) + 25.0,
        bb.ZLength + 30.0,
        App.Vector(bb.XMin - 15.0, y_back - (abs(bb.YMin - y_back) + 25.0), bb.ZMin - 15.0),
    )
    res = shape.cut(cutter)
    assert res.isValid(), "Flat rear slice produced invalid solid!"
    return res


def make_rounded_rect_face(w, h, r, cx=0.0, cy=0.0, z=0.0):
    """Create a 2D rounded-rectangle Part.Face in XY centered at (cx, cy, z)."""
    hw_x = 0.5 * w
    hw_y = 0.5 * h
    r = min(r, hw_x - 0.1, hw_y - 0.1)
    if r <= 1e-4:
        pts = [
            App.Vector(cx - hw_x, cy - hw_y, z),
            App.Vector(cx + hw_x, cy - hw_y, z),
            App.Vector(cx + hw_x, cy + hw_y, z),
            App.Vector(cx - hw_x, cy + hw_y, z),
            App.Vector(cx - hw_x, cy - hw_y, z),
        ]
        return Part.Face(Part.makePolygon(pts))

    p1 = App.Vector(cx - hw_x + r, cy - hw_y, z)
    p2 = App.Vector(cx + hw_x - r, cy - hw_y, z)
    p3 = App.Vector(cx + hw_x, cy - hw_y + r, z)
    p4 = App.Vector(cx + hw_x, cy + hw_y - r, z)
    p5 = App.Vector(cx + hw_x - r, cy + hw_y, z)
    p6 = App.Vector(cx - hw_x + r, cy + hw_y, z)
    p7 = App.Vector(cx - hw_x, cy + hw_y - r, z)
    p8 = App.Vector(cx - hw_x, cy - hw_y + r, z)

    s2 = math.sqrt(0.5)
    m_br = App.Vector(cx + hw_x - r + r * s2, cy - hw_y + r - r * s2, z)
    m_tr = App.Vector(cx + hw_x - r + r * s2, cy + hw_y - r + r * s2, z)
    m_tl = App.Vector(cx - hw_x + r - r * s2, cy + hw_y - r + r * s2, z)
    m_bl = App.Vector(cx - hw_x + r - r * s2, cy - hw_y + r - r * s2, z)

    edges = [
        Part.makeLine(p1, p2),
        Part.Arc(p2, m_br, p3).toShape(),
        Part.makeLine(p3, p4),
        Part.Arc(p4, m_tr, p5).toShape(),
        Part.makeLine(p5, p6),
        Part.Arc(p6, m_tl, p7).toShape(),
        Part.makeLine(p7, p8),
        Part.Arc(p8, m_bl, p1).toShape(),
    ]
    return Part.Face(Part.Wire(edges))


def make_scalloped_rect_face(w, h, lobe_r=4.6, n_x=6, n_y=7, z=0.0):
    """Build a crisp wavy-scalloped rectangular frame silhouette in XY centered at (0, 0, z).

    Creates convex scalloped lobes anchored cleanly at all 4 corners (like boutique Italian
    ceramic frames) with exact outer bounds w x h and smooth 1.5-1.7 mm valley dips.
    """
    cx_max = 0.5 * w - lobe_r
    cy_max = 0.5 * h - lobe_r
    parts = [shp_box(-cx_max, -cy_max, cx_max, cy_max)]

    for i in range(n_x + 1):
        x = -cx_max + 2.0 * cx_max * (i / float(n_x))
        parts.append(Point(x, -cy_max).buffer(lobe_r, quad_segs=18))
        parts.append(Point(x, cy_max).buffer(lobe_r, quad_segs=18))
    for j in range(1, n_y):
        y = -cy_max + 2.0 * cy_max * (j / float(n_y))
        parts.append(Point(-cx_max, y).buffer(lobe_r, quad_segs=18))
        parts.append(Point(cx_max, y).buffer(lobe_r, quad_segs=18))

    poly = unary_union(parts).simplify(0.02, preserve_topology=True)
    coords = list(poly.exterior.coords)
    pts = [App.Vector(float(x), float(y), z) for x, y in coords]
    if (pts[0] - pts[-1]).Length > 1e-6:
        pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts))


# ==============================================================================
# PIECE 1: ULTRA-PETITE ARMLESS FLUTED AMPHORA BUD VASE (Lemon Yellow, 45 mm)
# ==============================================================================
def build_amphora_vase():
    """Thumb-sized armless fluted lemon-yellow amphora bud vase for dried baby's breath."""
    y_c = 7.20
    y_bore = 10.20
    h_total = 45.00

    # All slopes < 24 deg -> 100% support-free! Flat rear width >= 16.6 mm across Z=0..27 mm
    profile = [
        (0.0,  11.00, 0.00),
        (0.8,  11.30, 0.12),
        (4.0,  12.20, 0.42),
        (10.0, 13.40, 0.65),
        (17.5, 13.90, 0.72),  # lush petite amphora belly
        (23.5, 12.80, 0.65),
        (28.0, 11.40, 0.48),
        (33.0,  9.70, 0.28),
        (36.8,  9.20, 0.18),  # graceful pinched neck (safely above 32.9mm sled peak!)
        (40.5,  9.60, 0.14),
        (43.8, 10.35, 0.10),
        (45.0, 10.10, 0.00),  # softly beveled lip
    ]
    body = make_fluted_loft(profile, center_y=y_c, n_flutes=14, n_pts=144)
    body = slice_flat_rear(body, y_back=0.0)

    # Cut Ø8.40 mm dried-floral bore (floor at Z=5.5 mm -> 39.5 mm deep stem chamber!)
    bore_floor_z = 5.50
    bore = Part.makeCylinder(
        0.5 * hw.VASE_BORE_DIA,
        h_total - bore_floor_z + 2.0,
        App.Vector(0.0, y_bore, bore_floor_z),
        App.Vector(0, 0, 1),
    )
    entry_ch = Part.makeCone(
        0.5 * hw.VASE_BORE_DIA,
        0.5 * hw.VASE_BORE_DIA + 0.9,
        0.9,
        App.Vector(0.0, y_bore, h_total - 0.8),
        App.Vector(0, 0, 1),
    )
    body = body.cut(bore).cut(entry_ch)

    # Internal vertical magnet-sled channel behind 0.42 mm smooth rear skin
    sled_cut = hw.make_vase_sled_channel_cut(
        channel_w=VASE_SLED_CH_W,
        channel_d=VASE_SLED_CH_D,
        straight_h=VASE_SLED_STRAIGHT_H,
        rear_skin=hw.REAR_SKIN_VERT,
        y_back=0.0,
    )
    body = body.cut(sled_cut)

    # Maker's Mark on solid front pad of Z=0 underside (clear of Y=0.42..4.42 sled slot)
    body = apply_maker_mark(
        body,
        mode="subtractive",
        origin=(0.0, 11.4, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=12.0,
        depth_mm=0.40,
    )
    assert body.isValid(), "Petite amphora vase B-Rep invalid!"
    return body, {"y_bore": y_bore, "bore_floor_z": bore_floor_z, "h_total": h_total}


# ==============================================================================
# PIECE 2: ULTRA-PETITE RIBBED TERRACOTTA BUD VASE + COBALT RIM COLLAR (43 mm)
# ==============================================================================
def build_ribbed_vase_and_collar():
    """Thumb-sized terracotta vertically ribbed tapered bud vase + Cobalt Blue rim collar."""
    y_c = 7.40
    y_bore = 10.20
    h_total = 43.00
    collar_rabbet_dia = 12.20
    collar_rabbet_depth = 2.80

    profile = [
        (0.0,  11.10, 0.00),
        (0.6,  11.45, 0.00),
        (4.2,  13.30, 0.00),  # faceted ~31 deg plinth shoulder -> 0 supports
        (5.4,  13.20, 0.54),
        (12.0, 12.70, 0.58),
        (22.0, 11.95, 0.58),
        (33.0, 11.15, 0.54),
        (40.8, 10.60, 0.36),
        (42.4, 10.50, 0.08),
        (43.0, 10.30, 0.00),
    ]
    vase = make_fluted_loft(profile, center_y=y_c, n_flutes=18, n_pts=162)
    vase = slice_flat_rear(vase, y_back=0.0)

    bore_floor_z = 5.50
    bore = Part.makeCylinder(
        0.5 * hw.VASE_BORE_DIA,
        h_total - bore_floor_z + 2.0,
        App.Vector(0.0, y_bore, bore_floor_z),
        App.Vector(0, 0, 1),
    )
    rabbet = Part.makeCylinder(
        0.5 * collar_rabbet_dia,
        collar_rabbet_depth + 1.0,
        App.Vector(0.0, y_bore, h_total - collar_rabbet_depth),
        App.Vector(0, 0, 1),
    )
    vase = vase.cut(bore).cut(rabbet)

    sled_cut = hw.make_vase_sled_channel_cut(
        channel_w=VASE_SLED_CH_W,
        channel_d=VASE_SLED_CH_D,
        straight_h=VASE_SLED_STRAIGHT_H,
        rear_skin=hw.REAR_SKIN_VERT,
        y_back=0.0,
    )
    vase = vase.cut(sled_cut)

    vase = apply_maker_mark(
        vase,
        mode="subtractive",
        origin=(0.0, 11.6, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=12.0,
        depth_mm=0.40,
    )
    assert vase.isValid(), "Petite ribbed vase B-Rep invalid!"

    # Snap-in Cobalt Rim Collar (prints lip down at Z=0, skirt rising +Z)
    skirt_od = collar_rabbet_dia - 2.0 * hw.SNAP_CLEARANCE  # 11.90 mm
    skirt_h = collar_rabbet_depth - 0.25                    # 2.55 mm
    lip_od = 14.00
    lip_h = 1.20

    lip_cyl = Part.makeCylinder(0.5 * lip_od, lip_h, App.Vector(0, 0, 0), App.Vector(0, 0, 1))
    skirt_cyl = Part.makeCylinder(0.5 * skirt_od, skirt_h, App.Vector(0, 0, lip_h), App.Vector(0, 0, 1))
    collar = lip_cyl.fuse(skirt_cyl)
    collar = collar.cut(
        Part.makeCylinder(0.5 * hw.VASE_BORE_DIA, lip_h + skirt_h + 2.0, App.Vector(0, 0, -1.0), App.Vector(0, 0, 1))
    )
    assert collar.isValid(), "Petite cobalt collar B-Rep invalid!"

    return vase, collar, {
        "y_bore": y_bore,
        "bore_floor_z": bore_floor_z,
        "h_total": h_total,
        "lip_h": lip_h,
        "skirt_h": skirt_h,
    }


# ==============================================================================
# PIECE 3: WAVY-SCALLOPED RECTANGULAR MINI PHOTO FRAME + CAPTION PLAQUE
# ==============================================================================
def build_mini_frame_and_plaque():
    """2-part zero-support Wavy Rectangular Mini Photo Frame (35x45mm photo) + Mini Plaque.

    Clean rectangular 30 x 40 mm window with zero arch void / zero corner clipping, framed by
    a cheerful scalloped outer edge in Lemon Yellow backed by a Cobalt Blue shadow silhouette.
    """
    # --- A. WAVY-SCALLOPED RECTANGULAR MINI PHOTO FRAME ---
    fw, fh = 52.00, 62.00
    back_base_t = 1.60
    back_total_t = hw.REAR_SKIN_HORIZ + hw.MAGNET_POCKET_DEPTH  # 3.65 mm
    slot_t = hw.MINI_SLOT_T                                     # 1.30 mm
    bezel_t = 2.65
    asm_total_t = back_total_t + slot_t + bezel_t               # 7.60 mm

    plateau_w, plateau_h = 44.00, 54.00
    well_w, well_h = plateau_w + 0.40, plateau_h + 0.40         # 44.40 x 54.40 mm
    # 2x 8x3 mm magnets balanced on horizontal centerline (19.75mm clear center for 15mm Maker's Mark!)
    magnet_xy = [(-14.0, 0.0), (14.0, 0.0)]
    pin_xy = [(-20.4, -25.0), (20.4, -25.0), (-20.4, 25.0), (20.4, 25.0)]
    pin_dia = 2.00
    pin_hole_dia = pin_dia + 2.0 * hw.SNAP_CLEARANCE            # 2.30 mm
    pin_h = 1.65

    # 1. Cobalt Backing Plate (prints rear-skin down at Z=0!)
    base_flange = make_scalloped_rect_face(fw - 0.4, fh - 0.4, lobe_r=4.5, n_x=6, n_y=7, z=0.0).extrude(
        App.Vector(0, 0, back_base_t)
    )
    plateau = make_rounded_rect_face(plateau_w, plateau_h, 2.0, z=back_base_t).extrude(
        App.Vector(0, 0, back_total_t - back_base_t)
    )
    frame_back = base_flange.fuse(plateau)

    for px, py in pin_xy:
        frame_back = frame_back.fuse(
            Part.makeCylinder(0.5 * pin_dia, pin_h, App.Vector(px, py, back_total_t), App.Vector(0, 0, 1))
        )
    for mx, my in magnet_xy:
        frame_back = frame_back.cut(hw.make_flat_magnet_pocket(mx, my, z_bottom=hw.REAR_SKIN_HORIZ))

    # Top thumb-push removal notch (R=6.2 mm at Y = +fh/2)
    thumb = Part.makeCylinder(6.2, back_total_t + 2.0, App.Vector(0.0, 0.5 * fh, -1.0), App.Vector(0, 0, 1))
    frame_back = frame_back.cut(thumb)

    # Maker's Mark centered on Z=0 rear face between the 2 magnets
    frame_back = apply_maker_mark(
        frame_back,
        mode="subtractive",
        origin=(0.0, 0.0, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=15.0,
        depth_mm=0.40,
    )
    assert frame_back.isValid(), "Mini frame back B-Rep invalid!"

    # 2. Lemon-Yellow Wavy Rectangular Front Bezel (Z_asm in [1.75 .. 7.60 mm])
    skirt_z0 = back_base_t + 0.15  # 1.75 mm
    front_block = make_scalloped_rect_face(fw, fh, lobe_r=4.6, n_x=6, n_y=7, z=skirt_z0).extrude(
        App.Vector(0, 0, asm_total_t - skirt_z0)
    )
    well_cut = make_rounded_rect_face(well_w, well_h, 2.2, z=skirt_z0 - 0.5).extrude(
        App.Vector(0, 0, back_total_t - skirt_z0 + 0.5)
    )
    frame_front = front_block.cut(well_cut)

    # Top slide-in rectangular photo slot (36.2 x 46.2 x 1.30 mm, exits cleanly through top edge!)
    slot_y_bot = -23.60
    slot_box = Part.makeBox(
        hw.MINI_SLOT_W,
        0.5 * fh - slot_y_bot + 2.0,
        slot_t + 0.20,
        App.Vector(-0.5 * hw.MINI_SLOT_W, slot_y_bot, back_total_t - 0.10),
    )
    frame_front = frame_front.cut(slot_box)

    # Clean rectangular photo window (30.0 x 40.0 mm, gentle 0.8 mm corner radius, zero corner clipping!)
    win_through = make_rounded_rect_face(
        hw.MINI_WIN_W, hw.MINI_WIN_H, 0.8, cx=0.0, cy=-0.5, z=back_total_t - 0.5
    ).extrude(App.Vector(0, 0, asm_total_t - back_total_t + 2.0))
    frame_front = frame_front.cut(win_through)

    # Subtle 0.80 mm deep stepped rectangular gallery reveal around the window
    win_step = make_rounded_rect_face(
        hw.MINI_WIN_W + 3.6, hw.MINI_WIN_H + 3.6, 1.2, cx=0.0, cy=-0.5, z=asm_total_t - 0.80
    ).extrude(App.Vector(0, 0, 1.6))
    frame_front = frame_front.cut(win_step)

    # 4x mating pin holes (depth pin_h + 0.35 = 2.00 mm -> stops at Z=5.65 mm, leaving 1.95 mm solid front!)
    for px, py in pin_xy:
        frame_front = frame_front.cut(
            Part.makeCylinder(
                0.5 * pin_hole_dia,
                pin_h + 0.35,
                App.Vector(px, py, back_total_t - 0.2),
                App.Vector(0, 0, 1),
            )
        )
    assert frame_front.isValid(), "Mini frame front B-Rep invalid!"

    # Print pose for front bezel: front face flat down on Z=0 Textured PEI!
    frame_front_print = frame_front.copy()
    frame_front_print.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    frame_front_print.translate(App.Vector(0, 0, -frame_front_print.BoundBox.ZMin))

    # --- B. MATCHING MINI CAPTION PLAQUE (38.0 x 12.6 x 5.8 mm) ---
    pw, ph = 38.00, 12.60
    p_back_base_t = 1.40
    p_back_total_t = back_total_t  # 3.65 mm
    p_asm_total_t = 5.90
    p_plat_w, p_plat_h = 33.60, 9.20
    p_mag_xs = (-10.6, 10.6)       # 12.95 mm clear gap in center for 10.5 mm Maker's Mark
    p_pin_xs = (-15.8, 15.8)

    pb_base = make_rounded_rect_face(pw - 0.5, ph - 0.5, 1.8).extrude(App.Vector(0, 0, p_back_base_t))
    pb_plat = make_rounded_rect_face(p_plat_w, p_plat_h, 1.2, z=p_back_base_t).extrude(
        App.Vector(0, 0, p_back_total_t - p_back_base_t)
    )
    plaque_back = pb_base.fuse(pb_plat)
    for px in p_pin_xs:
        plaque_back = plaque_back.fuse(
            Part.makeCylinder(0.95, 1.00, App.Vector(px, 0.0, p_back_total_t), App.Vector(0, 0, 1))
        )
    for mx in p_mag_xs:
        plaque_back = plaque_back.cut(hw.make_flat_magnet_pocket(mx, 0.0, z_bottom=hw.REAR_SKIN_HORIZ))

    plaque_back = apply_maker_mark(
        plaque_back,
        mode="subtractive",
        origin=(0.0, 0.0, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=10.5,
        depth_mm=0.40,
    )
    assert plaque_back.isValid(), "Mini plaque back B-Rep invalid!"

    pf_z0 = p_back_base_t + 0.15
    pf_block = make_rounded_rect_face(pw, ph, 2.0, z=pf_z0).extrude(App.Vector(0, 0, p_asm_total_t - pf_z0))
    pf_well = make_rounded_rect_face(p_plat_w + 0.40, p_plat_h + 0.40, 1.4, z=pf_z0 - 0.5).extrude(
        App.Vector(0, 0, p_back_total_t - pf_z0 + 0.5)
    )
    plaque_front = pf_block.cut(pf_well)
    pf_field = make_rounded_rect_face(pw - 5.2, ph - 4.4, 0.8, z=p_asm_total_t - 0.55).extrude(App.Vector(0, 0, 1.2))
    plaque_front = plaque_front.cut(pf_field)
    for px in p_pin_xs:
        plaque_front = plaque_front.cut(
            Part.makeCylinder(1.10, 1.25, App.Vector(px, 0.0, p_back_total_t - 0.2), App.Vector(0, 0, 1))
        )
    assert plaque_front.isValid(), "Mini plaque front B-Rep invalid!"

    plaque_front_print = plaque_front.copy()
    plaque_front_print.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    plaque_front_print.translate(App.Vector(0, 0, -plaque_front_print.BoundBox.ZMin))

    meta = {
        "back_total_t": back_total_t,
        "slot_t": slot_t,
        "slot_y_bot": slot_y_bot,
        "magnet_xy": magnet_xy,
        "p_mag_xs": p_mag_xs,
    }
    return (
        frame_front,
        frame_front_print,
        frame_back,
        plaque_front,
        plaque_front_print,
        plaque_back,
        meta,
    )


# ==============================================================================
# PIECE 4: ULTRA-PETITE RIBBED ARCH GRAVITY NOTE HOLDER (38 x 38 x 16.4 mm)
# ==============================================================================
def _make_arch_2d_face(r_out, r_in, leg_h, z=0.0):
    n = 84
    pts = [
        App.Vector(r_in, 0.0, z),
        App.Vector(r_out, 0.0, z),
        App.Vector(r_out, leg_h, z),
    ]
    for i in range(1, n):
        ang = math.pi * i / float(n)
        pts.append(App.Vector(r_out * math.cos(ang), leg_h + r_out * math.sin(ang), z))
    pts.extend([
        App.Vector(-r_out, leg_h, z),
        App.Vector(-r_out, 0.0, z),
        App.Vector(-r_in, 0.0, z),
        App.Vector(-r_in, leg_h, z),
    ])
    for i in range(1, n):
        ang = math.pi * (1.0 - i / float(n))
        pts.append(App.Vector(r_in * math.cos(ang), leg_h + r_in * math.sin(ang), z))
    pts.append(App.Vector(r_in, leg_h, z))
    pts.append(App.Vector(r_in, 0.0, z))
    return Part.Face(Part.makePolygon(pts))


def build_marble_pinch_arch():
    """Petite 38 x 38 x 16.4 mm Ribbed Arch Gravity Marble-Pinch Note Holder (2x 8x3mm magnets)."""
    r_out = 19.00
    r_in = 7.00
    leg_h = 19.00
    back_t = hw.REAR_SKIN_HORIZ + hw.MAGNET_POCKET_DEPTH  # 3.65 mm
    front_total_z = 16.40

    # 2x 8x3 mm magnets placed high in arch shoulders (±62 deg from vertical, R_mid=13.0 mm)
    mag_xy = [(-11.48, 25.10), (11.48, 25.10)]
    # 4x snap-fit pins clear of magnets, ball chambers (X in ±[8.7..17.3], Y in [0..19.2]), and crown logo
    pin_xy = [(-17.2, 19.6), (17.2, 19.6), (-6.4, 31.2), (6.4, 31.2)]
    pin_dia = 2.00
    pin_hole_dia = pin_dia + 2.0 * hw.SNAP_CLEARANCE      # 2.30 mm
    pin_h = 2.00

    # 1. Backplate (Chalk White, Z=0 flat rear skin)
    arch_back = _make_arch_2d_face(r_out - 0.25, r_in + 0.25, leg_h, z=0.0).extrude(App.Vector(0, 0, back_t))
    for px, py in pin_xy:
        arch_back = arch_back.fuse(
            Part.makeCylinder(0.5 * pin_dia, pin_h, App.Vector(px, py, back_t), App.Vector(0, 0, 1))
        )
    for mx, my in mag_xy:
        arch_back = arch_back.cut(hw.make_flat_magnet_pocket(mx, my, z_bottom=hw.REAR_SKIN_HORIZ))

    # Maker's Mark centered on Z=0 arch crown (X=0, Y=32.5 mm)
    arch_back = apply_maker_mark(
        arch_back,
        mode="subtractive",
        origin=(0.0, 32.5, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=11.0,
        depth_mm=0.40,
    )
    assert arch_back.isValid(), "Petite note arch backplate B-Rep invalid!"

    # 2. Sculpted 3-Rib Front Arch (Lemon Yellow)
    rib_base_z = front_total_z - 1.40  # 15.00 mm (keeps >= 1.1 mm solid wall even at top ramp corner!)
    arch_front = _make_arch_2d_face(r_out, r_in, leg_h, z=back_t).extrude(App.Vector(0, 0, rib_base_z - back_t))

    rib_bands = [
        (7.2,  10.5),
        (11.3, 14.6),
        (15.4, 18.8),
    ]
    for r0, r1 in rib_bands:
        f_bot = _make_arch_2d_face(r1, r0, leg_h, z=rib_base_z - 0.15)
        f_mid = _make_arch_2d_face(r1 - 0.22, r0 + 0.22, leg_h, z=rib_base_z + 0.80)
        f_top = _make_arch_2d_face(r1 - 0.72, r0 + 0.72, leg_h, z=front_total_z)
        rib_sol = Part.makeLoft([f_bot.OuterWire, f_mid.OuterWire, f_top.OuterWire], True, True)
        arch_front = arch_front.fuse(rib_sol)

    # Dual symmetric 18-deg gravity ball chambers inside BOTH legs (X_c = ±13.0 mm)
    ramp_deg = 18.0
    tan_a = math.tan(math.radians(ramp_deg))
    cos_a = math.cos(math.radians(ramp_deg))
    r_ball = 0.5 * hw.STEEL_BALL_DIA  # 4.00 mm

    y_rest = 8.20
    z_ramp_rest = (back_t + r_ball) + (r_ball / cos_a) + 0.12  # 11.98 mm
    y_ramp_bot = 4.00
    y_ramp_top = 13.80  # accommodates paper up to 1.82 mm thick; z_ramp_top = 13.80 mm -> 1.20mm valley wall!
    z_ramp_bot = z_ramp_rest - (y_rest - y_ramp_bot) * tan_a   # 10.61 mm (gap=6.96mm < 8.0mm -> trapped!)
    z_ramp_top = z_ramp_rest + (y_ramp_top - y_rest) * tan_a   # 13.80 mm
    y_ceiling = 18.40

    ch_w = hw.STEEL_BALL_DIA + 0.60  # 8.60 mm wide channel (+0.30 mm/side -> 1.70 mm leg walls!)
    slot_t = 1.40

    for x_leg in (-13.0, 13.0):
        yz_pts = [
            App.Vector(x_leg - 0.5 * ch_w, -0.5, back_t - 0.15),
            App.Vector(x_leg - 0.5 * ch_w, -0.5, back_t + slot_t + 0.9),
            App.Vector(x_leg - 0.5 * ch_w, 1.0,  back_t + slot_t),
            App.Vector(x_leg - 0.5 * ch_w, y_ramp_bot, back_t + slot_t),
            App.Vector(x_leg - 0.5 * ch_w, y_ramp_bot, z_ramp_bot),
            App.Vector(x_leg - 0.5 * ch_w, y_ramp_top, z_ramp_top),
            App.Vector(x_leg - 0.5 * ch_w, y_ceiling,  z_ramp_top),
            App.Vector(x_leg - 0.5 * ch_w, y_ceiling,  back_t - 0.15),
            App.Vector(x_leg - 0.5 * ch_w, -0.5, back_t - 0.15),
        ]
        ch_solid = Part.Face(Part.makePolygon(yz_pts)).extrude(App.Vector(ch_w, 0.0, 0.0))
        arch_front = arch_front.cut(ch_solid)

    for px, py in pin_xy:
        arch_front = arch_front.cut(
            Part.makeCylinder(0.5 * pin_hole_dia, pin_h + 0.40, App.Vector(px, py, back_t - 0.2), App.Vector(0, 0, 1))
        )

    assert arch_front.isValid(), "Petite note arch front B-Rep invalid!"

    arch_front_print = arch_front.copy()
    arch_front_print.translate(App.Vector(0.0, 0.0, -back_t))

    meta = {
        "back_t": back_t,
        "mag_xy": mag_xy,
        "y_rest": y_rest,
        "z_ramp_rest": z_ramp_rest,
        "tan_a": tan_a,
        "cos_a": cos_a,
        "r_ball": r_ball,
        "leg_xs": (-13.0, 13.0),
    }
    return arch_front, arch_front_print, arch_back, meta


# ==============================================================================
# PIECE 5: COMPACT SNAPSCAPE FIT-TEST CALIBRATION COUPON (68 x 18 x 4.8 mm)
# ==============================================================================
def build_fit_test_coupon():
    """8-minute calibration strip testing 4x 8x3mm magnet clearances, Ø8.4mm bore & 1.30mm photo slot."""
    cw, ch, ct = 68.0, 18.0, 4.8
    body = make_rounded_rect_face(cw, ch, 2.2, cx=0.0, cy=0.0, z=0.0).extrude(App.Vector(0, 0, ct))

    clearances = (0.10, 0.20, 0.25, 0.35)
    xs = (-25.0, -13.5, -2.0, 9.5)
    for x, cl in zip(xs, clearances):
        dia = hw.MAGNET_DIA + cl
        pkt = Part.makeCylinder(0.5 * dia, ct + 1.0, App.Vector(x, 0.0, hw.REAR_SKIN_HORIZ), App.Vector(0, 0, 1))
        body = body.cut(pkt)

    # Ø8.40 mm dried-floral bore / mini stem-frog gauge hole
    bore_hole = Part.makeCylinder(0.5 * hw.VASE_BORE_DIA, ct + 2.0, App.Vector(22.5, 0.0, -1.0), App.Vector(0, 0, 1))
    body = body.cut(bore_hole)

    # 1.30 mm mini photo slide-slot notch
    slot = Part.makeBox(7.0, hw.MINI_SLOT_T, ct + 2.0, App.Vector(0.5 * cw - 5.5, -0.5 * hw.MINI_SLOT_T, -1.0))
    body = body.cut(slot)

    assert body.isValid(), "Petite fit-test coupon B-Rep invalid!"
    return body


# ==============================================================================
# WYSIWYG BLENDER DIAGNOSTIC 4-VIEW & HERO ASSEMBLY RENDERER
# ==============================================================================
def _flat_to_wall_pose(shape_asm, loc_x, loc_z):
    s = shape_asm.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    s.translate(App.Vector(loc_x, 0.0, loc_z))
    return s


def _vase_to_wall_pose(shape_vase, loc_x, loc_z):
    s = shape_vase.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 180.0)
    s.translate(App.Vector(loc_x, 0.0, loc_z))
    return s


def render_box01_previews(assembled_meshes, out_diag, out_hero):
    os.makedirs(os.path.dirname(out_diag), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="box01_v2_preview_") as tmp_mesh_dir:
        manifest = []
        for idx, (name, shp, mat_key) in enumerate(assembled_meshes):
            fp = os.path.join(tmp_mesh_dir, f"m_{idx:02d}_{name}.stl")
            m = Mesh.Mesh()
            m.addFacets(shp.tessellate(0.04))
            m.write(fp)
            manifest.append((fp, name, mat_key))

        blender_script = f"""
import bpy, math, mathutils, os, shutil
from PIL import Image, ImageDraw, ImageFont

MANIFEST = {repr(manifest)}
OUT_DIAG = {repr(out_diag)}
OUT_HERO = {repr(out_hero)}

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, rgba, rough=0.55, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

MATS = {{
    "lemon":  make_mat("LemonYellow", (0.95, 0.78, 0.14, 1.0), rough=0.58),
    "terra":  make_mat("Terracotta",  (0.76, 0.28, 0.15, 1.0), rough=0.62),
    "cobalt": make_mat("CobaltBlue",  (0.07, 0.22, 0.58, 1.0), rough=0.52),
    "chalk":  make_mat("ChalkWhite",  (0.95, 0.93, 0.88, 1.0), rough=0.58),
    "photo":  make_mat("MiniPhoto",   (0.97, 0.96, 0.94, 1.0), rough=0.22),
    "steel":  make_mat("FridgeWall",  (0.84, 0.85, 0.87, 1.0), rough=0.38, metallic=0.35),
}}

for fp, name, mk in MANIFEST:
    bpy.ops.wm.stl_import(filepath=fp)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.data.materials.append(MATS[mk])

# Clean brushed-steel mounting wall at Y = +0.1..+10.1 mm
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 5.2, 42.0))
wall = bpy.context.active_object
wall.name = "Backdrop"
wall.scale = (230.0, 10.0, 145.0)
wall.data.materials.append(MATS["steel"])

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 40
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 960
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 0.55

world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.97, 0.96, 0.94, 1.0)
bg.inputs["Strength"].default_value = 0.95

def add_area(name, energy, loc, target, size):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(lo)

add_area("Key",     18000.0, (170, -230, 190), (0, -8, 42), 140)
add_area("Fill",     6800.0, (-190, -180, 100), (0, -8, 42), 180)
add_area("BackKey", 10500.0, (100,  230, 140), (0,  0, 42), 150)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 52.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam_obj)
scene.camera = cam_obj

def aim_cam(loc, target):
    cam_obj.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam_obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# 1. Hero 3/4 Lifestyle Studio Shot
aim_cam((92.0, -225.0, 88.0), (0.0, -8.0, 42.0))
scene.render.filepath = OUT_HERO
bpy.ops.render.render(write_still=True)

# 2. 4-View Technical Diagnostic Sheet
bpy.data.objects.remove(wall, do_unlink=True)
scene.render.resolution_x = 800
scene.render.resolution_y = 600
scene.cycles.samples = 28

tmp_dir = os.path.join(os.path.dirname(OUT_DIAG), "_tmp_diag")
os.makedirs(tmp_dir, exist_ok=True)
views = [
    ("front.png", "FRONT (Mounted View)",             (0.0,   -245.0,  42.0), (0.0, -8.0, 42.0)),
    ("iso.png",   "3/4 ISOMETRIC",                    (130.0, -215.0, 112.0), (0.0, -8.0, 40.0)),
    ("side.png",  "SIDE PROFILE (Depth & Ribs)",      (250.0,  -22.0,  42.0), (0.0, -8.0, 42.0)),
    ("rear.png",  "REAR & UNDERSIDE (Maker's Marks)", (0.0,    230.0, -52.0), (0.0, -4.0, 38.0)),
]
for fname, _, cloc, ctgt in views:
    aim_cam(cloc, ctgt)
    scene.render.filepath = os.path.join(tmp_dir, fname)
    bpy.ops.render.render(write_still=True)

sheet = Image.new("RGB", (1600, 1200), (24, 26, 30))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
except Exception:
    font = ImageFont.load_default()

positions = [(0, 0), (800, 0), (0, 600), (800, 600)]
for (fname, label, _, _), (px, py) in zip(views, positions):
    im = Image.open(os.path.join(tmp_dir, fname))
    sheet.paste(im, (px, py))
    tw = int(draw.textlength(label, font=font))
    draw.rectangle([px + 12, py + 12, px + 32 + tw, py + 46], fill=(20, 22, 26))
    draw.text((px + 22, py + 17), label, fill=(242, 210, 75), font=font)

sheet.save(OUT_DIAG)
shutil.rmtree(tmp_dir, ignore_errors=True)
print("Rendered v2 diagnostic sheet & hero:", OUT_DIAG, OUT_HERO)
"""
        res = subprocess.run(["blender", "-b", "--python-expr", blender_script], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Blender preview render failed:\n{res.stdout}\n{res.stderr}")
    print(f"  [PREVIEWS OK] {out_diag} & {out_hero}")


# ==============================================================================
# MAIN BUILD, COLLISION VERIFICATION & 3MF EXPORT PIPELINE
# ==============================================================================
def main():
    os.makedirs(PARTS_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)

    # Clear stale v1 STLs in parts/ so only exact v2 meshes remain
    for old_f in os.listdir(PARTS_DIR):
        if old_f.endswith(".stl"):
            os.remove(os.path.join(PARTS_DIR, old_f))

    print("=" * 76)
    print("  SNAPSCAPE — BOX 01: SUNLIT COURTYARD (v2 PETITE · 8x3mm N52 MAGNETS)")
    print("=" * 76)

    # 1. Build all v2 CAD solids (with Maker's Marks applied BEFORE collision checks!)
    amphora, amp_meta = build_amphora_vase()
    ribbed, cobalt_collar_print, rib_meta = build_ribbed_vase_and_collar()
    vase_sled_print, _ = hw.build_vase_magnet_sled(
        channel_w=VASE_SLED_CH_W,
        channel_d=VASE_SLED_CH_D,
        sled_len=VASE_SLED_LEN,
        magnet_z_positions=VASE_MAGNET_ZS,
    )
    stem_frog_print, frog_meta = hw.build_stem_frog()
    (
        frame_front_asm,
        frame_front_print,
        frame_back_asm,
        plaque_front_asm,
        plaque_front_print,
        plaque_back_asm,
        frame_meta,
    ) = build_mini_frame_and_plaque()
    note_front_asm, note_front_print, note_back_asm, note_meta = build_marble_pinch_arch()
    fit_coupon = build_fit_test_coupon()

    # 2. MANDATORY OPENCASCADE BOOLEAN COLLISION & KINEMATIC VERIFICATION
    print("\n--- OpenCASCADE Boolean Collision & Kinematic Simulation ---")

    # 2A. Amphora Vase <-> Sled <-> 2x Dummy 8x3mm Magnets <-> Mini Stem Frog
    sled_installed = hw.sled_to_installed_transform(
        vase_sled_print, channel_d=VASE_SLED_CH_D, rear_skin=hw.REAR_SKIN_VERT, y_back=0.0
    )
    assert_no_collision(amphora, sled_installed, "Amphora Vase <-> Installed 8x3mm Magnet Sled")

    bb_sled = sled_installed.BoundBox
    y_mag_center = bb_sled.YMin + 0.5 * hw.MAGNET_THICK + 0.10
    for idx, zm in enumerate(VASE_MAGNET_ZS, 1):
        dm = hw.make_dummy_magnet((0.0, y_mag_center, zm), axis=(0, 1, 0))
        assert_no_collision(amphora, dm, f"Amphora Vase <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(sled_installed, dm, f"Vase Magnet Sled <-> Dummy 8x3mm Magnet #{idx}")

    frog_amp = stem_frog_print.copy()
    frog_amp.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
    frog_amp.translate(App.Vector(0.0, amp_meta["y_bore"], amp_meta["h_total"] + frog_meta["flange_h"] + 0.05))
    assert_no_collision(amphora, frog_amp, "Amphora Vase <-> Installed Mini Stem Frog")

    # 2B. Ribbed Terracotta Vase <-> Cobalt Collar <-> Sled <-> Mini Stem Frog
    assert_no_collision(ribbed, sled_installed, "Ribbed Terracotta Vase <-> Installed 8x3mm Magnet Sled")
    collar_installed = cobalt_collar_print.copy()
    collar_installed.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
    collar_installed.translate(App.Vector(0.0, rib_meta["y_bore"], rib_meta["h_total"] + rib_meta["lip_h"] + 0.05))
    assert_no_collision(ribbed, collar_installed, "Ribbed Terracotta Vase <-> Snap-In Cobalt Collar")

    frog_rib = stem_frog_print.copy()
    frog_rib.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
    frog_rib.translate(
        App.Vector(0.0, rib_meta["y_bore"], rib_meta["h_total"] + rib_meta["lip_h"] + frog_meta["flange_h"] + 0.05)
    )
    assert_no_collision(ribbed, frog_rib, "Ribbed Terracotta Vase <-> Installed Mini Stem Frog")
    assert_no_collision(collar_installed, frog_rib, "Cobalt Rim Collar <-> Installed Mini Stem Frog")

    # 2C. Wavy Rectangular Mini Photo Frame <-> Cobalt Backplate <-> 2x Magnets <-> Dummy 35x45mm Photo
    assert_no_collision(frame_front_asm, frame_back_asm, "Mini Frame Front <-> Cobalt Backplate")
    for idx, (mx, my) in enumerate(frame_meta["magnet_xy"], 1):
        dm = hw.make_dummy_magnet((mx, my, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(frame_back_asm, dm, f"Mini Frame Back <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(frame_front_asm, dm, f"Mini Frame Front <-> Dummy 8x3mm Magnet #{idx}")

    mini_photo = Part.makeBox(
        hw.MINI_PHOTO_W,
        hw.MINI_PHOTO_H,
        hw.MINI_PHOTO_THICK,
        App.Vector(-0.5 * hw.MINI_PHOTO_W, frame_meta["slot_y_bot"] + 0.6, frame_meta["back_total_t"] + 0.35),
    )
    assert_no_collision(frame_front_asm, mini_photo, "Mini Frame Front <-> Dummy 35x45mm Photo")
    assert_no_collision(frame_back_asm, mini_photo, "Mini Frame Back <-> Dummy 35x45mm Photo")

    # Mini Caption Plaque Front <-> Back <-> 2x 8x3mm Magnets
    assert_no_collision(plaque_front_asm, plaque_back_asm, "Mini Plaque Front <-> Cobalt Backplate")
    for idx, mx in enumerate(frame_meta["p_mag_xs"], 1):
        dm = hw.make_dummy_magnet((mx, 0.0, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(plaque_back_asm, dm, f"Mini Plaque Back <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(plaque_front_asm, dm, f"Mini Plaque Front <-> Dummy 8x3mm Magnet #{idx}")

    # 2D. Petite Marble-Pinch Note Arch <-> Backplate <-> 2x Magnets <-> 3-Position Ball Travel!
    assert_no_collision(note_front_asm, note_back_asm, "Note Arch Front <-> Magnetic Backplate")
    for idx, (mx, my) in enumerate(note_meta["mag_xy"], 1):
        dm = hw.make_dummy_magnet((mx, my, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(note_back_asm, dm, f"Note Arch Back <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(note_front_asm, dm, f"Note Arch Front <-> Dummy 8x3mm Magnet #{idx}")

    for paper_t, state_name in [
        (0.00, "Rest (No Paper)"),
        (0.20, "Pinching Receipt (0.20mm)"),
        (0.80, "Pinching Postcard (0.80mm)"),
    ]:
        y_b = note_meta["y_rest"] + paper_t / note_meta["tan_a"]
        z_b = note_meta["back_t"] + paper_t + note_meta["r_ball"] + 0.04
        for side_lbl, x_leg in [("L", -13.0), ("R", 13.0)]:
            ball = Part.makeSphere(note_meta["r_ball"], App.Vector(x_leg, y_b, z_b))
            assert_no_collision(note_front_asm, ball, f"Note Arch Front <-> 8mm Ball ({side_lbl}, {state_name})")
            assert_no_collision(note_back_asm, ball, f"Note Arch Back <-> 8mm Ball ({side_lbl}, {state_name})")

    # 3. Export Watertight Print-Ready Local STLs
    print("\n--- Exporting Watertight Print-Ready STLs (Local / Gitignored) ---")
    exports = [
        ("amphora_vase.stl",              amphora),
        ("ribbed_vase.stl",               ribbed),
        ("ribbed_vase_cobalt_collar.stl", cobalt_collar_print),
        ("vase_magnet_sled.stl",          vase_sled_print),
        ("stem_frog.stl",                 stem_frog_print),
        ("mini_frame_front.stl",          frame_front_print),
        ("mini_frame_back.stl",           frame_back_asm),
        ("caption_plaque_front.stl",      plaque_front_print),
        ("caption_plaque_back.stl",       plaque_back_asm),
        ("note_arch_front.stl",           note_front_print),
        ("note_arch_back.stl",            note_back_asm),
        ("fit_test_coupon.stl",           fit_coupon),
    ]
    total_cm3 = 0.0
    for fname, shp in exports:
        export_watertight_stl(shp, os.path.join(PARTS_DIR, fname), deflection=0.030)
        total_cm3 += shp.Volume / 1000.0
    total_cm3 += (vase_sled_print.Volume + stem_frog_print.Volume) / 1000.0
    print(f"  [TOTAL BOX 01 v2 SOLID VOLUME] {total_cm3:.1f} cm^3 (~{total_cm3 * 0.62 * 1.24:.0f}g PLA @ 15% gyroid + 3 walls)")

    # 4. Pack Verified 4-Plate Bambu Lab A1 `.3mf` Project
    print("\n--- Packing Native 4-Plate Bambu Lab A1 `.3mf` Project ---")
    part_specs = [
        ("Amphora_Bud_Vase",          "amphora_vase.stl",              1, CERAMIC_FUZZY_VASE),
        ("Mini_Frame_Front",          "mini_frame_front.stl",          1, ZERO_SUPPORT_SMOOTH),
        ("Caption_Plaque_Front",      "caption_plaque_front.stl",      1, ZERO_SUPPORT_SMOOTH),
        ("Note_Arch_Front",           "note_arch_front.stl",           1, ZERO_SUPPORT_SMOOTH),
        ("Ribbed_Bud_Vase",           "ribbed_vase.stl",               2, CERAMIC_FUZZY_VASE),
        ("Mini_Frame_Back",           "mini_frame_back.stl",           3, ZERO_SUPPORT_SMOOTH),
        ("Caption_Plaque_Back",       "caption_plaque_back.stl",       3, ZERO_SUPPORT_SMOOTH),
        ("Ribbed_Vase_Cobalt_Collar", "ribbed_vase_cobalt_collar.stl", 3, ZERO_SUPPORT_SMOOTH),
        ("Note_Arch_Back",            "note_arch_back.stl",            4, ZERO_SUPPORT_SMOOTH),
        ("Vase_Magnet_Sled",          "vase_magnet_sled.stl",          4, ZERO_SUPPORT_SMOOTH),
        ("Bud_Vase_Stem_Frog",        "stem_frog.stl",                 4, ZERO_SUPPORT_SMOOTH),
        ("Fit_Test_Coupon",           "fit_test_coupon.stl",           4, ZERO_SUPPORT_SMOOTH),
    ]
    plate_defs = [
        {
            "plate_id": 1,
            "name": "P1_LemonYellow_Amphora_MiniFrame_NoteArch",
            "short_title": "Plate 1: Matte Lemon Yellow PLA",
            "subtitle": "Amphora (Fuzzy) + Wavy Frame + Plaque + Note Arch · 0 Supports",
            "items": [
                ("Mini_Frame_Front",      96.0, 146.0),
                ("Amphora_Bud_Vase",     164.0, 158.0),
                ("Note_Arch_Front",      164.0, 102.0),
                ("Caption_Plaque_Front",  96.0,  94.0),
            ],
        },
        {
            "plate_id": 2,
            "name": "P2_Terracotta_RibbedBudVase",
            "short_title": "Plate 2: Matte Terracotta Clay PLA",
            "subtitle": "Petite Ribbed Bud Vase (Contour Fuzzy Skin) · 0 Supports",
            "items": [
                ("Ribbed_Bud_Vase", 128.0, 128.0),
            ],
        },
        {
            "plate_id": 3,
            "name": "P3_CobaltBlue_Backs_And_Collar",
            "short_title": "Plate 3: Matte Cobalt Blue PLA",
            "subtitle": "Mini Frame Back + Plaque Back + Vase Collar · 0 Supports",
            "items": [
                ("Mini_Frame_Back",           112.0, 140.0),
                ("Caption_Plaque_Back",       112.0,  86.0),
                ("Ribbed_Vase_Cobalt_Collar", 164.0, 140.0),
            ],
        },
        {
            "plate_id": 4,
            "name": "P4_ChalkWhite_Sleds_Frogs_ArchBack_Coupon",
            "short_title": "Plate 4: Matte Chalk White PLA",
            "subtitle": "2x Sleds + 2x Mini Frogs + Note Back + Fit Coupon · 0 Supports",
            "items": [
                ("Note_Arch_Back",     98.0, 148.0),
                ("Fit_Test_Coupon",   128.0,  96.0),
                ("Vase_Magnet_Sled",  148.0, 154.0),
                ("Vase_Magnet_Sled",  174.0, 154.0),
                ("Bud_Vase_Stem_Frog", 148.0, 122.0),
                ("Bud_Vase_Stem_Frog", 174.0, 122.0),
            ],
        },
    ]
    pack_bambu_3mf(
        namespace_tag="box_01_sunlit_courtyard.v2",
        title="Snapscape Box 01: Sunlit Courtyard (v2 Petite) — 4-Plate Bambu Lab A1 (.3mf)",
        subtitle="100% Support-Free · 10x 8x3mm Rear-Skin Magnets (0 Silicone Dots, 0 Pauses) · Contour Fuzzy Skin on Vases",
        filaments=FILAMENTS,
        part_specs=part_specs,
        plate_defs=plate_defs,
        parts_dir=PARTS_DIR,
        out_3mf=OUT_3MF,
        out_sheet=OUT_SHEET,
    )

    # 5. Render 4-View Diagnostic & Hero Previews from EXACT collision-verified assembled solids!
    print("\n--- Rendering 4-View Diagnostic & Styled Hero Previews ---")
    assembled_meshes = [
        # Left column: Petite Lemon Amphora (top) + Fit-Test Coupon (bottom)
        ("AmphoraVase",  _vase_to_wall_pose(amphora,        -58.0, 34.0), "lemon"),
        ("AmphoraFrog",  _vase_to_wall_pose(frog_amp,       -58.0, 34.0), "chalk"),
        ("AmphoraSled",  _vase_to_wall_pose(sled_installed, -58.0, 34.0), "chalk"),
        ("FitCoupon",    _flat_to_wall_pose(fit_coupon,     -58.0, 12.0), "chalk"),

        # Center column: Wavy-Scalloped Rectangular Mini Frame (top) + Mini Caption Plaque (bottom)
        ("FrameFront",   _flat_to_wall_pose(frame_front_asm,   0.0, 56.0), "lemon"),
        ("FrameBack",    _flat_to_wall_pose(frame_back_asm,    0.0, 56.0), "cobalt"),
        ("MiniPhoto",    _flat_to_wall_pose(mini_photo,        0.0, 56.0), "photo"),
        ("PlaqueFront",  _flat_to_wall_pose(plaque_front_asm,  0.0, 13.0), "lemon"),
        ("PlaqueBack",   _flat_to_wall_pose(plaque_back_asm,   0.0, 13.0), "cobalt"),

        # Right column: Petite Ribbed Terracotta Vase + Cobalt Collar (top) + Petite Note Arch (bottom)
        ("RibbedVase",   _vase_to_wall_pose(ribbed,           56.0, 46.0), "terra"),
        ("CobaltCollar", _vase_to_wall_pose(collar_installed, 56.0, 46.0), "cobalt"),
        ("RibbedFrog",   _vase_to_wall_pose(frog_rib,         56.0, 46.0), "chalk"),
        ("RibbedSled",   _vase_to_wall_pose(sled_installed,   56.0, 46.0), "chalk"),
        ("NoteFront",    _flat_to_wall_pose(note_front_asm,   56.0,  3.0), "lemon"),
        ("NoteBack",     _flat_to_wall_pose(note_back_asm,    56.0,  3.0), "chalk"),
    ]
    render_box01_previews(assembled_meshes, OUT_DIAG, OUT_HERO)
    print("\n=== BOX 01 v2 PETITE BUILD & VERIFICATION COMPLETE! ===")


if __name__ == "__main__":
    main()
