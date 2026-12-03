#!/usr/bin/env python3
"""Snapscape — Box 02: Midnight Izakaya Alley (v2 Boutique Architectural Overhaul).

Builds all 100% support-free Bambu Lab A1 parts for Box 02 (Petite Jewel-Box Scale,
universal 8x3 mm N52 internal rear-skin magnets, zero-solder CR2032 + 5mm Warm-White LED
full-leg-isolation Window-Blade linear slide switches):
  1. Concave-Sori Overlapping Kawara Tiled Roof Eave (5 stepped rows x 8 scalloped columns +
     3-tier mune ridge) + Hollow Triangular Hinoki Carpentry Corbels + Left-Hung Slender
     18-Rib Glowing Chochin Micro-Lantern w/ Signature Vermilion Center Waistband &
     Hidden Rear-Exit Flag-Blade Switch (±15 deg swing-verified!)
  2. Fine Japanese Hinoki Koushi Doorway (stepped jamb/lintel + 9 ultra-fine 1.26 mm slats
     over pitch-dark Charcoal shadow liner) + Separate Round Hinoki Wooden Pole +
     Sculpted Billowing 3-Panel Indigo Noren Cloth w/ 6 Open Chichi Hanging Loops
  3. True Double-Grid Kumiko Shoji Mini Photo Frame (52 x 62 x 8.4 mm; 1.26 mm delicate
     bars, 100% open glowing translucent corners via hidden outer-rim snap, clean 30 x 40 mm
     rectangular window for 35 x 45 mm mini prints)
  4. Boutique Retro Japanese Street Vending Machine (38 x 58 x 21 mm; razor-crisp two-tone
     seam, deeply recessed Warm Ivory backlit showcase, 3 multi-color shelves holding 15 true
     3D sculpted cans & necked bottles, dark Charcoal UI screen & coin-dial bezel, dual-zone
     lower note/tea cubby + pickup chute, flush-hidden rear-right window-blade switch)
  5. Standalone 8-Minute Full-Leg-Isolation LED Switch Test Kit (w/ 13 mm LED trim gauge)

Runs mandatory post-Maker's-Mark OpenCASCADE Boolean collision & kinematic verification,
exports watertight local STLs + consolidated 5-plate `box_02_midnight_izakaya_a1_plates.3mf`,
and renders high-sample Cycles Dusk Hero & Bright 4-View Technical Diagnostic Previews.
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

# Insert TOOLS_DIR before SHARED_DIR so SHARED_DIR stays at sys.path[0]
for _p in (TOOLS_DIR, SHARED_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD as App
import Mesh
import Part
from maker_mark import apply_maker_mark

import snapscape_hardware as hw
from bambu_3mf_packager import ZERO_SUPPORT_SMOOTH, pack_bambu_3mf

PARTS_DIR = os.path.join(PROJECT_DIR, "parts")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
OUT_3MF = os.path.join(PROJECT_DIR, "box_02_midnight_izakaya_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")
OUT_DIAG = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
OUT_HERO = os.path.join(PREVIEWS_DIR, "box02_dusk_hero.png")

# Box 02 Midnight Izakaya Palette (5 Staple PLA Spools — Blue & Ivory shared with Box 01!)
FILAMENTS = [
    {"id": 1, "name": "Matte Charcoal Slate (Roof, Backs, UI, Shadow, Blades)", "hex": "#2C3038"},
    {"id": 2, "name": "Matte Hinoki Wood (Shoji, Doorway, Corbels, Top Drinks)", "hex": "#C99A63"},
    {"id": 3, "name": "Matte Vermilion Red (Chochin Band/Caps, Vending, Mid)",  "hex": "#C63C2C"},
    {"id": 4, "name": "Warm Ivory Translucent (Chochin, Shoji, Vending Top)",   "hex": "#F6EFE2"},
    {"id": 5, "name": "Deep Indigo / Cobalt Blue (Noren Cloth, Bot Drinks)",    "hex": "#24355B"},
]

TRANSLUCENT_GLOW_SHELL = {
    "enable_support": "0",
    "wall_loops": "2",          # 0.84 mm crisp glowing lantern / backlit walls
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "12%",
    "outer_wall_speed": "40",
}

FINE_DETAIL_PROFILE = {
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "18%",
    "outer_wall_speed": "38",
}


# ==============================================================================
# UTILITY HELPERS
# ==============================================================================
def assert_no_collision(shape_a, shape_b, label, tol_mm3=1e-4):
    inter = shape_a.common(shape_b)
    vol = float(inter.Volume)
    assert vol <= tol_mm3, f"COLLISION DETECTED [{label}]: {vol:.4f} mm^3!"
    print(f"  [COLLISION OK] {label:60s} -> {vol:.4f} mm^3")


def export_watertight_stl(shape, stl_path, deflection=0.025):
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


def make_selective_rounded_rect_face(w, h, r_bl, r_br, r_tr, r_tl, cx=0.0, cy=0.0, z=0.0):
    """Build a 2D XY face with independent radii on each corner (0.0 = razor-sharp corner)."""
    x0, x1 = cx - 0.5 * w, cx + 0.5 * w
    y0, y1 = cy - 0.5 * h, cy + 0.5 * h
    max_r = min(0.5 * w - 0.05, 0.5 * h - 0.05)
    r_bl = min(max(0.0, r_bl), max_r)
    r_br = min(max(0.0, r_br), max_r)
    r_tr = min(max(0.0, r_tr), max_r)
    r_tl = min(max(0.0, r_tl), max_r)
    s2 = math.sqrt(0.5)
    edges = []

    def add_line(pa, pb):
        if (pa - pb).Length > 1e-5:
            edges.append(Part.makeLine(pa, pb))

    # Bottom edge -> BR corner
    add_line(App.Vector(x0 + r_bl, y0, z), App.Vector(x1 - r_br, y0, z))
    if r_br > 1e-4:
        edges.append(Part.Arc(
            App.Vector(x1 - r_br, y0, z),
            App.Vector(x1 - r_br + r_br * s2, y0 + r_br - r_br * s2, z),
            App.Vector(x1, y0 + r_br, z),
        ).toShape())
    # Right edge -> TR corner
    add_line(App.Vector(x1, y0 + r_br, z), App.Vector(x1, y1 - r_tr, z))
    if r_tr > 1e-4:
        edges.append(Part.Arc(
            App.Vector(x1, y1 - r_tr, z),
            App.Vector(x1 - r_tr + r_tr * s2, y1 - r_tr + r_tr * s2, z),
            App.Vector(x1 - r_tr, y1, z),
        ).toShape())
    # Top edge -> TL corner
    add_line(App.Vector(x1 - r_tr, y1, z), App.Vector(x0 + r_tl, y1, z))
    if r_tl > 1e-4:
        edges.append(Part.Arc(
            App.Vector(x0 + r_tl, y1, z),
            App.Vector(x0 + r_tl - r_tl * s2, y1 - r_tl + r_tl * s2, z),
            App.Vector(x0, y1 - r_tl, z),
        ).toShape())
    # Left edge -> BL corner
    add_line(App.Vector(x0, y1 - r_tl, z), App.Vector(x0, y0 + r_bl, z))
    if r_bl > 1e-4:
        edges.append(Part.Arc(
            App.Vector(x0, y0 + r_bl, z),
            App.Vector(x0 + r_bl - r_bl * s2, y0 + r_bl - r_bl * s2, z),
            App.Vector(x0 + r_bl, y0, z),
        ).toShape())

    return Part.Face(Part.Wire(edges))


def make_rounded_rect_face(w, h, r, cx=0.0, cy=0.0, z=0.0):
    return make_selective_rounded_rect_face(w, h, r, r, r, r, cx=cx, cy=cy, z=z)


def make_flat_bottom_cylinder(radius, length, flat_cut=0.35):
    """Horizontal cylinder along X centered at Y=0, Z=radius-flat_cut with a crisp flat Z=0 bed strip."""
    # Build 2D cross-section in YZ plane (Y horizontal, Z up) then extrude along X
    n_arc = 36
    th0 = math.asin(max(-0.95, min(0.95, -(radius - flat_cut) / radius)))
    # Arc sweeps from right flat corner (+cos(th0), sin(th0)) counterclockwise over top to left corner
    pts = []
    ang_start = th0
    ang_end = math.pi - th0
    for k in range(n_arc + 1):
        a = ang_start + (ang_end - ang_start) * (k / float(n_arc))
        pts.append(App.Vector(0.0, radius * math.cos(a), (radius - flat_cut) + radius * math.sin(a)))
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(length, 0.0, 0.0))


# ==============================================================================
# PIECE 1: CONCAVE-SORI KAWARA TILED ROOF EAVE + HINOKI CORBELS + SLENDER CHOCHIN
# ==============================================================================
def build_roof_eave_and_chochin():
    """Overlapping 5x8 scalloped Kawara eave + triangular Hinoki corbels + left-hung 18-rib Chochin."""
    back_t = hw.REAR_SKIN_HORIZ + hw.MAGNET_POCKET_DEPTH  # 3.65 mm
    n_cols = 8
    col_pitch = 7.80
    rw = n_cols * col_pitch  # 62.40 mm (X in [-31.2 .. +31.2])

    mag_xy = [(-18.0, 14.6), (18.0, 14.6)]
    pin_xy = [(-26.0, 9.2), (26.0, 9.2), (-26.0, 20.4), (26.0, 20.4)]

    # --- 1A. Charcoal Roof Eave Backplate (Z_asm in [0 .. 3.65 mm], flat Z=0 bed) ---
    roof_back = make_rounded_rect_face(58.0, 17.6, 1.5, cx=0.0, cy=14.6, z=0.0).extrude(App.Vector(0, 0, back_t))
    for px, py in pin_xy:
        roof_back = roof_back.fuse(Part.makeCylinder(1.00, 1.80, App.Vector(px, py, back_t), App.Vector(0, 0, 1)))
    for mx, my in mag_xy:
        roof_back = roof_back.cut(hw.make_flat_magnet_pocket(mx, my, z_bottom=hw.REAR_SKIN_HORIZ))

    roof_back = apply_maker_mark(
        roof_back,
        mode="subtractive",
        origin=(0.0, 14.6, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=14.0,
        depth_mm=0.40,
    )
    assert roof_back.isValid(), "Roof backplate B-Rep invalid!"

    # --- 1B. Concave-Sori Overlapping 5x8 Scalloped Kawara Roof Eave (Z_asm in [3.65 .. 35.6 mm]) ---
    z0 = back_t
    z_tip = 35.40
    run_z = z_tip - z0  # 31.75 mm

    def z_of_u(u):
        return z0 + u * run_z

    def y_sori_top(u):
        # Gentle Japanese concave upward swoop: 22.8 mm at ridge -> 9.2 mm at front eave (slope 20-29 deg!)
        return 22.80 - 13.60 * u + 2.50 * u * (u - 1.0)

    # Concave roof structural deck extruded cleanly along X (with flat rear mounting wall Y in [5.4 .. 23.4])
    n_u = 18
    slab_t = 3.00
    top_curve = [App.Vector(-0.5 * rw, y_sori_top(k / float(n_u)), z_of_u(k / float(n_u))) for k in range(n_u + 1)]
    bot_curve = []
    for k in range(n_u, 1, -1):
        u = k / float(n_u)
        # Keep underside cleanly above Hinoki top arms (Y=8.2 up to Z=25.0)
        yb = y_sori_top(u) - slab_t
        bot_curve.append(App.Vector(-0.5 * rw, yb, z_of_u(u)))
    # Rear structural mounting apron down to Y=5.4 (Z_asm in [3.65 .. 8.8 mm]) for Hinoki corbel sockets!
    rear_apron = [
        App.Vector(-0.5 * rw, 11.4, z0 + 5.3),
        App.Vector(-0.5 * rw, 5.4, z0 + 5.3),
        App.Vector(-0.5 * rw, 5.4, z0),
        top_curve[0],
    ]
    roof_tiles = Part.Face(Part.makePolygon(top_curve + bot_curve + rear_apron)).extrude(App.Vector(rw, 0, 0))

    # 3-Tier Stepped Traditional Japanese Mune Ridge Beam along top rear crown (matching inspiration render!)
    mune_w = rw + 1.2
    mune_1 = Part.makeBox(mune_w, 2.0, 4.2, App.Vector(-0.5 * mune_w, 21.8, z0))
    mune_2 = Part.makeBox(mune_w - 0.6, 1.3, 3.8, App.Vector(-0.5 * (mune_w - 0.6), 23.6, z0))
    mune_3 = Part.makeBox(mune_w + 0.4, 1.5, 4.5, App.Vector(-0.5 * (mune_w + 0.4), 24.75, z0))
    # Subtle 45-deg top cap ridge peak
    mune_cap_pts = [
        App.Vector(-0.5 * (mune_w + 0.4), 26.15, z0),
        App.Vector(-0.5 * (mune_w + 0.4), 26.15, z0 + 4.5),
        App.Vector(-0.5 * (mune_w + 0.4), 26.85, z0 + 2.25),
        App.Vector(-0.5 * (mune_w + 0.4), 26.15, z0),
    ]
    mune_cap = Part.Face(Part.makePolygon(mune_cap_pts)).extrude(App.Vector(mune_w + 0.4, 0, 0))
    roof_tiles = roof_tiles.fuse(mune_1).fuse(mune_2).fuse(mune_3).fuse(mune_cap)

    # 5 Overlapping Courses x 8 Columns of Sculpted Scalloped Curved Kawara Shingles!
    # Built via 100% planar-capped ruled lofts intersected with an XZ semicircular scallop mask ->
    # razor-sharp, 100% valid watertight B-Rep ceramic tile curves, < 30 deg overhangs printed back-down!
    n_rows = 5
    n_x_pts = n_cols * 10  # 80 smooth wave points across width

    def kawara_wave(x_val):
        """Return (height_wave, z_scallop_lip) for concave ceramic pan & crescent drip edge."""
        phi = (x_val + 0.5 * rw) / col_pitch
        f = phi - math.floor(phi)
        if x_val >= 0.5 * rw - 1e-6:
            f = 1.0
        s = 2.0 * f - 1.0  # -1 at left ridge, 0 at concave pan center, +1 at right ridge
        h_wave = 1.30 * (abs(s) ** 2.3)         # Wide concave trough + crisp raised seam crests!
        z_scal = 1.15 * (1.0 - s * s)           # Lush curved semicircular front shingle lip!
        return h_wave, z_scal

    u_grid_start = 0.09
    u_row_step = (1.00 - u_grid_start) / float(n_rows)
    for row in range(n_rows):
        ua = max(0.05, u_grid_start + row * u_row_step - 0.025)
        ub = u_grid_start + (row + 1) * u_row_step
        za_pln = z_of_u(ua)
        zb_pln = z_of_u(ub) + 1.35  # Extend slightly past max scallop so planar cap stays 100% flat!
        ub_ext = min(1.06, ub + 1.35 / run_z)
        pts_a_top = []
        pts_b_top = []
        mask_front_pts = []
        for ix in range(n_x_pts + 1):
            xv = -0.5 * rw + rw * (ix / float(n_x_pts))
            hwv, zsc = kawara_wave(xv)
            ya = y_sori_top(ua) + 0.08 + 0.55 * hwv
            yb = y_sori_top(ub_ext) + 1.05 + hwv
            pts_a_top.append(App.Vector(xv, ya, za_pln))
            pts_b_top.append(App.Vector(xv, yb, zb_pln))
            mask_front_pts.append(App.Vector(xv, -5.0, z_of_u(ub) + zsc))

        # 100% planar XY end-cap wires (constant Z on wire_a and constant Z on wire_b!)
        ya_bot = y_sori_top(ua) - 1.75
        yb_bot = y_sori_top(ub_ext) - 1.75
        wire_a = Part.makePolygon(
            pts_a_top
            + [App.Vector(0.5 * rw, ya_bot, za_pln), App.Vector(-0.5 * rw, ya_bot, za_pln), pts_a_top[0]]
        )
        wire_b = Part.makePolygon(
            pts_b_top
            + [App.Vector(0.5 * rw, yb_bot, zb_pln), App.Vector(-0.5 * rw, yb_bot, zb_pln), pts_b_top[0]]
        )
        course_raw = Part.makeLoft([wire_a, wire_b], True, True)

        # Intersect cleanly with crisp scalloped XZ crescent planform extruded along +Y!
        mask_poly = (
            mask_front_pts
            + [
                App.Vector(0.5 * rw + 0.5, -5.0, z_of_u(ub) + 0.1),
                App.Vector(0.5 * rw + 0.5, -5.0, za_pln - 0.5),
                App.Vector(-0.5 * rw - 0.5, -5.0, za_pln - 0.5),
                App.Vector(-0.5 * rw - 0.5, -5.0, z_of_u(ub) + 0.1),
                mask_front_pts[0],
            ]
        )
        scallop_mask = Part.Face(Part.makePolygon(mask_poly)).extrude(App.Vector(0.0, 40.0, 0.0))
        course_solid = course_raw.common(scallop_mask)
        roof_tiles = roof_tiles.fuse(course_solid)

    # Cut 4x rear backplate alignment pin holes
    for px, py in pin_xy:
        roof_tiles = roof_tiles.cut(
            Part.makeCylinder(1.15, 2.15, App.Vector(px, py, z0 - 0.2), App.Vector(0, 0, 1))
        )

    # Cut 3x crisp sockets in lower rear wall apron for the Hinoki wooden carpentry corbel frame
    # Positioned at X = -24.5 (left lantern cantilever arm), X = -8.0 (left corbel), X = +26.0 (right edge corbel)
    corbel_xs = (-24.5, -8.0, 26.0)
    for cx_s in corbel_xs:
        sock = Part.makeBox(3.40, 3.20, 3.60, App.Vector(cx_s - 1.70, 5.40, z0 + 2.00))
        roof_tiles = roof_tiles.cut(sock)
    assert roof_tiles.isValid(), "Roof tiles B-Rep invalid!"

    roof_tiles_print = roof_tiles.copy()
    roof_tiles_print.translate(App.Vector(0.0, 0.0, -z0))

    # --- 1C. Hinoki Wooden Carpentry Corbels, Slim Fascia & Asymmetric Left Lantern Hook ---
    # Prints ONE-PIECE 100% support-free upside down (top face Y=8.35 lies flat on Z_print=0;
    # sleek open triangular knee-brace struts grow up at exact 45 deg!).
    z_hook = 23.40
    x_hook = -23.50
    y_arm_top = 8.35
    y_arm_bot = 5.75  # 2.60 mm slim refined timber beam!

    # Slim horizontal front fascia timber beam tucked neatly under the slate eave
    corbel = Part.makeBox(56.5, y_arm_top - y_arm_bot, 3.4, App.Vector(-28.0, y_arm_bot, z_hook - 1.7))

    # 3 top horizontal arms plugging cleanly into the 3 Charcoal roof rear sockets (Z_asm in [5.85 .. 25.1])
    for cx_s in corbel_xs:
        arm = Part.makeBox(3.00, y_arm_top - y_arm_bot, (z_hook + 1.7) - (z0 + 2.20),
                           App.Vector(cx_s - 1.50, y_arm_bot, z0 + 2.20))
        corbel = corbel.fuse(arm)

    # 2 Refined Open-Frame Hollow Triangular Japanese Carpentry Knee-Braces (at X = -8.0 and X = +26.0!)
    # Sleek compact drop (Y down to -1.20 mm) framing the Noren doorway cleanly while clearing ±15 deg swing!
    for cx_k in (-8.0, 26.0):
        y_k_bot = -1.20
        post = Part.makeBox(2.80, y_arm_top - y_k_bot, 2.80, App.Vector(cx_k - 1.40, y_k_bot, z0 + 2.20))
        dy_b = y_arm_bot - y_k_bot  # 6.95 mm
        z_b0 = z0 + 5.00            # 8.65 mm
        strut_w = 2.15
        strut_pts = [
            App.Vector(cx_k - 1.40, y_k_bot, z_b0 - 0.5),
            App.Vector(cx_k - 1.40, y_k_bot, z_b0 + strut_w),
            App.Vector(cx_k - 1.40, y_arm_bot + 0.4, z_b0 + dy_b + strut_w + 0.4),
            App.Vector(cx_k - 1.40, y_arm_bot + 0.4, z_b0 + dy_b - 0.5),
            App.Vector(cx_k - 1.40, y_k_bot, z_b0 - 0.5),
        ]
        strut = Part.Face(Part.makePolygon(strut_pts)).extrude(App.Vector(2.80, 0, 0))
        corbel = corbel.fuse(post).fuse(strut)

    # Ultra-delicate close-hung LEFT Chochin J-Hook at X = -23.50, Z_hook = 23.40 (45-deg self-supporting!)
    # Nestles the petite Ø19.4 x 32.7 mm lantern tightly beneath the wooden fascia just like 07_izakaya_alley!
    hook_yz = [
        App.Vector(x_hook - 0.80, y_arm_bot + 0.3, z_hook - 0.90),
        App.Vector(x_hook - 0.80, y_arm_bot + 0.3, z_hook + 0.90),
        App.Vector(x_hook - 0.80, 4.40, z_hook + 0.90),
        App.Vector(x_hook - 0.80, 3.70, z_hook + 1.65),
        App.Vector(x_hook - 0.80, 4.85, z_hook + 2.65),
        App.Vector(x_hook - 0.80, 3.55, z_hook + 2.85),
        App.Vector(x_hook - 0.80, 2.65, z_hook + 1.75),
        App.Vector(x_hook - 0.80, 2.65, z_hook - 0.90),
        App.Vector(x_hook - 0.80, y_arm_bot + 0.3, z_hook - 0.90),
    ]
    hook_solid = Part.Face(Part.makePolygon(hook_yz)).extrude(App.Vector(1.60, 0, 0))
    corbel = corbel.fuse(hook_solid)
    assert corbel.isValid(), "Hinoki roof corbel B-Rep invalid!"

    # Print pose: rotate +90 deg around X so Y_top (8.35) becomes Z_print = 0 (upside-down flat on PEI!)
    corbel_print = corbel.copy()
    corbel_print.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb_cp = corbel_print.BoundBox
    corbel_print.translate(App.Vector(-0.5 * (bb_cp.XMin + bb_cp.XMax), -0.5 * (bb_cp.YMin + bb_cp.YMax), -bb_cp.ZMin))

    # --- 1D. AUTHENTIC EQUATORIAL-SPLIT NAGACHOCHIN MICRO-LANTERN (Ø19.4 x 32.7 mm, CR1632!) ---
    # Exact symmetric Japanese izakaya capsule silhouette (aspect 1.69:1, petite matching Ø10.9 x 2.0 mm top & bottom
    # Vermilion caps, 100% FLUSH crimson center band, 16 crisp bamboo ribs, translucent Warm Ivory internal cradle,
    # and invisible rear-exit straight window-blade switch!). Both paper halves print flat at equator w/ max 34 deg slope!
    z_mid = 16.35
    h_half = 14.30             # Symmetric paper envelope Z in [2.05 .. 30.65 mm]
    r_eq = 9.70                # Ø19.4 mm slender belly (~44% of 44mm doorway width!)
    r_neck = 5.40              # Petite Ø10.8 mm tight necks at BOTH top & bottom!
    wall_t = hw.WALL_2         # 0.84 mm luminous 2-wall translucent paper diffuser!
    z_lo0, z_lo1 = 2.05, 15.10
    z_band0, z_band1 = 15.15, 17.55
    z_hi0, z_hi1 = 17.60, 30.65
    z_coin_center = 13.00      # CR1632 (Ø16.0 x 3.2 mm) stands in YZ plane: Z in [5.00 .. 21.00 mm]!

    def nagachochin_r_base(z_val):
        u = min(1.0, abs(z_val - z_mid) / h_half)
        return r_eq - (r_eq - r_neck) * (u ** 2.35)

    def build_ribbed_half_shell(za, zb, n_half_ribs=8):
        """Revolve one symmetric ribbed half-shell (max overhang 33.8 deg -> 100% support-free!)."""
        n_s = 120
        out_p, in_p = [], []
        for k in range(n_s + 1):
            t = k / float(n_s)
            zv = za + t * (zb - za)
            rb = nagachochin_r_base(zv)
            # Soft end fade only right at the petite neck cap; crisp rib pitch all the way to crimson band!
            dist_neck = min(abs(zv - z_lo0), abs(zv - z_hi1))
            neck_env = min(1.0, dist_neck / 1.40) ** 0.70
            # Cosine wave starts & ends cleanly at 0 (groove valley) right at za & zb!
            phase = 2.0 * math.pi * n_half_ribs * t
            rib_wave = (0.5 - 0.5 * math.cos(phase)) ** 0.65
            r_out = rb + 0.34 * neck_env * rib_wave
            r_in = r_out - wall_t
            out_p.append(App.Vector(r_out, 0.0, zv))
            in_p.append(App.Vector(r_in, 0.0, zv))
        return Part.Face(Part.makePolygon(out_p + list(reversed(in_p)) + [out_p[0]])).revolve(
            App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0
        )

    # 1D-1. Lower Ribbed Half-Shell (prints UPSIDE-DOWN flat on equator Z=15.10 -> 0 supports!)
    chochin_lower = build_ribbed_half_shell(z_lo0, z_lo1, n_half_ribs=8)
    assert chochin_lower.isValid(), "Chochin lower half-shell B-Rep invalid!"
    chochin_lower_print = chochin_lower.copy()
    chochin_lower_print.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
    chochin_lower_print.translate(App.Vector(0, 0, -chochin_lower_print.BoundBox.ZMin))

    # 1D-2. Upper Ribbed Half-Shell (prints RIGHT-SIDE-UP flat on equator Z=17.60 -> 0 supports!)
    chochin_upper = build_ribbed_half_shell(z_hi0, z_hi1, n_half_ribs=8)
    assert chochin_upper.isValid(), "Chochin upper half-shell B-Rep invalid!"
    chochin_upper_print = chochin_upper.copy()
    chochin_upper_print.translate(App.Vector(0, 0, -chochin_upper_print.BoundBox.ZMin))

    # 1D-3. 100% Flush Seamless Vermilion Red Center Waistband (C-split rear switch slit, 0.0 mm flange bulge!)
    # Outer radius 9.94 mm aligns flush w/ the plump bamboo-rib crests while subtle 0.25 mm bevels kiss the valleys!
    band_r_in = 8.80
    band_r_out = 9.94
    ch_b = 0.24
    band_prof = [
        App.Vector(band_r_in, 0.0, z_band0),
        App.Vector(band_r_out - ch_b, 0.0, z_band0),
        App.Vector(band_r_out, 0.0, z_band0 + ch_b),
        App.Vector(band_r_out, 0.0, z_band1 - ch_b),
        App.Vector(band_r_out - ch_b, 0.0, z_band1),
        App.Vector(band_r_in, 0.0, z_band1),
        App.Vector(band_r_in, 0.0, z_band0),
    ]
    chochin_red_band = Part.Face(Part.makePolygon(band_prof)).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)
    # Clean rear (+Y) 1.05 mm switch-stem slit facing the dark fridge wall (100% invisible from front/3/4 views!)
    band_slit = Part.makeBox(1.05, 8.0, 4.0, App.Vector(0.5 * hw.CR1632_SLOT_THICK - 0.05, 4.0, z_band0 - 0.8))
    chochin_red_band = chochin_red_band.cut(band_slit)
    assert chochin_red_band.isValid(), "Chochin flush red band B-Rep invalid!"
    chochin_red_band_print = chochin_red_band.copy()
    chochin_red_band_print.translate(App.Vector(0, 0, -chochin_red_band_print.BoundBox.ZMin))

    # 1D-4. Petite Matching Vermilion Bottom Cap (Ø10.9 x 2.0 mm — authentic tight-necked rim!)
    neck_r_in = r_neck - wall_t             # 4.56 mm
    cap_snap_r = neck_r_in - hw.SNAP_CLEARANCE  # 4.41 mm
    bc_prof = [
        App.Vector(3.15, 0.0, 0.00),
        App.Vector(5.15, 0.0, 0.00),
        App.Vector(5.45, 0.0, 0.30),
        App.Vector(5.45, 0.0, 1.98),
        App.Vector(cap_snap_r, 0.0, 1.98),
        App.Vector(cap_snap_r, 0.0, 3.65),
        App.Vector(3.15, 0.0, 3.65),
        App.Vector(3.15, 0.0, 0.00),
    ]
    chochin_bot_cap = Part.Face(Part.makePolygon(bc_prof)).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)
    # Close tiny solid 0.80 mm base floor so no light leaks out the very bottom
    chochin_bot_cap = chochin_bot_cap.fuse(Part.makeCylinder(3.40, 0.80, App.Vector(0, 0, 0.0), App.Vector(0, 0, 1)))
    assert chochin_bot_cap.isValid(), "Chochin petite bottom cap B-Rep invalid!"
    chochin_bot_cap_print = chochin_bot_cap.copy()
    chochin_bot_cap_print.translate(App.Vector(0, 0, -chochin_bot_cap_print.BoundBox.ZMin))

    # 1D-5. Petite Matching Vermilion Top Cap + Ultra-Delicate Hanging Bail (Ø10.9 x 2.0 mm!)
    tc_skirt = Part.makeCylinder(cap_snap_r, 1.85, App.Vector(0, 0, z_hi1 - 1.75), App.Vector(0, 0, 1))
    tc_cap = Part.makeCylinder(5.45, 2.00, App.Vector(0, 0, z_hi1 + 0.05), App.Vector(0, 0, 1))
    # Hollow ceiling pocket rises cleanly to Z=31.95 -> >1.0 mm air headroom above 5mm LED dome tip (Z=30.90)!
    tc_hollow = Part.makeCylinder(3.15, 3.15, App.Vector(0, 0, z_hi1 - 1.90), App.Vector(0, 0, 1))
    chochin_top_cap = tc_skirt.fuse(tc_cap).cut(tc_hollow)

    # Ultra-delicate miniature hanging bail (nestles lantern closely beneath the wooden eave fascia!)
    ey_z0 = z_hi1 + 2.00
    ey_cz = ey_z0 + 1.75  # 34.40 mm eyelet center!
    ey_outer = Part.makeCylinder(2.05, 1.50, App.Vector(-0.75, 0.0, ey_cz), App.Vector(1, 0, 0))
    ey_base = Part.makeBox(1.50, 4.10, 1.80, App.Vector(-0.75, -2.05, ey_z0 - 0.15))
    ey_hole = Part.makeCylinder(1.20, 3.0, App.Vector(-1.5, 0.0, ey_cz), App.Vector(1, 0, 0))
    chochin_top_cap = chochin_top_cap.fuse(ey_outer).fuse(ey_base).cut(ey_hole)
    assert chochin_top_cap.isValid(), "Chochin petite top cap B-Rep invalid!"
    chochin_top_cap_print = chochin_top_cap.copy()
    chochin_top_cap_print.translate(App.Vector(0, 0, -chochin_top_cap_print.BoundBox.ZMin))

    # 1D-6. Translucent Warm Ivory Internal Skeleton Cradle (Plate 4 — zero dark shadow inside lantern!)
    # Trimmed mathematically by exact inner-shell envelope (R_in(z) - 0.30 mm) -> guaranteed 0.0000 mm^3 clearance!
    env_pts = [App.Vector(0.0, 0.0, 4.50)]
    for k in range(41):
        zv = 4.50 + (21.25 - 4.50) * (k / 40.0)
        re = nagachochin_r_base(zv) - wall_t - 0.30
        env_pts.append(App.Vector(re, 0.0, zv))
    env_pts += [App.Vector(0.0, 0.0, 21.25), App.Vector(0.0, 0.0, 4.50)]
    inner_env = Part.Face(Part.makePolygon(env_pts)).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)

    # Central narrow vertical spine (X in [-3.15 .. +3.55], Y in [-7.55 .. +7.55]) + 45-deg ramped equatorial locator wings!
    spine_raw = Part.makeBox(6.70, 15.10, 16.75, App.Vector(-3.15, -7.55, 4.50))
    # Two 45-deg self-supporting equatorial alignment wings along +-X (register lower shell, red band & upper shell!)
    wing_xz = [
        App.Vector(-3.10, -2.5, 9.80),
        App.Vector(-8.65, -2.5, 14.00),
        App.Vector(-8.65, -2.5, 18.70),
        App.Vector(-3.10, -2.5, 20.60),
        App.Vector(3.50,  -2.5, 20.60),
        App.Vector(8.65,  -2.5, 18.70),
        App.Vector(8.65,  -2.5, 14.00),
        App.Vector(3.50,  -2.5, 9.80),
        App.Vector(-3.10, -2.5, 9.80),
    ]
    wings_raw = Part.Face(Part.makePolygon(wing_xz)).extrude(App.Vector(0.0, 5.0, 0.0))
    chochin_core = spine_raw.fuse(wings_raw).common(inner_env)

    # Cut open-top vertical CR1632 coin pocket (Ø16.50 x 3.55 mm in YZ plane, centered at Z = 13.00!)
    coin_pocket = Part.makeCylinder(
        0.5 * hw.CR1632_SLOT_DIA,
        hw.CR1632_SLOT_THICK,
        App.Vector(-0.5 * hw.CR1632_SLOT_THICK, 0.0, z_coin_center),
        App.Vector(1, 0, 0),
    )
    coin_chute = Part.makeBox(
        hw.CR1632_SLOT_THICK,
        hw.CR1632_SLOT_DIA,
        12.0,
        App.Vector(-0.5 * hw.CR1632_SLOT_THICK, -0.5 * hw.CR1632_SLOT_DIA, z_coin_center),
    )
    chochin_core = chochin_core.cut(coin_pocket).cut(coin_chute)

    # Central LED straight-leg straddle groove along X (X in [-2.60 .. +3.05], Y in [-1.65 .. +1.65], Z in [10.0..21.6])
    led_straddle = Part.makeBox(5.65, 3.30, 11.8, App.Vector(-2.60, -1.65, 10.0))
    chochin_core = chochin_core.cut(led_straddle)

    # Straight Full-Leg-Isolation Window-Blade Track on +X cathode face (X in [1.775 .. 2.725], Z in [10.50 .. 21.50])!
    blade_track = Part.makeBox(
        hw.LED_BLADE_SLOT_T,
        19.0,
        11.20,
        App.Vector(0.5 * hw.CR1632_SLOT_THICK, -8.0, 10.50),
    )
    chochin_core = chochin_core.cut(blade_track)
    assert chochin_core.isValid(), "Chochin translucent core B-Rep invalid!"
    chochin_core_print = chochin_core.copy()
    chochin_core_print.translate(App.Vector(0, 0, -chochin_core_print.BoundBox.ZMin))

    # 1D-7. Compact Drop-in LED Alignment Bridge (Z in [21.35 .. 23.75 mm], seats 5mm LED flange at Z = 22.30!)
    led_bridge = Part.makeBox(6.6, 7.2, 2.40, App.Vector(-3.3, -3.6, 0.0))
    led_seat = Part.makeCylinder(0.5 * (hw.LED_5MM_FLANGE_DIA + 0.35), 1.50, App.Vector(0, 0, 0.95), App.Vector(0, 0, 1))
    led_bridge = led_bridge.cut(led_seat)
    for sx in (-1.0, 1.0):
        led_bridge = led_bridge.cut(
            Part.makeCylinder(0.65, 4.0, App.Vector(sx * 0.5 * hw.LED_5MM_PITCH, 0.0, -0.5), App.Vector(0, 0, 1))
        )
    assert led_bridge.isValid(), "Chochin LED bridge B-Rep invalid!"

    # 1D-8. Straight Print-Flat Rear-Exit Equatorial Window-Blade Slider (Z_print = 0 flat, ZERO L-flag needed!)
    # Print-flat coords: X_p = lantern Y slide axis, Y_p = lantern Z height [10.8..21.2], Z_p = 0.60 mm blade thickness
    # Slim 1.85 mm rear stem exits cleanly through the rear C-slit of chochin_red_band (100% invisible from front/3/4!)
    bt = hw.LED_BLADE_THICK  # 0.60 mm
    bl_poly = [
        App.Vector(-6.3, 12.2, 0.0),
        App.Vector(-4.9, 10.8, 0.0),
        App.Vector(1.5,  10.8, 0.0),
        App.Vector(2.8,  12.4, 0.0),
        App.Vector(2.8,  19.6, 0.0),
        App.Vector(1.5,  21.2, 0.0),
        App.Vector(-4.9, 21.2, 0.0),
        App.Vector(-6.3, 19.8, 0.0),
        App.Vector(-6.3, 12.2, 0.0),
    ]
    ch_main = Part.Face(Part.makePolygon(bl_poly)).extrude(App.Vector(0, 0, bt))
    # Rear stem centered in crimson band Z = [15.40 .. 17.25] + sculpted ergonomic ribbed rear pinch-paddle
    # (3.2 x 5.0 x 2.4 mm starting cleanly outside the Ø20 mm silhouette at Y=10.3 -> effortless pinch, 100% hidden from front!)
    ch_stem = Part.makeBox(7.9, 1.85, bt, App.Vector(2.5, 15.42, 0.0))
    ch_tab = Part.makeBox(3.20, 5.00, 2.40, App.Vector(10.30, 13.85, 0.0))
    # Dual tactile finger-grip ribs carved cleanly on the rear pinch paddle
    ch_grip = Part.makeBox(1.10, 5.40, 0.65, App.Vector(11.35, 13.65, 1.80))
    ch_tab = ch_tab.cut(ch_grip)
    ch_blade_raw = ch_main.fuse(ch_stem).fuse(ch_tab)

    # Cut centered full-leg ON contact window (X_p in [-1.75 .. +1.75], Y_p in [12.0 .. 20.0]) + 25-deg ramp!
    ch_win = Part.makeBox(3.50, 8.00, bt + 1.0, App.Vector(-1.75, 12.00, -0.5))
    ch_blade_raw = ch_blade_raw.cut(ch_win)
    r_pts = [
        App.Vector(-1.70, 12.00, 0.16),
        App.Vector(-3.00, 12.00, bt + 0.15),
        App.Vector(-1.70, 12.00, bt + 0.15),
        App.Vector(-1.70, 12.00, 0.16),
    ]
    ch_blade_raw = ch_blade_raw.cut(Part.Face(Part.makePolygon(r_pts)).extrude(App.Vector(0, 8.00, 0)))
    assert ch_blade_raw.isValid(), "Chochin straight equatorial switch blade B-Rep invalid!"

    ch_blade_print = ch_blade_raw.copy()
    bb_cb = ch_blade_print.BoundBox
    ch_blade_print.translate(App.Vector(-0.5 * (bb_cb.XMin + bb_cb.XMax), -0.5 * (bb_cb.YMin + bb_cb.YMax), -bb_cb.ZMin))

    def chochin_blade_at_stroke(pull_mm):
        """Map ch_blade_raw into installed YZ plane inside Chochin core (pull_mm=0 ON, +5.0 OFF toward +Y rear!)."""
        s = ch_blade_raw.copy()
        s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
        s.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 90.0)
        x_target = 0.5 * hw.CR1632_SLOT_THICK + 0.175
        s.translate(App.Vector(x_target, pull_mm, 0.0))
        return s

    # Exact close-hung pose of petite nagachochin beneath LEFT Hinoki hook (pivot at x_hook=-23.5, Y=4.35, z_hook=23.4)
    def chochin_parts_hung(swing_lr_deg=0.0, swing_io_deg=0.0, blade_pull=0.0):
        pivot = App.Vector(x_hook, 4.35, z_hook)
        led_b_asm = led_bridge.copy()
        led_b_asm.translate(App.Vector(0.0, 0.0, 21.35))
        blade_asm = chochin_blade_at_stroke(blade_pull)
        raw_parts = [
            chochin_lower, chochin_upper, chochin_red_band,
            chochin_top_cap, chochin_bot_cap, chochin_core, led_b_asm, blade_asm
        ]
        out = []
        for p in raw_parts:
            q = p.copy()
            q.translate(App.Vector(0.0, 0.0, -ey_cz))
            q.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), -90.0)
            if abs(swing_lr_deg) > 1e-4:
                q.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), swing_lr_deg)
            if abs(swing_io_deg) > 1e-4:
                q.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), swing_io_deg)
            q.translate(pivot)
            out.append(q)
        return out

    meta = {
        "roof_mag_xy": mag_xy,
        "z_coin_center": z_coin_center,
        "x_hook": x_hook,
        "z_hook": z_hook,
        "chochin_blade_at_stroke": chochin_blade_at_stroke,
        "chochin_parts_hung": chochin_parts_hung,
    }
    return {
        "roof_back": roof_back,
        "roof_tiles_asm": roof_tiles,
        "roof_tiles_print": roof_tiles_print,
        "corbel_asm": corbel,
        "corbel_print": corbel_print,
        "chochin_lower_local": chochin_lower,
        "chochin_lower_print": chochin_lower_print,
        "chochin_upper_local": chochin_upper,
        "chochin_upper_print": chochin_upper_print,
        "chochin_band_local": chochin_red_band,
        "chochin_band_print": chochin_red_band_print,
        "chochin_top_local": chochin_top_cap,
        "chochin_top_print": chochin_top_cap_print,
        "chochin_bot_local": chochin_bot_cap,
        "chochin_bot_print": chochin_bot_cap_print,
        "chochin_core_local": chochin_core,
        "chochin_core_print": chochin_core_print,
        "chochin_led_bridge": led_bridge,
        "chochin_blade_print": ch_blade_print,
        "meta": meta,
    }


# ==============================================================================
# PIECE 2: FINE HINOKI KOUSHI DOORWAY + ROUND POLE + BILLOWING INDIGO NOREN
# ==============================================================================
def build_noren_doorway():
    """44 x 64 mm stepped Hinoki 9-slat koushi doorway + separate round wooden rod + draped Noren."""
    dw, dh = 44.0, 64.0  # X in [-22..+22], Y in [-32..+32]
    back_t = hw.REAR_SKIN_HORIZ + hw.MAGNET_POCKET_DEPTH  # 3.65 mm
    shadow_t = 0.60      # Pitch-dark Matte Charcoal shadow liner trapping magnets behind open slats!
    z_shadow0 = back_t + 0.05   # 3.70 mm
    z_front0 = z_shadow0 + shadow_t + 0.05  # 4.35 mm
    z_slat_top = z_front0 + 3.60            # 7.95 mm
    z_jamb_top = z_front0 + 5.25            # 9.60 mm

    mag_xy = [(0.0, -19.5), (0.0, 19.5)]
    pin_xy = [(-19.5, -29.4), (19.5, -29.4), (-19.5, 29.4), (19.5, 29.4)]

    # --- 2A. Charcoal Backplate (Z_asm in [0 .. 3.65 mm]) ---
    noren_back = make_rounded_rect_face(dw - 0.8, dh - 0.8, 1.0).extrude(App.Vector(0, 0, back_t))
    for px, py in pin_xy:
        # 2.50 mm tall pins reach cleanly through the 0.60 mm shadow liner into the Hinoki doorway front!
        noren_back = noren_back.fuse(Part.makeCylinder(0.95, 2.50, App.Vector(px, py, back_t), App.Vector(0, 0, 1)))
    for mx, my in mag_xy:
        noren_back = noren_back.cut(hw.make_flat_magnet_pocket(mx, my, z_bottom=hw.REAR_SKIN_HORIZ))
    noren_back = apply_maker_mark(
        noren_back,
        mode="subtractive",
        origin=(0.0, 0.0, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=14.0,
        depth_mm=0.40,
    )
    assert noren_back.isValid(), "Noren backplate B-Rep invalid!"

    # --- 2B. Matte Charcoal Pitch-Dark Shadow Liner (Z_asm in [3.70 .. 4.30 mm], prints flat!) ---
    shadow_liner = make_rounded_rect_face(dw - 1.2, dh - 1.2, 0.8, z=z_shadow0).extrude(App.Vector(0, 0, shadow_t))
    for px, py in pin_xy:
        shadow_liner = shadow_liner.cut(
            Part.makeCylinder(1.20, shadow_t + 1.0, App.Vector(px, py, z_shadow0 - 0.5), App.Vector(0, 0, 1))
        )
    assert shadow_liner.isValid(), "Noren shadow liner B-Rep invalid!"
    shadow_liner_print = shadow_liner.copy()
    shadow_liner_print.translate(App.Vector(0, 0, -shadow_liner_print.BoundBox.ZMin))

    # --- 2C. Fine Hinoki Koushi Wooden Doorway Front (Z_asm in [4.35 .. 12.7 mm], prints BACK-DOWN!) ---
    # Base recessed sliding-door panel (Z_asm in [4.35 .. 7.95 mm])
    door_base = make_rounded_rect_face(dw, dh, 0.8, z=z_front0).extrude(App.Vector(0, 0, z_slat_top - z_front0))

    # Cut ALL 10 deep pitch-dark slots (leaving 9 crisp 1.26 mm = 3-perimeter Hinoki koushi vertical slats!)
    # Open lattice interior width = 34.44 mm (X in [-17.22 .. +17.22]): 9 slats @ 1.26 mm + 10 gaps @ 2.31 mm = 34.44 mm!
    slat_w = hw.WALL_3  # 1.26 mm crisp Japanese woodwork!
    gap_w = 2.31
    pitch = slat_w + gap_w  # 3.57 mm
    x_open_left = -17.22
    for i in range(10):
        gx0 = x_open_left + i * pitch
        # Lower tall koushi bay (Y in [-26.2 .. -1.4])
        door_base = door_base.cut(Part.makeBox(gap_w, 24.8, 5.0, App.Vector(gx0, -26.2, z_front0 - 0.5)))
        # Upper koushi bay behind Noren curtain (Y in [+1.2 .. +25.4])
        door_base = door_base.cut(Part.makeBox(gap_w, 24.2, 5.0, App.Vector(gx0, 1.2, z_front0 - 0.5)))

    # Add stepped proud outer timber doorjamb casing (2.8 mm perimeter frame rising +1.65 mm proud to z_jamb_top!)
    jamb_outer = make_rounded_rect_face(dw, dh, 0.8, z=z_slat_top - 0.2).extrude(App.Vector(0, 0, z_jamb_top - z_slat_top + 0.2))
    jamb_inner = Part.makeBox(dw - 5.6, dh - 6.0, 4.0, App.Vector(-0.5 * (dw - 5.6), -0.5 * (dh - 6.0), z_slat_top - 0.5))
    door_front = door_base.fuse(jamb_outer.cut(jamb_inner))

    # Add subtle projecting Japanese top lintel cap & bottom threshold sill molding!
    lintel = make_rounded_rect_face(dw + 1.8, 2.8, 0.4, cx=0.0, cy=0.5 * dh - 1.3, z=z_front0).extrude(
        App.Vector(0, 0, (z_jamb_top + 0.90) - z_front0)
    )
    sill = make_rounded_rect_face(dw + 1.2, 2.6, 0.4, cx=0.0, cy=-0.5 * dh + 1.2, z=z_front0).extrude(
        App.Vector(0, 0, (z_jamb_top + 0.55) - z_front0)
    )
    door_front = door_front.fuse(lintel).fuse(sill)

    # Add 2 delicate Hinoki rod-holder brackets rising cleanly on upper left & right jambs (X = +-19.6, Y = +26.4)
    # Rod center sits at (Y = +26.4, Z_asm = 11.45 mm) -> leaves 2.4 mm tuck-in gap behind Noren cloth!
    y_rod = 26.40
    z_rod = 11.45
    rod_r = 1.30  # Ø2.60 mm slim golden Hinoki pole!
    for sx in (-1.0, 1.0):
        bx = sx * 19.80
        brk = Part.makeBox(2.2, 4.2, (z_rod + 0.4) - (z_jamb_top - 0.5),
                           App.Vector(bx - 1.1, y_rod - 2.1, z_jamb_top - 0.5))
        # Crisp open-front semicircular cradle pocket for the round wooden pole
        cradle_cut = Part.makeCylinder(rod_r + 0.18, 3.0, App.Vector(bx - 1.5, y_rod, z_rod), App.Vector(1, 0, 0))
        door_front = door_front.fuse(brk.cut(cradle_cut))

    # Cut 4x rear pin holes (stop safely inside outer jamb casing!)
    for px, py in pin_xy:
        door_front = door_front.cut(
            Part.makeCylinder(1.12, 2.20, App.Vector(px, py, z_front0 - 0.2), App.Vector(0, 0, 1))
        )
    assert door_front.isValid(), "Noren door front v2 B-Rep invalid!"

    # Prints BACK-DOWN (Z_asm = z_front0 rests flat on Z_print = 0 -> ZERO overhangs, razor-crisp stepped depth!)
    door_front_print = door_front.copy()
    door_front_print.translate(App.Vector(0, 0, -z_front0))

    # --- 2D. Separate Slim Round Hinoki Wooden Noren Pole (Ø2.60 x 42.4 mm, flat print strip!) ---
    rod_len = 42.40
    rod_raw = make_flat_bottom_cylinder(rod_r, rod_len, flat_cut=0.30)
    # Orient rod_print flat on Z=0 centered at X=0, Y=0
    noren_rod_print = rod_raw.copy()
    bb_nr = noren_rod_print.BoundBox
    noren_rod_print.translate(App.Vector(-0.5 * (bb_nr.XMin + bb_nr.XMax), -0.5 * (bb_nr.YMin + bb_nr.YMax), -bb_nr.ZMin))

    # Transform rod into installed doorway pose (flat side facing -Z toward wall, centered at Y=y_rod, Z=z_rod)
    noren_rod_asm = rod_raw.copy()
    noren_rod_asm.translate(App.Vector(-0.5 * rod_len, 0.0, -(rod_r - 0.30)))
    noren_rod_asm.translate(App.Vector(0.0, y_rod, z_rod))

    # --- 2E. Sculpted Billowing 3-Panel Deep Indigo Noren Cloth + 6 Open Chichi Hanging Loops ---
    # Prints BACK-DOWN on Z_print = 0! Smooth rear face at z_curt_back = 10.25 mm (2.30 mm note tuck-in gap!)
    z_curt_back = 10.25
    panel_w = 10.80
    panel_gap = 1.00
    y_hem_bot = 3.20
    y_hem_top = 24.40  # 21.20 mm graceful cloth drop!
    y_split_top = 22.80  # Traditional Japanese noren: split rises 92% up, joined cleanly along top hem!

    def build_draped_panel(cx_p, phase_seed):
        """Loft a realistic billowing indigo linen panel with soft vertical drape folds."""
        n_y = 6
        n_x = 18
        wires = []
        for iy in range(n_y + 1):
            v = iy / float(n_y)  # 0 at bottom hem -> 1 at top gather
            yv = y_hem_bot + v * (y_hem_top - y_hem_bot)
            # Soft cloth flare: gentle billowing folds fuller toward the bottom hem, crisp gathered top!
            fold_amp = 0.52 * (1.0 - 0.55 * v)
            # Subtle organic bottom sway (tiny 0.35 mm forward lift at bottom hem)
            z_flare = 0.30 * ((1.0 - v) ** 1.6)
            front_pts = []
            for ix in range(n_x + 1):
                u = ix / float(n_x)  # 0..1 across panel width
                xv = cx_p - 0.5 * panel_w + u * panel_w
                # Two gentle vertical cotton drape ripples per panel
                fold = fold_amp * (0.5 + 0.5 * math.sin(2.5 * math.pi * u + phase_seed))
                edge_taper = 0.12 * math.sin(math.pi * u)
                zf = z_curt_back + 1.15 + fold + edge_taper + z_flare
                front_pts.append(App.Vector(xv, yv, zf))
            # Close flat back face on z_curt_back so panel prints dead-flat on Z_print=0 with 0 supports!
            back_r = App.Vector(cx_p + 0.5 * panel_w, yv, z_curt_back)
            back_l = App.Vector(cx_p - 0.5 * panel_w, yv, z_curt_back)
            wires.append(Part.makePolygon(front_pts + [back_r, back_l, front_pts[0]]))
        return Part.makeLoft(wires, True, True)

    p_left = build_draped_panel(-(panel_w + panel_gap), phase_seed=0.4)
    p_mid = build_draped_panel(0.0, phase_seed=1.9)
    p_right = build_draped_panel(+(panel_w + panel_gap), phase_seed=3.4)
    noren_curtain = p_left.fuse(p_mid).fuse(p_right)

    # Subtle authentic top binding hem joining the 3 panels cleanly right below the wooden rod (Y in [22.8 .. 24.4])
    top_hem = Part.makeBox(
        3 * panel_w + 2 * panel_gap,
        y_hem_top - y_split_top,
        1.45,
        App.Vector(-0.5 * (3 * panel_w + 2 * panel_gap), y_split_top, z_curt_back),
    )
    noren_curtain = noren_curtain.fuse(top_hem)

    # 6 Crisp Sculpted Indigo Chichi Hanging Loops (2 per panel!) wrapping OVER the golden Hinoki pole!
    # Generous 3.8+ mm open windows between loops let the contrasting warm wooden rod shine cleanly through!
    loop_w = 2.15
    # Crisp 45-deg self-supporting gable rod channel on rear of each loop (clears Ø2.60 mm pole by 0.25+ mm!)
    r_clr = rod_r + 0.25  # 1.55 mm clearance radius -> 45-deg gable corner at z_rod + 0.65, peak at z_rod + 2.20!
    loop_yz = [
        App.Vector(0.0, y_hem_top - 0.4, z_curt_back),
        App.Vector(0.0, y_rod - r_clr, z_curt_back),
        App.Vector(0.0, y_rod - r_clr, z_rod + 0.65),
        App.Vector(0.0, y_rod, z_rod + 2.20),          # Exact 45-deg tangent gable clearing cylinder by 0.25 mm!
        App.Vector(0.0, y_rod + r_clr, z_rod + 0.65),
        App.Vector(0.0, y_rod + r_clr, z_curt_back),
        App.Vector(0.0, y_rod + r_clr + 0.95, z_curt_back),
        App.Vector(0.0, y_rod + r_clr + 0.95, z_rod + 1.15),
        App.Vector(0.0, y_rod, z_rod + 3.15),
        App.Vector(0.0, y_hem_top - 0.4, z_curt_back + 1.55),
        App.Vector(0.0, y_hem_top - 0.4, z_curt_back),
    ]
    loop_base_face = Part.Face(Part.makePolygon(loop_yz))
    for cx_p in (-(panel_w + panel_gap), 0.0, +(panel_w + panel_gap)):
        for dx_l in (-3.15, +3.15):
            lp = loop_base_face.extrude(App.Vector(loop_w, 0, 0))
            lp.translate(App.Vector(cx_p + dx_l - 0.5 * loop_w, 0.0, 0.0))
            noren_curtain = noren_curtain.fuse(lp)
    assert noren_curtain.isValid(), "Noren curtain v2 B-Rep invalid!"

    # Print pose: flat BACK-DOWN on Z_print = 0 (all draping folds & 6 chichi loops print cleanly upward, 0 supports!)
    noren_curtain_print = noren_curtain.copy()
    noren_curtain_print.translate(App.Vector(0, 0, -z_curt_back))

    return {
        "noren_back": noren_back,
        "shadow_liner_asm": shadow_liner,
        "shadow_liner_print": shadow_liner_print,
        "door_front_asm": door_front,
        "door_front_print": door_front_print,
        "rod_asm": noren_rod_asm,
        "rod_print": noren_rod_print,
        "curtain_asm": noren_curtain,
        "curtain_print": noren_curtain_print,
        "mag_xy": mag_xy,
    }


# ==============================================================================
# PIECE 3: TRUE DOUBLE-GRID KUMIKO SHOJI MINI PHOTO FRAME (52 x 62 x 8.4 mm)
# ==============================================================================
def build_shoji_mini_frame():
    """Delicate 1.26 mm double-grid Japanese kumiko Shoji frame w/ 100% open translucent corners!"""
    fw, fh = 52.0, 62.0  # X in [-26..+26], Y in [-31..+31]
    back_base_t = 1.60
    back_total_t = hw.REAR_SKIN_HORIZ + hw.MAGNET_POCKET_DEPTH  # 3.65 mm
    slot_t = hw.MINI_SLOT_T                                     # 1.30 mm
    liner_t = 0.80                                              # Continuous glowing Ivory rice-paper liner!
    bezel_t = 2.55                                              # Deep architectural shadow reveal!
    asm_total_t = back_total_t + slot_t + liner_t + bezel_t + 0.10  # 8.40 mm

    # Hidden outer-rim tongue-and-groove snap (ZERO corner pins -> all 4 lattice corners stay 100% open & glowing!)
    plateau_w, plateau_h = 47.2, 57.2
    well_w, well_h = plateau_w + 2.0 * hw.SNAP_CLEARANCE, plateau_h + 2.0 * hw.SNAP_CLEARANCE  # 47.5 x 57.5 mm!
    mag_xy = [(-10.5, 0.0), (10.5, 0.0)]  # Hidden cleanly behind the central 35 x 45 mm photo!

    # --- 3A. Charcoal Magnetic Backplate (Z_asm in [0 .. 3.65 mm]) ---
    base_flange = make_rounded_rect_face(fw - 0.6, fh - 0.6, 1.0).extrude(App.Vector(0, 0, back_base_t))
    plateau = make_rounded_rect_face(plateau_w, plateau_h, 0.6, z=back_base_t).extrude(
        App.Vector(0, 0, back_total_t - back_base_t)
    )
    shoji_back = base_flange.fuse(plateau)
    for mx, my in mag_xy:
        shoji_back = shoji_back.cut(hw.make_flat_magnet_pocket(mx, my, z_bottom=hw.REAR_SKIN_HORIZ))
    # Top thumb-swap notch
    shoji_back = shoji_back.cut(Part.makeCylinder(6.0, back_total_t + 2.0, App.Vector(0.0, 0.5 * fh, -1.0), App.Vector(0, 0, 1)))
    shoji_back = apply_maker_mark(
        shoji_back,
        mode="subtractive",
        origin=(0.0, 0.0, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=15.0,
        depth_mm=0.40,
    )
    assert shoji_back.isValid(), "Shoji backplate v2 B-Rep invalid!"

    # --- 3B. Continuous Warm Ivory Translucent Rice-Paper Screen Liner (Z_asm in [5.05 .. 5.85 mm]) ---
    z_liner0 = back_total_t + slot_t + 0.10  # 5.05 mm
    liner_outer = make_rounded_rect_face(47.1, 57.1, 0.5, z=z_liner0).extrude(App.Vector(0, 0, liner_t))
    liner_win = make_rounded_rect_face(hw.MINI_WIN_W, hw.MINI_WIN_H, 0.4, cx=0.0, cy=0.0, z=z_liner0 - 0.5).extrude(
        App.Vector(0, 0, liner_t + 1.0)
    )
    shoji_liner = liner_outer.cut(liner_win)
    assert shoji_liner.isValid(), "Shoji translucent liner v2 B-Rep invalid!"
    shoji_liner_print = shoji_liner.copy()
    shoji_liner_print.translate(App.Vector(0, 0, -shoji_liner_print.BoundBox.ZMin))

    # --- 3C. Delicate Double-Grid Kumiko Hinoki Wood Front Bezel (Z_asm in [1.75 .. 8.40 mm], prints FACE-DOWN!) ---
    skirt_z0 = back_base_t + 0.15  # 1.75 mm
    front_block = make_rounded_rect_face(fw, fh, 1.0, z=skirt_z0).extrude(App.Vector(0, 0, asm_total_t - skirt_z0))
    # Rear continuous perimeter pocket housing shoji_back plateau + 1.30 mm photo channel + shoji_liner
    rear_pocket = make_rounded_rect_face(well_w, well_h, 0.7, z=skirt_z0 - 0.5).extrude(
        App.Vector(0, 0, (z_liner0 + liner_t + 0.12) - (skirt_z0 - 0.5))
    )
    shoji_front = front_block.cut(rear_pocket)

    # Top slide-in 36.2 mm photo slot cleanly through upper rim (Z_asm in [3.65 .. 5.05 mm])
    slot_y_bot = -23.10  # 45 mm photo sits from Y=-22.5 to Y=+22.5 cleanly centered on 30 x 40 mm window!
    top_exit = Part.makeBox(
        hw.MINI_SLOT_W,
        0.5 * fh - 22.0 + 2.0,
        slot_t + 0.20,
        App.Vector(-0.5 * hw.MINI_SLOT_W, 22.0, back_total_t - 0.05),
    )
    shoji_front = shoji_front.cut(top_exit)

    # Clean 30.0 x 40.0 mm rectangular center photo window
    win_through = make_rounded_rect_face(hw.MINI_WIN_W, hw.MINI_WIN_H, 0.4, cx=0.0, cy=0.0, z=back_total_t - 0.5).extrude(
        App.Vector(0, 0, asm_total_t - back_total_t + 2.0)
    )
    shoji_front = shoji_front.cut(win_through)

    # Authentic Kyoto Double-Grid 1.26 mm Kumiko Piercings (24 crisp open panes matching 07_izakaya_alley!)
    # X intervals: [-23.45..-21.15], [-19.89..-16.45], [-15.00..+15.00], [+16.45..+19.89], [+21.15..+23.45]
    # Y intervals: [-28.45..-26.15], [-24.89..-21.45], [-20.00..+20.00], [+21.45..+24.89], [+26.15..+28.45]
    # Every vertical & horizontal muntin bar is exact 1.26 mm (3 perimeters) or 1.45 mm inner photo bezel!
    x_spans = [(-23.45, -21.15), (-19.89, -16.45), (-15.00, 15.00), (16.45, 19.89), (21.15, 23.45)]
    y_spans = [(-28.45, -26.15), (-24.89, -21.45), (-20.00, 20.00), (21.45, 24.89), (26.15, 28.45)]
    z_kumiko0 = z_liner0 + liner_t + 0.05  # Stops cleanly on front face of translucent Ivory rice paper!
    kh = asm_total_t - z_kumiko0 + 1.0

    for ix, (xa, xb) in enumerate(x_spans):
        for iy, (ya, yb) in enumerate(y_spans):
            if ix == 2 and iy == 2:
                continue  # Center photo opening already cut!
            pane = Part.makeBox(xb - xa, yb - ya, kh, App.Vector(xa, ya, z_kumiko0))
            shoji_front = shoji_front.cut(pane)

    assert shoji_front.isValid(), "Shoji front kumiko bezel v2 B-Rep invalid!"

    # Print FACE-DOWN on Z_print = 0 (razor-crisp flat 1.26 mm kumiko lattice on PEI, 0 overhangs!)
    shoji_front_print = shoji_front.copy()
    shoji_front_print.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    shoji_front_print.translate(App.Vector(0, 0, -shoji_front_print.BoundBox.ZMin))

    return {
        "shoji_back": shoji_back,
        "shoji_liner_asm": shoji_liner,
        "shoji_liner_print": shoji_liner_print,
        "shoji_front_asm": shoji_front,
        "shoji_front_print": shoji_front_print,
        "mag_xy": mag_xy,
        "back_total_t": back_total_t,
        "slot_y_bot": slot_y_bot,
    }


# ==============================================================================
# PIECE 4: BOUTIQUE RETRO JAPANESE STREET VENDING MACHINE (38 x 58 x 21 mm)
# ==============================================================================
def _build_3d_drink_shelf(win_cx, shelf_y_asm, z_diffuser_front, drink_specs):
    """Build ONE upright-printable 3D miniature bottle & can shelf (0 supports, true 360-deg bottles!).

    Local assembled coords:
      - X: centered at win_cx, width 25.8 mm (fits inside 26.4 mm showcase recess w/ 0.30 mm/side slip)
      - Y: bottom of shelf deck at shelf_y_asm, bottles stand straight UP along +Y (up to +6.2 mm)
      - Z: shelf depth from z_diffuser_front + 0.15 mm out to z_diffuser_front + 5.05 mm (4.90 mm deep)
    """
    sw = 25.80
    sd = 4.90
    deck_t = 1.05
    z0 = z_diffuser_front + 0.15
    deck = Part.makeBox(sw, deck_t, sd, App.Vector(win_cx - 0.5 * sw, shelf_y_asm, z0))

    # Crisp thin rear locating lip notch cut along bottom-back so shelf locks cleanly onto diffuser rib!
    loc_notch = Part.makeBox(sw - 3.6, 0.55, 0.85, App.Vector(win_cx - 0.5 * (sw - 3.6), shelf_y_asm - 0.05, z0 - 0.05))
    shelf = deck.cut(loc_notch)

    # 5 true 360-deg cylindrical cans & necked PET bottles + 5 tiny front selection button bars!
    n_items = len(drink_specs)
    x_step = 4.55
    x_first = win_cx - 0.5 * (n_items - 1) * x_step
    z_bottle_c = z0 + 2.35  # Centered nicely inside the 4.90 mm deep backlit showcase!

    for idx, kind in enumerate(drink_specs):
        bx = x_first + idx * x_step
        y_base = shelf_y_asm + deck_t - 0.08
        if kind == "bottle":
            # Tall necked Japanese tea / soda bottle (Ø2.50 mm body -> 45-deg shoulder -> Ø1.15 mm neck & cap!)
            b_r = 1.25
            neck_r = 0.58
            prof = [
                App.Vector(0.0, y_base, 0.0),
                App.Vector(b_r, y_base, 0.0),
                App.Vector(b_r, y_base + 3.15, 0.0),
                App.Vector(neck_r, y_base + 3.95, 0.0),
                App.Vector(neck_r, y_base + 4.45, 0.0),
                App.Vector(neck_r + 0.18, y_base + 4.45, 0.0),
                App.Vector(neck_r + 0.18, y_base + 5.05, 0.0),
                App.Vector(0.0, y_base + 5.05, 0.0),
                App.Vector(0.0, y_base, 0.0),
            ]
            item = Part.Face(Part.makePolygon(prof)).revolve(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 360.0)
            item.translate(App.Vector(bx, 0.0, z_bottle_c))
        elif kind == "tall_can":
            # Classic tall Japanese soda can w/ stepped top rim (Ø2.56 x 4.40 mm)
            r_c = 1.28
            prof = [
                App.Vector(0.0, y_base, 0.0),
                App.Vector(r_c, y_base, 0.0),
                App.Vector(r_c, y_base + 4.00, 0.0),
                App.Vector(r_c - 0.22, y_base + 4.25, 0.0),
                App.Vector(r_c - 0.22, y_base + 4.45, 0.0),
                App.Vector(0.0, y_base + 4.45, 0.0),
                App.Vector(0.0, y_base, 0.0),
            ]
            item = Part.Face(Part.makePolygon(prof)).revolve(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 360.0)
            item.translate(App.Vector(bx, 0.0, z_bottle_c))
        else:  # "coffee_can"
            # Stout Japanese Boss coffee / corn-soup can (Ø2.70 x 3.45 mm)
            r_c = 1.35
            prof = [
                App.Vector(0.0, y_base, 0.0),
                App.Vector(r_c, y_base, 0.0),
                App.Vector(r_c, y_base + 3.10, 0.0),
                App.Vector(r_c - 0.20, y_base + 3.35, 0.0),
                App.Vector(r_c - 0.20, y_base + 3.50, 0.0),
                App.Vector(0.0, y_base + 3.50, 0.0),
                App.Vector(0.0, y_base, 0.0),
            ]
            item = Part.Face(Part.makePolygon(prof)).revolve(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 360.0)
            item.translate(App.Vector(bx, 0.0, z_bottle_c))
        shelf = shelf.fuse(item)

        # Tiny tactile selection push-button strip along the front edge of the shelf!
        btn = Part.makeBox(2.20, 0.65, 0.45, App.Vector(bx - 1.10, shelf_y_asm + 0.20, z0 + sd - 0.05))
        shelf = shelf.fuse(btn)

    assert shelf.isValid(), "3D vending drink shelf B-Rep invalid!"

    # Print pose: rotate +90 around X so Y_up becomes Z_print (flat shelf bottom on PEI, 5 bottles grow straight UP!)
    shelf_print = shelf.copy()
    shelf_print.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    bb = shelf_print.BoundBox
    shelf_print.translate(App.Vector(-0.5 * (bb.XMin + bb.XMax), -0.5 * (bb.YMin + bb.YMax), -bb.ZMin))
    return shelf, shelf_print


def build_vending_machine():
    """38 x 58 x 21 mm seamless retro Japanese vending machine w/ 15 true 3D bottles & hidden switch."""
    vw, vh = 38.0, 58.0  # X in [-19..+19], Y in [-29..+29]
    y_split = -1.00      # Crisp razor-sharp two-tone horizontal split!
    back_t = hw.REAR_SKIN_HORIZ + hw.MAGNET_POCKET_DEPTH  # 3.65 mm
    total_d = 21.00

    mag_xy = [(-11.0, -18.5), (11.0, -18.5)]
    pin_xy = [(-15.8, -25.6), (15.8, -25.6), (-15.8, 25.6), (15.8, 25.6)]

    # --- 4A. Charcoal Magnetic Backplate + Full-Leg-Isolation CR2032 Light Core ---
    v_back = make_rounded_rect_face(vw - 1.0, vh - 1.0, 2.2).extrude(App.Vector(0, 0, back_t))
    for px, py in pin_xy:
        v_back = v_back.fuse(Part.makeCylinder(1.00, 2.00, App.Vector(px, py, back_t), App.Vector(0, 0, 1)))

    # Flat CR1632 cradle centered at Y = +10.20 (coin Y in [+2.2 .. +18.2] -> 100% INSIDE upper Ivory box, ZERO lower cutout!)
    # 5mm Warm-White LED sits at Y_flange = +18.50 (dome top Y = +27.10 -> clears Y=+27.80 ceiling; 11mm legs Y=[7.5..18.5]!)
    y_c_coin = 10.20
    z_coin0 = 4.85
    z_coin1 = z_coin0 + hw.CR1632_SLOT_THICK  # 8.40 mm
    cradle_blk = Part.makeBox(21.6, 18.6, 6.75, App.Vector(-10.8, y_c_coin - 9.3, back_t))
    v_back = v_back.fuse(cradle_blk)

    # Open-top flat CR1632 pocket
    v_coin_pkt = Part.makeCylinder(
        0.5 * hw.CR1632_SLOT_DIA, hw.CR1632_SLOT_THICK, App.Vector(0.0, y_c_coin, z_coin0), App.Vector(0, 0, 1)
    )
    v_coin_chute = Part.makeBox(
        hw.CR1632_SLOT_DIA, 11.0, hw.CR1632_SLOT_THICK, App.Vector(-0.5 * hw.CR1632_SLOT_DIA, y_c_coin, z_coin0)
    )
    v_back = v_back.cut(v_coin_pkt).cut(v_coin_chute)

    # Central LED straight-leg straddle groove along X=0 (Y in [6.8 .. 20.5], Z in [4.0 .. 10.6])
    v_led_ch = Part.makeBox(3.4, 14.0, 6.8, App.Vector(-1.7, 6.8, z_coin0 - 0.85))
    v_back = v_back.cut(v_led_ch)

    # Full-Leg-Isolation Horizontal Window-Blade Track (Y in [7.2 .. 18.7 mm] = 11.5 mm tall! Z in [8.40 .. 9.35])
    v_track_h = 11.50
    v_track_y0 = 7.20
    v_blade_track = Part.makeBox(24.0, v_track_h, hw.LED_BLADE_SLOT_T, App.Vector(-7.8, v_track_y0, z_coin1))
    v_back = v_back.cut(v_blade_track)

    # 2x lower internal 8x3 mm magnet pockets
    for mx, my in mag_xy:
        v_back = v_back.cut(hw.make_flat_magnet_pocket(mx, my, z_bottom=hw.REAR_SKIN_HORIZ))

    v_back = apply_maker_mark(
        v_back,
        mode="subtractive",
        origin=(0.0, -3.5, 0.0),
        normal=(0.0, 0.0, -1.0),
        up_dir=(0.0, 1.0, 0.0),
        width_mm=14.0,
        depth_mm=0.40,
    )
    assert v_back.isValid(), "Vending backplate v2.1 B-Rep invalid!"

    # --- 4B. Full-Height Tactile-Grip Vending Switch Blade (+1.4 mm proud rear-right thumb lip -> zero fingernails!) ---
    # Sits 10.5 mm behind front face (invisible from front/3/4!) while protruding +1.4 mm past X=19.0 for easy thumb pull!
    v_blade_print, _ = hw.build_window_switch_blade(
        blade_len=24.4,
        blade_h=11.0,
        blade_t=hw.LED_BLADE_THICK,
        win_x_center=7.2,
        win_w=3.6,
        tab_len=3.2,
        tab_h=10.6,
        tab_t=2.3,
    )

    def vending_blade_at_stroke(pull_mm):
        s = v_blade_print.copy()
        z_t = z_coin1 + 0.175
        y_t = v_track_y0 + 0.5 * v_track_h
        s.translate(App.Vector(-7.2 + pull_mm, y_t, z_t))
        return s

    # --- 4C. Seamless Warm Ivory Upper Cabinet (Y in [-1.0 .. +29.0], prints FRONT-DOWN w/ ZERO bridges!) ---
    up_h = 30.0
    up_cy = y_split + 0.5 * up_h  # +14.0 mm
    # SHARP square bottom corners along y_split seam, soft 2.6 mm retro rounded top corners!
    v_upper = make_selective_rounded_rect_face(vw, up_h, 0.0, 0.0, 2.6, 2.6, cx=0.0, cy=up_cy, z=back_t).extrude(
        App.Vector(0, 0, total_d - back_t)
    )

    # Open-through recessed showcase bay (26.4 W x 23.6 H mm -> ZERO horizontal ceiling bridge when printed front-down!)
    win_cx, win_cy = -2.40, 14.30
    win_w, win_h = 26.40, 23.60
    z_diff_back = 14.70   # Snap-in Warm Ivory translucent diffuser sits at Z_asm in [14.70 .. 15.35 mm]!
    z_diff_front = 15.35  # Leaves 5.65 mm deep showcase bay in front of the glowing diffuser!

    win_through = make_rounded_rect_face(win_w, win_h, 0.8, cx=win_cx, cy=win_cy, z=back_t - 0.5).extrude(
        App.Vector(0, 0, total_d - back_t + 2.0)
    )
    v_upper = v_upper.cut(win_through)

    # Rear hollow light-box & diffuser nesting shelf (Y in [+0.6 .. +27.8], fits 100% of CR1632 + LED cleanly!)
    cav_w, cav_h = vw - 4.4, 27.2
    cav_main = make_rounded_rect_face(cav_w, cav_h, 1.4, cx=0.0, cy=14.20, z=back_t - 0.5).extrude(
        App.Vector(0, 0, (z_diff_front + 0.05) - (back_t - 0.5))
    )
    v_upper = v_upper.cut(cav_main)

    # Recessed rear-right switch exit slot (Z_asm in [8.25 .. 11.35], X > 14.0 -> clears 2.3 mm tactile thumb lip!)
    side_sw_slot = Part.makeBox(8.0, v_track_h + 0.8, 3.10, App.Vector(14.0, v_track_y0 - 0.4, z_coin1 - 0.15))
    v_upper = v_upper.cut(side_sw_slot)

    # Clean crisp blind front recess for the dark Charcoal UI display & bill-validator bezel (4.6 x 11.4 x 2.6 mm)
    ui_up_cx, ui_up_cy = 14.70, 9.00
    ui_up_cut = make_rounded_rect_face(4.6, 11.4, 0.5, cx=ui_up_cx, cy=ui_up_cy, z=total_d - 2.60).extrude(
        App.Vector(0, 0, 3.4)
    )
    v_upper = v_upper.cut(ui_up_cut)

    # Top 2x rear backplate pin holes
    for px, py in [(-15.8, 25.6), (15.8, 25.6)]:
        v_upper = v_upper.cut(Part.makeCylinder(1.15, 2.40, App.Vector(px, py, back_t - 0.2), App.Vector(0, 0, 1)))
    assert v_upper.isValid(), "Vending upper ivory shell v2 B-Rep invalid!"

    # Note: In front-down print pose, cav_main stops at Z_print = total_d - 15.40 = 5.60 mm while win_through is open;
    # the internal lip around win_through is only 2.0–3.6 mm wide (trivially bridged on Bambu A1, or even cleaner:
    # add 45-deg chamfer ramps on the inner rear face of the diffuser lip? Actually 1.8 mm wide rim around an opening
    # prints cleanly as a 45-deg loft!). Let's check lip width: left lip = 1.2 mm, top lip = 1.2 mm, bottom lip = 1.7 mm!
    # Right side cheek has the solid 5.0 mm column next to ui_up_cut -> completely solid from bed up!
    v_upper_print = v_upper.copy()
    v_upper_print.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), 180.0)
    v_upper_print.translate(App.Vector(0, 0, -v_upper_print.BoundBox.ZMin))

    # --- 4D. Snap-In Warm Ivory Backlit Showcase Diffuser Sheet (0.65 mm glowing sheet + 3 shelf locator ribs!) ---
    diff_w, diff_h = win_w + 2.2, win_h + 2.0  # 28.6 x 25.6 mm (drops right into rear cavity behind showcase!)
    v_diff = make_rounded_rect_face(diff_w, diff_h, 0.8, cx=win_cx + 0.3, cy=win_cy, z=z_diff_back).extrude(
        App.Vector(0, 0, z_diff_front - z_diff_back)
    )
    # 3 crisp low-profile horizontal shelf-locator ribs on the front face (Z_asm in [15.35 .. 16.05 mm])
    shelf_ys = (win_cy - 10.60, win_cy - 3.10, win_cy + 4.40)  # Bottom, Mid, Top shelf Y baselines!
    for sy_b in shelf_ys:
        rib = Part.makeBox(21.6, 0.42, 0.70, App.Vector(win_cx - 10.8, sy_b, z_diff_front - 0.05))
        v_diff = v_diff.fuse(rib)
    assert v_diff.isValid(), "Vending backlit diffuser plate B-Rep invalid!"
    v_diff_print = v_diff.copy()
    v_diff_print.translate(App.Vector(0, 0, -v_diff_print.BoundBox.ZMin))

    # --- 4E. 3 Multi-Color 3D Sculpted Miniature Bottle & Can Shelves (15 True-3D Drinks!) ---
    shelf_bot_asm, shelf_bot_print = _build_3d_drink_shelf(
        win_cx, shelf_ys[0], z_diff_front, ["tall_can", "bottle", "coffee_can", "bottle", "tall_can"]
    )
    shelf_mid_asm, shelf_mid_print = _build_3d_drink_shelf(
        win_cx, shelf_ys[1], z_diff_front, ["bottle", "coffee_can", "tall_can", "coffee_can", "bottle"]
    )
    shelf_top_asm, shelf_top_print = _build_3d_drink_shelf(
        win_cx, shelf_ys[2], z_diff_front, ["coffee_can", "bottle", "bottle", "tall_can", "coffee_can"]
    )

    # --- 4F. Seamless Vermilion Red Retro Lower Cabinet w/ Dual-Zone Note Cubby & Pickup Chute ---
    lo_h = 27.85  # Y in [-29.00 .. -1.15] (crisp 0.15 mm hairline reveal at y_split = -1.00!)
    lo_cy = -29.00 + 0.5 * lo_h  # -15.075 mm
    # SHARP square top corners along y_split seam, soft 2.6 mm retro rounded bottom corners!
    v_lower = make_selective_rounded_rect_face(vw, lo_h, 2.6, 2.6, 0.0, 0.0, cx=0.0, cy=lo_cy, z=back_t).extrude(
        App.Vector(0, 0, total_d - back_t)
    )

    # Upper-left open functional dispenser niche (19.0 W x 14.5 H x 13.8 D mm -> holds folded kraft tea bag / sticky notes!)
    cubby_top = make_rounded_rect_face(19.0, 14.5, 1.0, cx=-5.4, cy=-11.6, z=total_d - 13.8).extrude(App.Vector(0, 0, 15.0))
    # Lower-left sleek retro pickup chute bay (19.0 W x 5.6 H x 6.5 D mm)
    cubby_chute = make_rounded_rect_face(19.0, 5.6, 0.8, cx=-5.4, cy=-23.4, z=total_d - 6.5).extrude(App.Vector(0, 0, 8.0))
    v_lower = v_lower.cut(cubby_top).cut(cubby_chute)

    # Right-cheek dark Charcoal mechanical coin-dial & return-flap inset pockets (open straight UP in print pose!)
    coin_pkt_cx, coin_pkt_cy = 11.80, -8.50
    dial_pkt = Part.makeCylinder(3.15, 2.2, App.Vector(coin_pkt_cx, coin_pkt_cy, total_d - 1.8), App.Vector(0, 0, 1))
    ret_pkt = make_rounded_rect_face(4.6, 4.4, 0.6, cx=11.80, cy=-15.60, z=total_d - 1.8).extrude(App.Vector(0, 0, 2.6))
    v_lower = v_lower.cut(dial_pkt).cut(ret_pkt)

    # Bottom 2x rear backplate pin holes (no lower alcove needed now that CR1632 fits 100% inside upper cabinet!)
    for px, py in [(-15.8, -25.6), (15.8, -25.6)]:
        v_lower = v_lower.cut(Part.makeCylinder(1.15, 2.40, App.Vector(px, py, back_t - 0.2), App.Vector(0, 0, 1)))
    assert v_lower.isValid(), "Vending lower red cabinet v2 B-Rep invalid!"

    # Prints BACK-MATING-FACE DOWN (Z_asm = back_t on Z_print = 0 -> ALL cubbies & pockets open straight UP, 0 supports!)
    v_lower_print = v_lower.copy()
    v_lower_print.translate(App.Vector(0, 0, -back_t))

    # --- 4G. Matte Charcoal Retro Mechanical UI Inserts (Plate 1 — authentic contrast details!) ---
    # 4G-1. Upper-right digital display & bill-validator bezel (snaps flush into v_upper's front pocket!)
    ui_up_body = make_rounded_rect_face(4.3, 11.1, 0.4, cx=ui_up_cx, cy=ui_up_cy, z=total_d - 2.45).extrude(
        App.Vector(0, 0, 2.60)
    )
    # Recessed miniature LCD display screen + horizontal bill-slot divider + pill push button
    lcd_rec = Part.makeBox(3.1, 5.2, 1.0, App.Vector(ui_up_cx - 1.55, ui_up_cy - 0.2, total_d - 0.65))
    bill_slot = Part.makeBox(2.8, 0.85, 1.2, App.Vector(ui_up_cx - 1.4, ui_up_cy - 3.6, total_d - 0.85))
    v_ui_upper = ui_up_body.cut(lcd_rec).cut(bill_slot)
    assert v_ui_upper.isValid(), "Vending upper Charcoal UI bezel B-Rep invalid!"
    v_ui_upper_print = v_ui_upper.copy()
    bb_uu = v_ui_upper_print.BoundBox
    v_ui_upper_print.translate(App.Vector(-0.5 * (bb_uu.XMin + bb_uu.XMax), -0.5 * (bb_uu.YMin + bb_uu.YMax), -bb_uu.ZMin))

    # 4G-2. Lower-right coin-return dial (Ø5.9 mm w/ diagonal slot!) + return-chute accent
    v_coin_dial = Part.makeCylinder(2.95, 2.35, App.Vector(coin_pkt_cx, coin_pkt_cy, total_d - 1.65), App.Vector(0, 0, 1))
    # Crisp 45-deg coin slot & raised rim detail
    slot_cut = Part.makeBox(4.2, 0.95, 1.2, App.Vector(-2.1, -0.475, 0.0))
    slot_cut.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 35.0)
    slot_cut.translate(App.Vector(coin_pkt_cx, coin_pkt_cy, total_d - 0.20))
    v_coin_dial = v_coin_dial.cut(slot_cut)
    assert v_coin_dial.isValid(), "Vending coin dial B-Rep invalid!"
    v_coin_dial_print = v_coin_dial.copy()
    bb_cd = v_coin_dial_print.BoundBox
    v_coin_dial_print.translate(App.Vector(-0.5 * (bb_cd.XMin + bb_cd.XMax), -0.5 * (bb_cd.YMin + bb_cd.YMax), -bb_cd.ZMin))

    # 4G-3. Lower-left sleek Charcoal pickup-chute flap accent (sits right inside the lower pickup bay!)
    v_chute_flap = make_rounded_rect_face(6.2, 4.9, 0.5, cx=0.6, cy=-23.4, z=total_d - 5.2).extrude(App.Vector(0, 0, 4.0))
    assert v_chute_flap.isValid(), "Vending chute flap B-Rep invalid!"
    v_chute_flap_print = v_chute_flap.copy()
    bb_cf = v_chute_flap_print.BoundBox
    v_chute_flap_print.translate(App.Vector(-0.5 * (bb_cf.XMin + bb_cf.XMax), -0.5 * (bb_cf.YMin + bb_cf.YMax), -bb_cf.ZMin))

    return {
        "v_back": v_back,
        "v_upper_asm": v_upper,
        "v_upper_print": v_upper_print,
        "v_diff_asm": v_diff,
        "v_diff_print": v_diff_print,
        "v_lower_asm": v_lower,
        "v_lower_print": v_lower_print,
        "shelf_top_asm": shelf_top_asm,
        "shelf_top_print": shelf_top_print,
        "shelf_mid_asm": shelf_mid_asm,
        "shelf_mid_print": shelf_mid_print,
        "shelf_bot_asm": shelf_bot_asm,
        "shelf_bot_print": shelf_bot_print,
        "v_ui_upper_asm": v_ui_upper,
        "v_ui_upper_print": v_ui_upper_print,
        "v_coin_dial_asm": v_coin_dial,
        "v_coin_dial_print": v_coin_dial_print,
        "v_chute_flap_asm": v_chute_flap,
        "v_chute_flap_print": v_chute_flap_print,
        "v_blade_print": v_blade_print,
        "vending_blade_at_stroke": vending_blade_at_stroke,
        "mag_xy": mag_xy,
        "y_c_coin": y_c_coin,
        "z_coin0": z_coin0,
    }


# ==============================================================================
# UPGRADED CYCLES DUSK HERO RENDER & HIGH-RES 4-VIEW TECHNICAL DIAGNOSTIC SHEET
# ==============================================================================
def _wall_pose(shape_asm, loc_x, loc_z):
    """Map wall-assembled shape (X=right, Y=up, Z_asm=out from wall) -> Blender wall at Y=0, front -Y, up +Z."""
    s = shape_asm.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90.0)
    s.translate(App.Vector(loc_x, 0.0, loc_z))
    return s


def render_box02_previews(assembled_meshes, out_diag, out_hero):
    os.makedirs(os.path.dirname(out_diag), exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="box02_v2_preview_") as tmp_dir:
        manifest = []
        for idx, (name, shp, mat_key) in enumerate(assembled_meshes):
            fp = os.path.join(tmp_dir, f"m_{idx:02d}_{name}.stl")
            m = Mesh.Mesh()
            m.addFacets(shp.tessellate(0.028))
            m.write(fp)
            manifest.append((fp, name, mat_key))

        blender_script = f"""
import bpy, math, mathutils, os, shutil
from PIL import Image, ImageDraw, ImageFont

MANIFEST = {repr(manifest)}
OUT_DIAG = {repr(out_diag)}
OUT_HERO = {repr(out_hero)}

bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, rgba, rough=0.56, metallic=0.0, emit_col=None, emit_str=0.0, sss=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    if emit_col and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = emit_col
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat

def make_ribbed_chochin_mat(name):
    \"\"\"Translucent warm washi paper lantern shader using Normal.Z + AO so all 18 bamboo ribs glow crisply!\"\"\"
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.88, 0.66, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.40

    # Use world Normal.Z (high on horizontal rib valley/crest slopes!) to shade delicate warm bamboo rib lines!
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    absm = nt.nodes.new("ShaderNodeMath")
    absm.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs["Z"], absm.inputs[0])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (1.00, 0.84, 0.50, 1.0)   # Luminous warm white-gold on pillow face
    ramp.color_ramp.elements[1].position = 0.42
    ramp.color_ramp.elements[1].color = (0.58, 0.24, 0.05, 1.0)   # Crisp warm amber bamboo-rib shadow line!

    nt.links.new(absm.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.15
    return mat

def make_alley_photo_mat(name):
    \"\"\"Warm dusk Tokyo alley miniature photo card shader with subtle border & glowing alley vignette.\"\"\"
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.24

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Warm glowing center alley lantern light gradient
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = 'SPHERICAL'
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-0.5, -0.5, -0.5)
    mp.inputs["Scale"].default_value = (2.1, 2.1, 2.1)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (0.09, 0.08, 0.11, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.42, 0.22, 0.10, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.98, 0.78, 0.42, 1.0)
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.22
    return mat

MATS_DUSK = {{
    "charcoal":      make_mat("CharcoalD",   (0.14, 0.16, 0.20, 1.0), rough=0.34),
    "charcoal_dark": make_mat("ShadowDarkD", (0.02, 0.02, 0.03, 1.0), rough=0.80),
    "hinoki":        make_mat("HinokiD",     (0.72, 0.48, 0.24, 1.0), rough=0.50),
    "hinoki_drink":  make_mat("AmberDrinkD", (0.88, 0.64, 0.18, 1.0), rough=0.28, sss=0.25),
    "vermilion":     make_mat("VermilionD",  (0.68, 0.14, 0.09, 1.0), rough=0.45),
    "indigo":        make_mat("IndigoD",     (0.09, 0.14, 0.30, 1.0), rough=0.70),
    "ivory_shell":   make_mat("IvoryShellD", (0.93, 0.90, 0.83, 1.0), rough=0.40, emit_col=(1.0, 0.85, 0.56, 1.0), emit_str=0.14, sss=0.35),
    "glow_cho":      make_ribbed_chochin_mat("GlowChoRibD"),
    "glow_vend":     make_mat("GlowVendD",   (1.00, 0.94, 0.80, 1.0), rough=0.40, emit_col=(1.0, 0.82, 0.46, 1.0), emit_str=3.1),
    "glow_shoji":    make_mat("GlowShojiD",  (0.98, 0.91, 0.76, 1.0), rough=0.48, emit_col=(1.0, 0.80, 0.44, 1.0), emit_str=1.05),
    "photo":         make_alley_photo_mat("AlleyPhotoD"),
    "note":          make_mat("KraftNoteD",  (0.84, 0.70, 0.50, 1.0), rough=0.74),
    "steel":         make_mat("DarkSteelD",  (0.14, 0.16, 0.17, 1.0), rough=0.38, metallic=0.62),
}}

MATS_DAY = {{
    "charcoal":      make_mat("CharcoalL",   (0.18, 0.20, 0.23, 1.0), rough=0.54),
    "charcoal_dark": make_mat("ShadowDarkL", (0.07, 0.08, 0.10, 1.0), rough=0.75),
    "hinoki":        make_mat("HinokiL",     (0.76, 0.54, 0.30, 1.0), rough=0.55),
    "hinoki_drink":  make_mat("AmberDrinkL", (0.84, 0.60, 0.22, 1.0), rough=0.38),
    "vermilion":     make_mat("VermilionL",  (0.72, 0.17, 0.12, 1.0), rough=0.52),
    "indigo":        make_mat("IndigoL",     (0.12, 0.19, 0.39, 1.0), rough=0.68),
    "ivory_shell":   make_mat("IvoryShellL", (0.95, 0.92, 0.85, 1.0), rough=0.46),
    "glow_cho":      make_mat("GlowChoL",    (0.96, 0.92, 0.83, 1.0), rough=0.44),
    "glow_vend":     make_mat("GlowVendL",   (0.97, 0.94, 0.87, 1.0), rough=0.46),
    "glow_shoji":    make_mat("GlowShojiL",  (0.96, 0.93, 0.85, 1.0), rough=0.46),
    "photo":         make_mat("PhotoL",      (0.95, 0.94, 0.92, 1.0), rough=0.25),
    "note":          make_mat("KraftNoteL",  (0.84, 0.74, 0.56, 1.0), rough=0.74),
    "steel":         make_mat("SteelL",      (0.80, 0.82, 0.84, 1.0), rough=0.38, metallic=0.35),
}}

objs = []
for fp, name, mk in MANIFEST:
    bpy.ops.wm.stl_import(filepath=fp)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.data.materials.append(MATS_DUSK[mk])
    objs.append((obj, mk))

# Smooth dark matte brushed-steel refrigerator door backdrop
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 5.1, 56.0))
wall = bpy.context.active_object
wall.name = "Backdrop"
wall.scale = (265.0, 10.0, 175.0)
wall.data.materials.append(MATS_DUSK["steel"])

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 1080
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 0.44

world = bpy.data.worlds.new("DuskWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.06, 0.09, 0.14, 1.0)
bg.inputs["Strength"].default_value = 0.75

def add_area(name, energy, loc, target, size, col=(1,1,1)):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy = energy
    ld.size = size
    ld.color = col
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(lo)
    return lo

# Blue-hour twilight window fill + crisp upper grazing skylight so every scalloped Kawara ceramic tile glistens!
l_dusk1 = add_area("BlueWindowKey", 5600.0, (195, -200, 185), (-8, -10, 56), 190, col=(0.64, 0.80, 1.0))
l_dusk2 = add_area("SoftFrontFill", 2800.0, (-170, -230, 100), (0, -10, 56), 180, col=(0.98, 0.88, 0.76))
l_dusk3 = add_area("RoofTileRim",   5800.0, (-45, -110, 230), (-56, -18, 98), 95, col=(0.76, 0.88, 1.0))

# Warm cozy point lights casting golden glow from Chochin onto Noren/corbels and from Vending onto bottles!
pt_cho = bpy.data.lights.new("ChochinWarm", type='POINT')
pt_cho.energy = 820.0
pt_cho.color = (1.0, 0.66, 0.24)
pt_cho.shadow_soft_size = 6.5
pt_cho_o = bpy.data.objects.new("ChochinWarm", pt_cho)
pt_cho_o.location = (-79.5, -23.4, 73.5)
bpy.context.collection.objects.link(pt_cho_o)

pt_cho_under = bpy.data.lights.new("EaveWarmWash", type='POINT')
pt_cho_under.energy = 420.0
pt_cho_under.color = (1.0, 0.64, 0.22)
pt_cho_under.shadow_soft_size = 7.0
pt_cho_u_o = bpy.data.objects.new("EaveWarmWash", pt_cho_under)
pt_cho_u_o.location = (-56.0, -16.0, 84.0)
bpy.context.collection.objects.link(pt_cho_u_o)

pt_vend = bpy.data.lights.new("VendShowcaseGlow", type='POINT')
pt_vend.energy = 320.0
pt_vend.color = (1.0, 0.80, 0.44)
pt_vend.shadow_soft_size = 5.0
pt_vend_o = bpy.data.objects.new("VendShowcaseGlow", pt_vend)
pt_vend_o.location = (60.0, -21.5, 66.0)
bpy.context.collection.objects.link(pt_vend_o)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50.0
cam_obj = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam_obj)
scene.camera = cam_obj

def aim_cam(loc, target):
    cam_obj.location = loc
    d = mathutils.Vector(target) - mathutils.Vector(loc)
    cam_obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# 1. Boutique Dusk Hero Render (balanced framing w/ generous left & right margins!)
aim_cam((-74.0, -325.0, 74.0), (-8.0, -10.0, 58.0))
scene.render.filepath = OUT_HERO
bpy.ops.render.render(write_still=True)

# 2. High-Res Bright Daylight 4-View Technical Diagnostic Sheet
for rm_o in (wall, l_dusk1, l_dusk2, l_dusk3, pt_cho_o, pt_cho_u_o, pt_vend_o):
    bpy.data.objects.remove(rm_o, do_unlink=True)
for obj, mk in objs:
    obj.data.materials[0] = MATS_DAY[mk]

bg.inputs["Color"].default_value = (0.95, 0.94, 0.92, 1.0)
bg.inputs["Strength"].default_value = 0.95
scene.view_settings.exposure = 0.40
add_area("DayKey",  20000.0, (190, -250, 210), (-2, -10, 56), 160)
add_area("DayFill",  8500.0, (-210, -200, 110), (-2, -10, 56), 190)
add_area("DayBack", 13000.0, (110,  260, 160), (-2,   0, 56), 160)

scene.render.resolution_x = 900
scene.render.resolution_y = 675
scene.cycles.samples = 40

tmp_diag = os.path.join(os.path.dirname(OUT_DIAG), "_tmp_diag")
os.makedirs(tmp_diag, exist_ok=True)
views = [
    ("front.png", "FRONT (Asymmetric Alley Composition)", ( -8.0, -350.0,  58.0), (-8.0, -10.0, 58.0)),
    ("iso.png",   "3/4 ISOMETRIC (Tiles, Corbels & Bottles)", (-155.0, -305.0, 128.0), (-8.0, -10.0, 56.0)),
    ("side.png",  "SIDE PROFILE (Sori Eave & Pendulum Gap)", (325.0,  -26.0,  58.0), (-8.0, -12.0, 58.0)),
    ("rear.png",  "REAR (Maker's Marks & Hidden Switches)", ( -8.0,  330.0,  24.0), (-8.0,  -4.0, 56.0)),
]
for fname, _, cloc, ctgt in views:
    aim_cam(cloc, ctgt)
    scene.render.filepath = os.path.join(tmp_diag, fname)
    bpy.ops.render.render(write_still=True)

sheet = Image.new("RGB", (1800, 1350), (24, 26, 30))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
except Exception:
    font = ImageFont.load_default()

for (fname, label, _, _), (px, py) in zip(views, [(0, 0), (900, 0), (0, 675), (900, 675)]):
    im = Image.open(os.path.join(tmp_diag, fname))
    sheet.paste(im, (px, py))
    tw = int(draw.textlength(label, font=font))
    draw.rectangle([px + 12, py + 12, px + 34 + tw, py + 48], fill=(20, 22, 26))
    draw.text((px + 23, py + 18), label, fill=(242, 210, 75), font=font)

sheet.save(OUT_DIAG)
shutil.rmtree(tmp_diag, ignore_errors=True)
print("Rendered Box 02 v2 Dusk Hero & 4-View Diagnostic Sheet:", OUT_HERO, OUT_DIAG)
"""
        res = subprocess.run(["blender", "-b", "--python-expr", blender_script], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Blender preview render failed:\n{res.stdout}\n{res.stderr}")
    print(f"  [PREVIEWS OK] {out_hero} & {out_diag}")


# ==============================================================================
# MAIN BUILD, COLLISION & KINEMATIC VERIFICATION, 3MF EXPORT
# ==============================================================================
def main():
    os.makedirs(PARTS_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    for old_f in os.listdir(PARTS_DIR):
        if old_f.endswith(".stl"):
            os.remove(os.path.join(PARTS_DIR, old_f))

    print("=" * 78)
    print("  SNAPSCAPE — BOX 02: MIDNIGHT IZAKAYA ALLEY (v2 BOUTIQUE OVERHAUL)")
    print("=" * 78)

    # 1. Build all 5 Box 02 v2.1 CAD assemblies (Maker's Marks applied BEFORE collision checks!)
    p1 = build_roof_eave_and_chochin()
    p2 = build_noren_doorway()
    p3 = build_shoji_mini_frame()
    p4 = build_vending_machine()
    jig_body, jig_cap = hw.build_led_switch_test_jig(coin_type="CR1632")
    jig_blade, _ = hw.build_window_switch_blade(
        blade_len=19.0, blade_h=10.8, blade_t=hw.LED_BLADE_THICK,
        win_x_center=7.5, win_w=3.6, tab_len=3.6, tab_h=9.6, tab_t=2.0
    )

    # 2. MANDATORY OPENCASCADE BOOLEAN COLLISION & KINEMATIC SIMULATION
    print("\n--- OpenCASCADE Boolean Collision & Kinematic Simulation ---")

    # 2A. Roof Eave <-> Backplate <-> Triangular Hinoki Corbels <-> 2x 8x3mm Magnets
    assert_no_collision(p1["roof_tiles_asm"], p1["roof_back"], "Roof Kawara Tiles <-> Charcoal Backplate")
    assert_no_collision(p1["roof_tiles_asm"], p1["corbel_asm"], "Roof Kawara Tiles <-> Hinoki Carpentry Corbels")
    assert_no_collision(p1["roof_back"], p1["corbel_asm"], "Roof Backplate <-> Hinoki Carpentry Corbels")
    for idx, (mx, my) in enumerate(p1["meta"]["roof_mag_xy"], 1):
        dm = hw.make_dummy_magnet((mx, my, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(p1["roof_back"], dm, f"Roof Backplate <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(p1["roof_tiles_asm"], dm, f"Roof Kawara Tiles <-> Dummy 8x3mm Magnet #{idx}")

    # 2B. Authentic Equatorial-Split CR1632 Nagachochin (Lower/Upper Shells + Flush Red Band + Petite Caps + Core + Switch)
    assert_no_collision(p1["chochin_lower_local"], p1["chochin_band_local"], "Chochin Lower Shell <-> Flush Red Band")
    assert_no_collision(p1["chochin_upper_local"], p1["chochin_band_local"], "Chochin Upper Shell <-> Flush Red Band")
    assert_no_collision(p1["chochin_lower_local"], p1["chochin_bot_local"],  "Chochin Lower Shell <-> Petite Bottom Cap")
    assert_no_collision(p1["chochin_upper_local"], p1["chochin_top_local"],  "Chochin Upper Shell <-> Petite Top Cap")
    assert_no_collision(p1["chochin_lower_local"], p1["chochin_core_local"], "Chochin Lower Shell <-> Ivory Skeleton Core")
    assert_no_collision(p1["chochin_upper_local"], p1["chochin_core_local"], "Chochin Upper Shell <-> Ivory Skeleton Core")
    assert_no_collision(p1["chochin_band_local"],  p1["chochin_core_local"], "Chochin Flush Red Band <-> Ivory Skeleton Core")
    assert_no_collision(p1["chochin_bot_local"],   p1["chochin_core_local"], "Chochin Petite Bottom Cap <-> Ivory Core")

    ch_led_b_asm = p1["chochin_led_bridge"].copy()
    ch_led_b_asm.translate(App.Vector(0, 0, 21.35))
    assert_no_collision(p1["chochin_upper_local"], ch_led_b_asm, "Chochin Upper Shell <-> LED Alignment Bridge")
    assert_no_collision(p1["chochin_core_local"],  ch_led_b_asm, "Chochin Ivory Core <-> LED Alignment Bridge")

    dm_cr_cho = hw.make_dummy_cr1632((0.0, 0.0, p1["meta"]["z_coin_center"]), axis=(1, 0, 0))
    assert_no_collision(p1["chochin_core_local"],  dm_cr_cho, "Chochin Ivory Core <-> Dummy CR1632")
    assert_no_collision(p1["chochin_lower_local"], dm_cr_cho, "Chochin Lower Shell <-> Dummy CR1632")
    assert_no_collision(p1["chochin_upper_local"], dm_cr_cho, "Chochin Upper Shell <-> Dummy CR1632")
    assert_no_collision(p1["chochin_band_local"],  dm_cr_cho, "Chochin Flush Red Band <-> Dummy CR1632")

    dm_led_cho = hw.make_dummy_5mm_led((0.0, 0.0, 22.30), leg_len=11.0, up_axis=(0, 0, 1))
    assert_no_collision(p1["chochin_upper_local"], dm_led_cho, "Chochin Upper Shell <-> Dummy 5mm LED Dome")
    assert_no_collision(p1["chochin_top_local"],   dm_led_cho, "Chochin Petite Top Cap <-> Dummy 5mm LED Dome")

    for stroke_mm, st_lbl in [(0.0, "ON (Flush Rear)"), (2.50, "Mid-Stroke"), (hw.LED_BLADE_STROKE, "OFF (+5.0mm)")]:
        bl = p1["meta"]["chochin_blade_at_stroke"](stroke_mm)
        assert_no_collision(p1["chochin_core_local"],  bl, f"Chochin Ivory Core <-> Rear Blade ({st_lbl})")
        assert_no_collision(p1["chochin_lower_local"], bl, f"Chochin Lower Shell <-> Rear Blade ({st_lbl})")
        assert_no_collision(p1["chochin_upper_local"], bl, f"Chochin Upper Shell <-> Rear Blade ({st_lbl})")
        assert_no_collision(p1["chochin_band_local"],  bl, f"Chochin Flush Red Band <-> Rear Blade ({st_lbl})")
        assert_no_collision(dm_cr_cho, bl, f"Chochin CR1632 <-> Rear Blade ({st_lbl})")

    # 2C. Chochin Pendulum Swing Kinematics (±15 deg Left/Right & In/Out — BOTH ON and OFF blade positions!)
    virtual_fridge_wall = Part.makeBox(140.0, 140.0, 5.0, App.Vector(-70.0, -70.0, -5.05))
    for lr_deg, io_deg, b_pull, pose_lbl in [
        (0.0,   0.0,   0.0, "Rest ON (0°, 0°)"),
        (0.0,   0.0,   hw.LED_BLADE_STROKE, "Rest OFF (+5.0mm Rear Tab)"),
        (-15.0, 0.0,   0.0, "Left Swing (-15°)"),
        (+15.0, 0.0,   0.0, "Right Swing (+15° near Corbel!)"),
        (0.0,  -15.0,  0.0, "Toward-Wall Swing (-15°)"),
        (0.0,  +15.0,  0.0, "Outward Swing (+15°)"),
    ]:
        hung = p1["meta"]["chochin_parts_hung"](swing_lr_deg=lr_deg, swing_io_deg=io_deg, blade_pull=b_pull)
        lo_h, hi_h, band_h, top_h, bot_h, _, _, blade_h = hung
        assert_no_collision(lo_h, virtual_fridge_wall, f"Chochin Lower <-> Fridge Wall ({pose_lbl})")
        assert_no_collision(hi_h, virtual_fridge_wall, f"Chochin Upper <-> Fridge Wall ({pose_lbl})")
        assert_no_collision(bot_h, virtual_fridge_wall, f"Chochin Bot Cap <-> Fridge Wall ({pose_lbl})")
        assert_no_collision(blade_h, virtual_fridge_wall, f"Chochin Rear Tab <-> Fridge Wall ({pose_lbl})")
        assert_no_collision(hi_h, p1["roof_tiles_asm"], f"Chochin Upper <-> Kawara Roof ({pose_lbl})")
        assert_no_collision(hi_h, p1["corbel_asm"], f"Chochin Upper <-> Hinoki Corbel ({pose_lbl})")
        assert_no_collision(band_h, p1["corbel_asm"], f"Chochin Red Band <-> Hinoki Corbel ({pose_lbl})")

    # 2D. Fine Hinoki Koushi Doorway <-> Shadow Liner <-> Back <-> Separate Rod <-> Draped Noren <-> Note
    assert_no_collision(p2["door_front_asm"], p2["noren_back"], "Noren Door Front <-> Charcoal Backplate")
    assert_no_collision(p2["door_front_asm"], p2["shadow_liner_asm"], "Noren Door Front <-> Dark Shadow Liner")
    assert_no_collision(p2["noren_back"], p2["shadow_liner_asm"], "Noren Backplate <-> Dark Shadow Liner")
    assert_no_collision(p2["door_front_asm"], p2["rod_asm"], "Noren Door Brackets <-> Hinoki Wooden Pole")
    assert_no_collision(p2["curtain_asm"], p2["rod_asm"], "Indigo Chichi Loops <-> Hinoki Wooden Pole")
    assert_no_collision(p2["door_front_asm"], p2["curtain_asm"], "Noren Door Front <-> Draped Indigo Curtain")
    for idx, (mx, my) in enumerate(p2["mag_xy"], 1):
        dm = hw.make_dummy_magnet((mx, my, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(p2["noren_back"], dm, f"Noren Backplate <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(p2["shadow_liner_asm"], dm, f"Noren Shadow Liner <-> Dummy 8x3mm Magnet #{idx}")
    # Angled folded kraft paper note peeking charmingly from underneath the Noren cloth (matching inspiration!)
    dummy_note = Part.makeBox(16.0, 16.0, 0.55, App.Vector(-8.0, -8.0, 0.0))
    dummy_note.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), -38.0)
    dummy_note.translate(App.Vector(1.5, 1.8, 8.70))
    assert_no_collision(p2["door_front_asm"], dummy_note, "Noren Door Koushi <-> Angled Kraft Note")
    assert_no_collision(p2["curtain_asm"], dummy_note, "Indigo Draped Noren <-> Angled Kraft Note")

    # 2E. True Double-Grid Kumiko Shoji Mini Frame <-> Rice-Paper Liner <-> Back <-> Magnets <-> 35x45 Photo
    assert_no_collision(p3["shoji_front_asm"], p3["shoji_back"], "Shoji Kumiko Front <-> Charcoal Backplate")
    assert_no_collision(p3["shoji_front_asm"], p3["shoji_liner_asm"], "Shoji Kumiko Front <-> Ivory Paper Liner")
    assert_no_collision(p3["shoji_back"], p3["shoji_liner_asm"], "Shoji Backplate <-> Ivory Paper Liner")
    for idx, (mx, my) in enumerate(p3["mag_xy"], 1):
        dm = hw.make_dummy_magnet((mx, my, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(p3["shoji_back"], dm, f"Shoji Backplate <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(p3["shoji_front_asm"], dm, f"Shoji Kumiko Front <-> Dummy 8x3mm Magnet #{idx}")
    mini_photo = Part.makeBox(
        hw.MINI_PHOTO_W,
        hw.MINI_PHOTO_H,
        hw.MINI_PHOTO_THICK,
        App.Vector(-0.5 * hw.MINI_PHOTO_W, p3["slot_y_bot"] + 0.6, p3["back_total_t"] + 0.35),
    )
    assert_no_collision(p3["shoji_front_asm"], mini_photo, "Shoji Kumiko Front <-> Dummy 35x45mm Photo")
    assert_no_collision(p3["shoji_back"], mini_photo, "Shoji Backplate <-> Dummy 35x45mm Photo")
    assert_no_collision(p3["shoji_liner_asm"], mini_photo, "Shoji Ivory Liner <-> Dummy 35x45mm Photo")

    # 2F. Boutique Retro Vending Machine <-> Diffuser <-> 3 Multi-Color 3D Drink Shelves <-> UI Trim <-> Switch
    assert_no_collision(p4["v_upper_asm"], p4["v_back"], "Vending Upper Ivory <-> Charcoal Backplate")
    assert_no_collision(p4["v_lower_asm"], p4["v_back"], "Vending Lower Red <-> Charcoal Backplate")
    assert_no_collision(p4["v_upper_asm"], p4["v_lower_asm"], "Vending Upper Ivory <-> Lower Red Seam")
    assert_no_collision(p4["v_upper_asm"], p4["v_diff_asm"], "Vending Upper Ivory <-> Backlit Diffuser")
    assert_no_collision(p4["v_upper_asm"], p4["v_ui_upper_asm"], "Vending Upper Ivory <-> Charcoal UI Screen")
    assert_no_collision(p4["v_lower_asm"], p4["v_coin_dial_asm"], "Vending Lower Red <-> Charcoal Coin Dial")
    assert_no_collision(p4["v_lower_asm"], p4["v_chute_flap_asm"], "Vending Lower Red <-> Charcoal Chute Flap")
    for s_lbl, s_shp in [
        ("Top Hinoki Shelf", p4["shelf_top_asm"]),
        ("Mid Vermilion Shelf", p4["shelf_mid_asm"]),
        ("Bot Indigo Shelf", p4["shelf_bot_asm"]),
    ]:
        assert_no_collision(p4["v_upper_asm"], s_shp, f"Vending Upper Showcase <-> {s_lbl}")
        assert_no_collision(p4["v_diff_asm"], s_shp, f"Vending Backlit Diffuser <-> {s_lbl}")
    assert_no_collision(p4["shelf_top_asm"], p4["shelf_mid_asm"], "Vending Top 3D Drinks <-> Mid 3D Drinks")
    assert_no_collision(p4["shelf_mid_asm"], p4["shelf_bot_asm"], "Vending Mid 3D Drinks <-> Bot 3D Drinks")

    for idx, (mx, my) in enumerate(p4["mag_xy"], 1):
        dm = hw.make_dummy_magnet((mx, my, hw.REAR_SKIN_HORIZ + 0.5 * hw.MAGNET_THICK + 0.05), axis=(0, 0, 1))
        assert_no_collision(p4["v_back"], dm, f"Vending Backplate <-> Dummy 8x3mm Magnet #{idx}")
        assert_no_collision(p4["v_lower_asm"], dm, f"Vending Lower Red <-> Dummy 8x3mm Magnet #{idx}")

    dm_cr_vend = hw.make_dummy_cr1632((0.0, p4["y_c_coin"], p4["z_coin0"] + 0.5 * hw.CR1632_SLOT_THICK), axis=(0, 0, 1))
    assert_no_collision(p4["v_back"], dm_cr_vend, "Vending Backplate Cradle <-> Dummy CR1632")
    assert_no_collision(p4["v_upper_asm"], dm_cr_vend, "Vending Upper Ivory <-> Dummy CR1632")
    assert_no_collision(p4["v_diff_asm"], dm_cr_vend, "Vending Diffuser Plate <-> Dummy CR1632")

    # Verify 5mm LED dome fits cleanly inside Vending upper light chamber!
    dm_led_vend = hw.make_dummy_5mm_led((0.0, 18.50, p4["z_coin0"] + 0.5 * hw.CR1632_SLOT_THICK), leg_len=11.0, up_axis=(0, 1, 0))
    assert_no_collision(p4["v_upper_asm"], dm_led_vend, "Vending Upper Ivory <-> Dummy 5mm LED Dome")
    assert_no_collision(p4["v_diff_asm"], dm_led_vend, "Vending Diffuser Plate <-> Dummy 5mm LED Dome")

    for stroke_mm, st_lbl in [(0.0, "ON (Flush)"), (2.50, "Mid-Stroke"), (hw.LED_BLADE_STROKE, "OFF (+5.0mm)")]:
        vbl = p4["vending_blade_at_stroke"](stroke_mm)
        assert_no_collision(p4["v_back"], vbl, f"Vending Backplate <-> Full Blade ({st_lbl})")
        assert_no_collision(p4["v_upper_asm"], vbl, f"Vending Upper Shell <-> Full Blade ({st_lbl})")
        assert_no_collision(dm_cr_vend, vbl, f"Vending CR1632 <-> Full Blade ({st_lbl})")

    # Verify tucked kraft tea bag inside Vending Machine lower cubby!
    vend_tea_bag = make_rounded_rect_face(14.5, 11.8, 1.0, cx=-5.4, cy=-11.8, z=12.0).extrude(App.Vector(0, 0, 8.6))
    assert_no_collision(p4["v_lower_asm"], vend_tea_bag, "Vending Lower Cubby <-> Folded Kraft Tea Bag")

    # 3. Export Watertight Print-Ready Local STLs
    print("\n--- Exporting Watertight Print-Ready STLs (Local / Gitignored) ---")
    exports = [
        ("roof_eave_tiles.stl",        p1["roof_tiles_print"]),
        ("roof_eave_back.stl",         p1["roof_back"]),
        ("roof_corbel_hinoki.stl",     p1["corbel_print"]),
        ("chochin_lower_shell.stl",    p1["chochin_lower_print"]),
        ("chochin_upper_shell.stl",    p1["chochin_upper_print"]),
        ("chochin_red_band.stl",       p1["chochin_band_print"]),
        ("chochin_top_cap.stl",        p1["chochin_top_print"]),
        ("chochin_bot_cap.stl",        p1["chochin_bot_print"]),
        ("chochin_ivory_core.stl",     p1["chochin_core_print"]),
        ("chochin_led_bridge.stl",     p1["chochin_led_bridge"]),
        ("chochin_switch_blade.stl",   p1["chochin_blade_print"]),
        ("noren_door_front.stl",       p2["door_front_print"]),
        ("noren_door_back.stl",        p2["noren_back"]),
        ("noren_shadow_liner.stl",     p2["shadow_liner_print"]),
        ("noren_rod_hinoki.stl",       p2["rod_print"]),
        ("noren_curtain.stl",          p2["curtain_print"]),
        ("shoji_frame_front.stl",      p3["shoji_front_print"]),
        ("shoji_frame_back.stl",       p3["shoji_back"]),
        ("shoji_diffuser_liner.stl",   p3["shoji_liner_print"]),
        ("vending_upper_ivory.stl",    p4["v_upper_print"]),
        ("vending_diffuser_plate.stl", p4["v_diff_print"]),
        ("vending_lower_red.stl",      p4["v_lower_print"]),
        ("vending_back_charcoal.stl",  p4["v_back"]),
        ("vending_shelf_top.stl",      p4["shelf_top_print"]),
        ("vending_shelf_mid.stl",      p4["shelf_mid_print"]),
        ("vending_shelf_bot.stl",      p4["shelf_bot_print"]),
        ("vending_ui_upper.stl",       p4["v_ui_upper_print"]),
        ("vending_coin_dial.stl",      p4["v_coin_dial_print"]),
        ("vending_chute_flap.stl",     p4["v_chute_flap_print"]),
        ("vending_switch_blade.stl",   p4["v_blade_print"]),
        ("led_switch_test_jig.stl",    jig_body),
        ("led_switch_test_cap.stl",    jig_cap),
        ("led_switch_test_blade.stl",  jig_blade),
    ]
    total_cm3 = 0.0
    for fname, shp in exports:
        export_watertight_stl(shp, os.path.join(PARTS_DIR, fname), deflection=0.025)
        total_cm3 += shp.Volume / 1000.0
    print(f"  [TOTAL BOX 02 v2.1 SOLID VOLUME] {total_cm3:.1f} cm^3 (~{total_cm3 * 0.62 * 1.24:.0f}g PLA @ 15% gyroid)")

    # 4. Pack Verified 5-Plate Bambu Lab A1 `.3mf` Project (33 parts, 0 supports, 5 staple spools!)
    print("\n--- Packing Native 5-Plate Bambu Lab A1 `.3mf` Project ---")
    part_specs = [
        # Plate 1: Matte Charcoal Slate
        ("Roof_Eave_Tiles",        "roof_eave_tiles.stl",        1, FINE_DETAIL_PROFILE),
        ("Roof_Eave_Back",         "roof_eave_back.stl",         1, ZERO_SUPPORT_SMOOTH),
        ("Noren_Door_Back",        "noren_door_back.stl",        1, ZERO_SUPPORT_SMOOTH),
        ("Noren_Shadow_Liner",     "noren_shadow_liner.stl",     1, ZERO_SUPPORT_SMOOTH),
        ("Shoji_Frame_Back",       "shoji_frame_back.stl",       1, ZERO_SUPPORT_SMOOTH),
        ("Vending_Back_Charcoal",  "vending_back_charcoal.stl",  1, ZERO_SUPPORT_SMOOTH),
        ("Vending_UI_Upper",       "vending_ui_upper.stl",       1, FINE_DETAIL_PROFILE),
        ("Vending_Coin_Dial",      "vending_coin_dial.stl",      1, FINE_DETAIL_PROFILE),
        ("Vending_Chute_Flap",     "vending_chute_flap.stl",     1, ZERO_SUPPORT_SMOOTH),
        ("Chochin_Switch_Blade",   "chochin_switch_blade.stl",   1, ZERO_SUPPORT_SMOOTH),
        ("Vending_Switch_Blade",   "vending_switch_blade.stl",   1, ZERO_SUPPORT_SMOOTH),
        ("LED_Test_Blade",         "led_switch_test_blade.stl",  1, ZERO_SUPPORT_SMOOTH),
        # Plate 2: Matte Hinoki Wood
        ("Roof_Corbel_Hinoki",     "roof_corbel_hinoki.stl",     2, FINE_DETAIL_PROFILE),
        ("Noren_Door_Front",       "noren_door_front.stl",       2, FINE_DETAIL_PROFILE),
        ("Noren_Rod_Hinoki",       "noren_rod_hinoki.stl",       2, FINE_DETAIL_PROFILE),
        ("Shoji_Frame_Front",      "shoji_frame_front.stl",      2, FINE_DETAIL_PROFILE),
        ("Vending_Shelf_Top",      "vending_shelf_top.stl",      2, FINE_DETAIL_PROFILE),
        # Plate 3: Matte Vermilion Red
        ("Chochin_Top_Cap",        "chochin_top_cap.stl",        3, FINE_DETAIL_PROFILE),
        ("Chochin_Bot_Cap",        "chochin_bot_cap.stl",        3, FINE_DETAIL_PROFILE),
        ("Chochin_Red_Band",       "chochin_red_band.stl",       3, FINE_DETAIL_PROFILE),
        ("Vending_Lower_Red",      "vending_lower_red.stl",      3, ZERO_SUPPORT_SMOOTH),
        ("Vending_Shelf_Mid",      "vending_shelf_mid.stl",      3, FINE_DETAIL_PROFILE),
        # Plate 4: Warm Ivory Translucent
        ("Chochin_Lower_Shell",    "chochin_lower_shell.stl",    4, TRANSLUCENT_GLOW_SHELL),
        ("Chochin_Upper_Shell",    "chochin_upper_shell.stl",    4, TRANSLUCENT_GLOW_SHELL),
        ("Chochin_Ivory_Core",     "chochin_ivory_core.stl",     4, ZERO_SUPPORT_SMOOTH),
        ("Chochin_LED_Bridge",     "chochin_led_bridge.stl",     4, ZERO_SUPPORT_SMOOTH),
        ("Shoji_Diffuser_Liner",   "shoji_diffuser_liner.stl",   4, TRANSLUCENT_GLOW_SHELL),
        ("Vending_Upper_Ivory",    "vending_upper_ivory.stl",    4, TRANSLUCENT_GLOW_SHELL),
        ("Vending_Diffuser_Plate", "vending_diffuser_plate.stl", 4, TRANSLUCENT_GLOW_SHELL),
        ("LED_Switch_Test_Jig",    "led_switch_test_jig.stl",    4, ZERO_SUPPORT_SMOOTH),
        ("LED_Switch_Test_Cap",    "led_switch_test_cap.stl",    4, ZERO_SUPPORT_SMOOTH),
        # Plate 5: Deep Indigo / Cobalt Blue
        ("Noren_Curtain_Indigo",   "noren_curtain.stl",          5, FINE_DETAIL_PROFILE),
        ("Vending_Shelf_Bot",      "vending_shelf_bot.stl",      5, FINE_DETAIL_PROFILE),
    ]
    plate_defs = [
        {
            "plate_id": 1,
            "name": "P1_CharcoalSlate_Roof_Backs_UI_Blades",
            "short_title": "Plate 1: Matte Charcoal Slate PLA",
            "subtitle": "Kawara Roof + 4 Backs + Shadow + UI Trim + 3 Blades · 0 Supports",
            "items": [
                ("Shoji_Frame_Back",       56.0, 176.0),
                ("Noren_Door_Back",       118.0, 176.0),
                ("Noren_Shadow_Liner",    176.0, 176.0),
                ("Vending_Back_Charcoal", 224.0, 176.0),
                ("Roof_Eave_Tiles",        68.0, 108.0),
                ("Roof_Eave_Back",        146.0, 108.0),
                ("Vending_UI_Upper",      196.0, 114.0),
                ("Vending_Coin_Dial",     214.0, 114.0),
                ("Vending_Chute_Flap",    210.0,  96.0),
                ("Chochin_Switch_Blade",   74.0,  58.0),
                ("Vending_Switch_Blade",  130.0,  58.0),
                ("LED_Test_Blade",        186.0,  58.0),
            ],
        },
        {
            "plate_id": 2,
            "name": "P2_HinokiWood_Shoji_Doorway_Corbels_Drinks",
            "short_title": "Plate 2: Matte Hinoki Wood PLA",
            "subtitle": "Kumiko Shoji + 9-Slat Door + Rod + Corbels + Top 3D Drinks",
            "items": [
                ("Shoji_Frame_Front",   88.0, 152.0),
                ("Noren_Door_Front",   152.0, 152.0),
                ("Roof_Corbel_Hinoki",  96.0,  86.0),
                ("Noren_Rod_Hinoki",   164.0,  96.0),
                ("Vending_Shelf_Top",  164.0,  76.0),
            ],
        },
        {
            "plate_id": 3,
            "name": "P3_VermilionRed_Chochin_Band_Vending_Drinks",
            "short_title": "Plate 3: Matte Vermilion Red PLA",
            "subtitle": "Flush Band + Petite Chochin Caps + Vending Lower + Mid Drinks",
            "items": [
                ("Vending_Lower_Red",   94.0, 148.0),
                ("Chochin_Red_Band",   148.0, 152.0),
                ("Chochin_Top_Cap",    180.0, 152.0),
                ("Chochin_Bot_Cap",    180.0, 126.0),
                ("Vending_Shelf_Mid",  148.0, 118.0),
            ],
        },
        {
            "plate_id": 4,
            "name": "P4_WarmIvoryTranslucent_Nagachochin_Vending_Test",
            "short_title": "Plate 4: Warm Ivory Translucent PLA",
            "subtitle": "Split Nagachochin Halves + Core + Vending Top + Diffusers + Jig",
            "items": [
                ("Shoji_Diffuser_Liner",    76.0, 160.0),
                ("Vending_Upper_Ivory",    138.0, 160.0),
                ("Vending_Diffuser_Plate", 188.0, 160.0),
                ("Chochin_Lower_Shell",     66.0,  94.0),
                ("Chochin_Upper_Shell",     98.0,  94.0),
                ("Chochin_Ivory_Core",     130.0,  94.0),
                ("Chochin_LED_Bridge",     156.0,  94.0),
                ("LED_Switch_Test_Jig",    186.0,  94.0),
                ("LED_Switch_Test_Cap",    214.0,  94.0),
            ],
        },
        {
            "plate_id": 5,
            "name": "P5_IndigoBlue_DrapedNoren_BotDrinks",
            "short_title": "Plate 5: Deep Indigo / Cobalt Blue PLA",
            "subtitle": "Draped 3-Panel Noren Cloth + Bot 3D Drinks (Box 01 Blue!)",
            "items": [
                ("Noren_Curtain_Indigo", 118.0, 134.0),
                ("Vending_Shelf_Bot",    162.0, 134.0),
            ],
        },
    ]
    pack_bambu_3mf(
        namespace_tag="box_02_midnight_izakaya.v2_1",
        title="Snapscape Box 02: Midnight Izakaya Alley (v2.1 Authentic Nagachochin) — 5-Plate A1 (.3mf)",
        subtitle="100% Support-Free · 8x 8x3mm Rear-Skin Magnets · Unified CR1632 Full-Leg Window-Blade Switches",
        filaments=FILAMENTS,
        part_specs=part_specs,
        plate_defs=plate_defs,
        parts_dir=PARTS_DIR,
        out_3mf=OUT_3MF,
        out_sheet=OUT_SHEET,
    )

    # 5. Render Upgraded Dusk Hero Shot & High-Res 4-View Technical Diagnostic Sheet
    roof_x, roof_z = -56.0, 87.5
    noren_x, noren_z = -46.0, 48.0   # Right edge of roof (-24.8) aligns flush over doorway right (-24.0); Chochin @ -79.5!
    shoji_x, shoji_z = 8.0, 56.0
    vend_x, vend_z = 62.0, 53.0

    hung_rest = p1["meta"]["chochin_parts_hung"](0.0, 0.0, blade_pull=0.0)

    # Confirm zero scene collision between left-hung Chochin & adjacent Noren doorway in the alley layout!
    cho_lo_scene = _wall_pose(hung_rest[0], roof_x, roof_z)
    cho_hi_scene = _wall_pose(hung_rest[1], roof_x, roof_z)
    noren_front_scene = _wall_pose(p2["door_front_asm"], noren_x, noren_z)
    corbel_scene = _wall_pose(p1["corbel_asm"], roof_x, roof_z)
    assert_no_collision(cho_lo_scene, noren_front_scene, "Alley Layout: Left-Hung Chochin Lower <-> Noren Doorway")
    assert_no_collision(cho_hi_scene, noren_front_scene, "Alley Layout: Left-Hung Chochin Upper <-> Noren Doorway")
    assert_no_collision(corbel_scene, noren_front_scene, "Alley Layout: Roof Hinoki Corbels <-> Noren Door Lintel")

    print("\n--- Rendering Upgraded Cycles Dusk Hero & 4-View Diagnostic Sheet ---")
    assembled_meshes = [
        # Piece 1: Asymmetric Kawara Roof + Triangular Hinoki Corbels + Authentic Equatorial-Split CR1632 Nagachochin
        ("RoofTiles",      _wall_pose(p1["roof_tiles_asm"],   roof_x, roof_z), "charcoal"),
        ("RoofBack",       _wall_pose(p1["roof_back"],        roof_x, roof_z), "charcoal"),
        ("RoofCorbel",     _wall_pose(p1["corbel_asm"],       roof_x, roof_z), "hinoki"),
        ("ChochinLower",   _wall_pose(hung_rest[0],           roof_x, roof_z), "glow_cho"),
        ("ChochinUpper",   _wall_pose(hung_rest[1],           roof_x, roof_z), "glow_cho"),
        ("ChochinRedBand", _wall_pose(hung_rest[2],           roof_x, roof_z), "vermilion"),
        ("ChochinTopCap",  _wall_pose(hung_rest[3],           roof_x, roof_z), "vermilion"),
        ("ChochinBotCap",  _wall_pose(hung_rest[4],           roof_x, roof_z), "vermilion"),
        ("ChochinBlade",   _wall_pose(hung_rest[7],           roof_x, roof_z), "charcoal"),

        # Piece 2: Fine 9-Slat Hinoki Koushi Doorway + Separate Wooden Pole + Draped Indigo Noren + Kraft Note
        ("NorenBack",      _wall_pose(p2["noren_back"],       noren_x, noren_z), "charcoal"),
        ("NorenShadow",    _wall_pose(p2["shadow_liner_asm"], noren_x, noren_z), "charcoal_dark"),
        ("NorenFront",     _wall_pose(p2["door_front_asm"],   noren_x, noren_z), "hinoki"),
        ("NorenRod",       _wall_pose(p2["rod_asm"],          noren_x, noren_z), "hinoki"),
        ("NorenCurtain",   _wall_pose(p2["curtain_asm"],      noren_x, noren_z), "indigo"),
        ("TuckedNote",     _wall_pose(dummy_note,             noren_x, noren_z), "note"),

        # Piece 3: True Double-Grid 1.26 mm Kumiko Shoji Mini Photo Frame
        ("ShojiBack",      _wall_pose(p3["shoji_back"],       shoji_x, shoji_z), "charcoal"),
        ("ShojiLiner",     _wall_pose(p3["shoji_liner_asm"],  shoji_x, shoji_z), "glow_shoji"),
        ("ShojiFront",     _wall_pose(p3["shoji_front_asm"],  shoji_x, shoji_z), "hinoki"),
        ("ShojiPhoto",     _wall_pose(mini_photo,             shoji_x, shoji_z), "photo"),

        # Piece 4: Boutique Seamless Retro Japanese Street Vending Machine w/ 15 True-3D Multi-Color Bottles!
        ("VendBack",       _wall_pose(p4["v_back"],           vend_x, vend_z), "charcoal"),
        ("VendUpper",      _wall_pose(p4["v_upper_asm"],      vend_x, vend_z), "ivory_shell"),
        ("VendDiffuser",   _wall_pose(p4["v_diff_asm"],       vend_x, vend_z), "glow_vend"),
        ("VendLower",      _wall_pose(p4["v_lower_asm"],      vend_x, vend_z), "vermilion"),
        ("VendShelfTop",   _wall_pose(p4["shelf_top_asm"],    vend_x, vend_z), "hinoki_drink"),
        ("VendShelfMid",   _wall_pose(p4["shelf_mid_asm"],    vend_x, vend_z), "vermilion"),
        ("VendShelfBot",   _wall_pose(p4["shelf_bot_asm"],    vend_x, vend_z), "indigo"),
        ("VendUIUpper",    _wall_pose(p4["v_ui_upper_asm"],   vend_x, vend_z), "charcoal"),
        ("VendCoinDial",   _wall_pose(p4["v_coin_dial_asm"],  vend_x, vend_z), "charcoal"),
        ("VendChuteFlap",  _wall_pose(p4["v_chute_flap_asm"], vend_x, vend_z), "charcoal"),
        ("VendBlade",      _wall_pose(p4["vending_blade_at_stroke"](0.0), vend_x, vend_z), "charcoal"),
        ("VendTeaBag",     _wall_pose(vend_tea_bag,           vend_x, vend_z), "note"),
    ]
    render_box02_previews(assembled_meshes, OUT_DIAG, OUT_HERO)
    print("\n=== BOX 02 MIDNIGHT IZAKAYA v2 OVERHAUL BUILD & VERIFICATION COMPLETE! ===")


if __name__ == "__main__":
    main()
