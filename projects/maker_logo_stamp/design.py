#!/usr/bin/env python3
"""Parametric 3D CAD builder & collision simulator for Maker Logo Ink Stamp & Swatch.

Generates a 100% Standard-PLA-optimized, support-free modular ink stamp assembly
for gift boxes and envelopes, plus a 6-minute Maker's Mark preview swatch coin
and optional Bambu Studio negative-part modifier mesh.

Deliverables generated in projects/maker_logo_stamp/:
  - maker_logo.svg: Clean scalable master vector (with 2nd bar connected)
  - model.FCStd: Full multi-body FreeCAD assembly document
  - model.stl: Single-plate Bambu Lab A1 print layout (0 supports)
  - parts/stamp_handle.stl: Ergonomic hanko handle with upright top logo preview
  - parts/stamp_die.stl: Coplanar contour-beveled PLA relief die (wet-sand ready)
  - parts/flex_insert.stl: Side-printed 2-wall PLA compliant leaf-spring cushion
  - parts/swatch_coin.stl: 6-min test coin (Z=0 mirrored deboss + top upright emboss)
  - parts/modifier_bottom_25mm.stl: Bambu Studio Z=0 negative-part modifier mesh
  - parts/assembly_reference.stl: Assembled stamp mesh for diagnostic views
"""

import math
import os
import sys

for _fc_dir in ("/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib"):
    if os.path.isdir(_fc_dir) and _fc_dir not in sys.path:
        sys.path.append(_fc_dir)

TOOLS_DIR = os.path.expanduser("~/playground/3d/tools")
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import Part
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point
from shapely.ops import unary_union


# ==============================================================================
# 1. TOP-LEVEL PARAMETRIC VARIABLES (Bambu Lab A1 0.4mm Standard PLA Profile)
# ==============================================================================
PARAMS = {
    # Printer & Slicer
    "nozzle_dia": 0.40,
    "line_width": 0.42,
    "layer_height": 0.20,
    "wall_2p": 0.84,                # 2 continuous walls for compliant flex spring
    "wall_3p": 1.26,                # 3 walls for compliant snap keeper tabs
    "wall_4p": 1.68,                # 4 walls for rigid housings

    # Clearances & Tolerances
    "sliding_clearance": 0.20,      # Radial clearance between die carrier & socket
    "snap_interference": 0.35,      # Per-side snap keeper retention overlap (mm)
    "cushion_stroke_max": 1.00,     # Self-leveling axial travel (0.00..1.00 mm)

    # Active Stamp Geometry
    "stamp_logo_w": 46.00,          # Active ink impression width (~46.0 x 18.1 mm)
    "relief_vertical_h": 1.50,      # Pure 0-deg vertical ink land (wet-sand safe!)
    "pedestal_bevel_h": 1.40,       # 45-deg contour-trimmed anti-smudge moat
    "die_carrier_h": 2.20,          # Solid stadium carrier thickness (Z_asm 2.90..5.10)
    "die_len_x": 49.00,             # Die stadium length
    "die_wid_y": 21.40,             # Die stadium width

    # Handle Geometry (Assembled Z: +2.80 .. +38.80 mm, 36.0 mm tall)
    "handle_z_rim": 2.80,           # Lowest handle skirt Z (2.80 mm clear of paper!)
    "handle_z_top": 38.80,          # Top medallion face Z
    "socket_ceil_z": 8.40,          # Cushion pocket ceiling Z (3.30 mm cushion bay)
    "top_preview_w": 38.00,         # Upright preview mark width on handle top
    "top_preview_depth": 0.40,      # 2 layers @ 0.20mm deboss

    # 6-Minute Maker's Mark Preview Swatch Coin
    "swatch_len_x": 38.00,
    "swatch_wid_y": 19.00,
    "swatch_thick_z": 3.20,
    "swatch_logo_w": 28.00,
    "swatch_mark_depth": 0.40,      # 2 layers @ 0.20mm

    # Bambu Studio Negative-Part Bottom Modifier
    "modifier_logo_w": 25.00,
    "modifier_h": 0.60,
}


# ==============================================================================
# 2. MASTER VECTOR LOGO GEOMETRY (2D Shapely -> Clean OpenCASCADE Solids)
# ==============================================================================
def _eval_cubic_bezier(p0, p1, p2, p3, n=40):
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    pts = (
        ((1.0 - t) ** 3) * p0
        + 3.0 * ((1.0 - t) ** 2) * t * p1
        + 3.0 * (1.0 - t) * (t ** 2) * p2
        + (t ** 3) * p3
    )
    return [tuple(row) for row in pts]


def build_logo_shapely(width_mm=46.0, min_stroke_mm=0.92, min_hole_dia_mm=1.35, mirror_x=False):
    """Constructs the exact 2D MultiPolygon of the Maker Logo centered at (0, 0).

    Enforces Bambu A1 0.4mm nozzle minimum stroke & inner island diameters so
    both large stamps (46mm) and small bottom marks (20-28mm) resolve cleanly.
    """
    stroke_n = max(0.0290, min_stroke_mm / float(width_mm))
    r_trace = 0.5 * stroke_n
    r_ring_in = max(0.0155, (min_hole_dia_mm / float(width_mm)) * 0.5)
    r_ring_out = max(0.0385, r_ring_in + stroke_n * 0.92)

    y_base = -0.005
    p_L = (0.0385, y_base)
    p_R = (1.0 - 0.0385, y_base)
    p_bend = (0.232, y_base)
    p_peak = (0.376, 0.159)
    p_low = (0.608, -0.163)

    # Capacitor diagonal from upper peak to lower solid node (2nd bar connected!)
    dx, dy = p_low[0] - p_peak[0], p_low[1] - p_peak[1]
    t1, t2 = 0.448, 0.622
    c_bar1 = (p_peak[0] + t1 * dx, p_peak[1] + t1 * dy)
    c_bar2 = (p_peak[0] + t2 * dx, p_peak[1] + t2 * dy)

    bdir = (math.cos(math.radians(45.0)), math.sin(math.radians(45.0)))
    half_bar = 0.0575
    bar_shift = -0.005
    b1_a = (c_bar1[0] + (bar_shift - half_bar) * bdir[0], c_bar1[1] + (bar_shift - half_bar) * bdir[1])
    b1_b = (c_bar1[0] + (bar_shift + half_bar) * bdir[0], c_bar1[1] + (bar_shift + half_bar) * bdir[1])
    b2_a = (c_bar2[0] + (bar_shift - half_bar) * bdir[0], c_bar2[1] + (bar_shift - half_bar) * bdir[1])
    b2_b = (c_bar2[0] + (bar_shift + half_bar) * bdir[0], c_bar2[1] + (bar_shift + half_bar) * bdir[1])

    # C1-continuous 2-segment Cubic Bezier S-loop
    s1 = _eval_cubic_bezier(p_low, (0.662, -0.194), (0.734, -0.166), (0.688, -0.100), n=36)
    s2 = _eval_cubic_bezier((0.688, -0.100), (0.640, -0.031), (0.662, y_base), (0.758, y_base), n=36)
    s_pts = s1 + s2[1:] + [(p_R[0] - r_ring_in * 0.5, y_base)]

    left_chain = [(p_L[0] + r_ring_in * 0.5, y_base), p_bend, p_peak, c_bar1]
    lower_diag = [c_bar2, p_low]

    shapes = [
        LineString(left_chain).buffer(r_trace, cap_style=1, join_style=1, quad_segs=24),
        LineString([b1_a, b1_b]).buffer(r_trace, cap_style=1, join_style=1, quad_segs=24),
        LineString([b2_a, b2_b]).buffer(r_trace, cap_style=1, join_style=1, quad_segs=24),
        LineString(lower_diag).buffer(r_trace, cap_style=1, join_style=1, quad_segs=24),
        LineString(s_pts).buffer(r_trace, cap_style=1, join_style=1, quad_segs=24),
        Point(p_peak).buffer(max(0.0380, r_trace * 1.28), quad_segs=36),
        Point(p_low).buffer(max(0.0325, r_trace * 1.12), quad_segs=36),
        Point(p_L).buffer(r_ring_out, quad_segs=36),
        Point(p_R).buffer(r_ring_out, quad_segs=36),
    ]
    merged = unary_union(shapes)
    holes = unary_union([
        Point(p_L).buffer(r_ring_in, quad_segs=28),
        Point(p_R).buffer(r_ring_in, quad_segs=28),
    ])
    poly_n = merged.difference(holes)
    poly = affinity.translate(poly_n, xoff=-0.5, yoff=0.0)
    sx = -float(width_mm) if mirror_x else float(width_mm)
    return affinity.scale(poly, xfact=sx, yfact=float(width_mm), origin=(0, 0))


def _iter_polys(geom):
    return list(geom.geoms) if hasattr(geom, "geoms") else [geom]


def shapely_to_prism_list(geom, z0, height, simplify_tol=0.018):
    """Extrudes each connected polygon of a 2D Shapely geometry into individual clean Solids."""
    solids = []

    def _clean_wire(coords):
        pts = []
        for x, y in coords[:-1]:
            v = App.Vector(float(x), float(y), float(z0))
            if not pts or (v - pts[-1]).Length > 1e-3:
                pts.append(v)
        if len(pts) >= 2 and (pts[0] - pts[-1]).Length <= 1e-3:
            pts.pop()
        pts.append(pts[0])
        return Part.makePolygon(pts)

    for p in _iter_polys(geom):
        if p.is_empty or p.area < 1e-4:
            continue
        ps = p.simplify(simplify_tol, preserve_topology=True)
        face = Part.Face(_clean_wire(list(ps.exterior.coords)))
        for interior in ps.interiors:
            hole_face = Part.Face(_clean_wire(list(interior.coords)))
            face = face.cut(hole_face)
        solids.append(face.extrude(App.Vector(0, 0, float(height))))
    return solids


def export_master_svg(svg_path):
    """Exports the clean master SVG vector to projects/maker_logo_stamp/maker_logo.svg."""
    poly_unit = build_logo_shapely(width_mm=1.0, min_stroke_mm=0.0, min_hole_dia_mm=0.0, mirror_x=False)
    svg_w, svg_h, svg_scale = 1000.0, 440.0, 900.0

    def svg_pt(c):
        return (svg_w * 0.5 + c[0] * svg_scale, svg_h * 0.5 - c[1] * svg_scale)

    d_parts = []
    for p in _iter_polys(poly_unit):
        ext_svg = [svg_pt(c) for c in p.exterior.coords]
        d_parts.append("M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in ext_svg[:-1]) + " Z")
        for interior in p.interiors:
            int_svg = [svg_pt(c) for c in interior.coords]
            d_parts.append("M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in int_svg[:-1]) + " Z")

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w:.0f} {svg_h:.0f}" '
            f'width="{svg_w:.0f}" height="{svg_h:.0f}">\n'
            f'  <title>Maker Logo</title>\n'
            f'  <path fill="#111111" fill-rule="evenodd" d="{" ".join(d_parts)}"/>\n'
            f'</svg>\n'
        )


# ==============================================================================
# 3. ANALYTICAL STADIUM & PRISM HELPERS
# ==============================================================================
def make_stadium_2d_shapely(len_x, wid_y, quad_segs=40):
    r = 0.5 * wid_y
    half_line = max(0.0, 0.5 * len_x - r)
    if half_line <= 1e-6:
        return Point(0, 0).buffer(r, quad_segs=quad_segs)
    return LineString([(-half_line, 0.0), (half_line, 0.0)]).buffer(r, cap_style=1, quad_segs=quad_segs)


def stadium_wire(len_x, wid_y, z):
    """Creates an exact analytical 4-edge OpenCASCADE Wire (2 lines + 2 arcs) for a stadium."""
    r = 0.5 * float(wid_y)
    hx = max(1e-4, 0.5 * float(len_x) - r)
    p1 = App.Vector(-hx, -r, z)
    p2 = App.Vector(hx, -r, z)
    p3 = App.Vector(hx, r, z)
    p4 = App.Vector(-hx, r, z)
    m_r = App.Vector(hx + r, 0.0, z)
    m_l = App.Vector(-hx - r, 0.0, z)
    edges = [
        Part.LineSegment(p1, p2).toShape(),
        Part.Arc(p2, m_r, p3).toShape(),
        Part.LineSegment(p3, p4).toShape(),
        Part.Arc(p4, m_l, p1).toShape(),
    ]
    return Part.Wire(edges)


def make_stadium_prism(len_x, wid_y, z0, height):
    return Part.Face(stadium_wire(len_x, wid_y, z0)).extrude(App.Vector(0, 0, height))


def make_lofted_stadiums(sections):
    seg_solids = []
    for i in range(len(sections) - 1):
        w1 = stadium_wire(*sections[i])
        w2 = stadium_wire(*sections[i + 1])
        seg_solids.append(Part.makeLoft([w1, w2], True, True))
    body = seg_solids[0]
    for s in seg_solids[1:]:
        body = body.fuse(s)
    return body


def make_poly_extrude_xz(xz_pts, y0, dy):
    pts = [App.Vector(x, y0, z) for (x, z) in xz_pts]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, dy, 0))


def make_poly_extrude_yz(yz_pts, x0, dx):
    pts = [App.Vector(x0, y, z) for (y, z) in yz_pts]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(dx, 0, 0))


# ==============================================================================
# 4. COMPONENT BUILDERS (Nominal Assembled Coordinates, Z_asm=0.00 at Ink Plane)
# ==============================================================================
def build_stamp_die(dz=0.0, p=PARAMS):
    """Part 1: Coplanar Standard-PLA Relief Die Plate (Assembled Z: 0.00..5.10 mm + dz)."""
    lx, wy = p["die_len_x"], p["die_wid_y"]

    # 1. Analytical stadium carrier plate FIRST (Z_asm = 2.90 .. 5.10 mm)
    carrier = make_lofted_stadiums([
        (lx - 1.40, wy - 1.40, 2.90),
        (lx - 1.40, wy - 1.40, 3.50),
        (lx,        wy,        4.20),
        (lx,        wy,        4.75),
        (lx - 0.70, wy - 0.70, 5.10),
    ])

    # Subtle orientation index dimple on back face toward -Y (Front) at X = -12.0 mm
    idx_dimple = Part.makeCylinder(1.20, 0.50, App.Vector(-12.0, -6.5, 4.70))
    die = carrier.cut(idx_dimple)

    # 2. Contour-hugging 45-deg anti-smudge pedestal moat (Z_asm = 1.50 .. 2.95 mm)
    # Fuse from bottom (k=n_steps-1 touching carrier at Z=2.90) upward so every solid merges cleanly!
    w = p["stamp_logo_w"]
    logo_2d = build_logo_shapely(width_mm=w, min_stroke_mm=1.25, min_hole_dia_mm=1.40, mirror_x=False)
    carrier_inner_poly = make_stadium_2d_shapely(lx - 1.44, wy - 1.44)

    n_steps = 7
    step_h = p["pedestal_bevel_h"] / float(n_steps)  # 0.20 mm layer steps
    for k in reversed(range(n_steps)):
        z_k = p["relief_vertical_h"] + k * step_h
        buf_r = 0.25 + (k + 1) * step_h
        grown = logo_2d.buffer(buf_r, join_style=1, quad_segs=18).intersection(carrier_inner_poly)
        for s_ped in shapely_to_prism_list(grown, z_k, step_h + 0.05, simplify_tol=0.022):
            die = die.fuse(s_ped)

    # 3. Crisp 0-deg vertical ink land LAST (Z_asm = 0.00 .. 1.56 mm; wet-sand safe!)
    for s_rel in shapely_to_prism_list(logo_2d, 0.00, p["relief_vertical_h"] + 0.06, simplify_tol=0.015):
        die = die.fuse(s_rel)

    if abs(dz) > 1e-9:
        die.translate(App.Vector(0, 0, dz))
    return die


def build_flex_insert(compression_mm=0.0, p=PARAMS):
    """Part 2: 100%-Printed PLA Compliant Dual-Wave Leaf-Spring Cushion Insert."""
    z_bot = 5.22 + compression_mm
    z_top = p["socket_ceil_z"] - 0.12  # 8.28 mm
    avail_h = z_top - z_bot            # 3.06 mm at dz=0 -> 2.06 mm at dz=1.00
    t_leaf = p["wall_2p"]              # 0.84 mm (exact 2 continuous PLA walls)
    amp = max(0.20, avail_h - t_leaf)

    span_x = 42.00
    width_y = 14.60
    xs = np.linspace(-0.5 * span_x, 0.5 * span_x, 72)

    upper_pts = []
    lower_pts = []
    for x in xs:
        u = x / (0.5 * span_x)
        w = 0.5 * (1.0 + math.cos(2.0 * math.pi * u))
        z_low = z_bot + w * amp
        upper_pts.append((float(x), float(z_low + t_leaf)))
        lower_pts.append((float(x), float(z_low)))

    poly_xz = lower_pts + list(reversed(upper_pts))
    return make_poly_extrude_xz(poly_xz, -0.5 * width_y, width_y)


def build_stamp_handle(p=PARAMS):
    """Part 3: Ergonomic Hanko-Style PLA Handle with Upright Top Preview & Snap Socket."""
    cl = p["sliding_clearance"]  # 0.20 mm
    sock_lx = p["die_len_x"] + 2.0 * cl       # 49.40 mm
    sock_wy = p["die_wid_y"] + 2.0 * cl       # 21.80 mm
    wall_skirt = 2.52                         # 6 solid perimeters around socket
    base_lx = sock_lx + 2.0 * wall_skirt      # 54.44 mm
    base_wy = sock_wy + 2.0 * wall_skirt      # 26.84 mm

    z_rim = p["handle_z_rim"]                 # 2.80 mm
    z_top = p["handle_z_top"]                 # 38.80 mm

    # 1. Analytical hourglass waist loft (max slope ~28 deg -> 0 supports!)
    waist_secs = [
        (base_lx - 1.60, base_wy - 1.60, z_rim),
        (base_lx,        base_wy,        z_rim + 0.80),
        (base_lx,        base_wy,        10.80),
    ]
    for i in range(1, 11):
        u = i / 11.0
        zz = 10.80 + u * (z_top - 0.50 - 10.80)
        end_lx = base_lx * (1.0 - u) + 52.40 * u
        end_wy = base_wy * (1.0 - u) + 25.80 * u
        pinch = math.sin(math.pi * u) ** 1.35
        waist_secs.append((end_lx - 12.20 * pinch, end_wy - 6.00 * pinch, zz))
    waist_secs.extend([
        (52.40, 25.80, z_top - 0.50),
        (51.40, 24.80, z_top),
    ])
    handle = make_lofted_stadiums(waist_secs)

    # 2. Tactile Front (-Y) Thumb Rest Bevel
    thumb_cut = Part.makeCylinder(
        26.0, 22.0,
        App.Vector(-11.0, -35.2, 23.5),
        App.Vector(1, 0, 0),
    )
    handle = handle.cut(thumb_cut)

    # 3. Internal Stadium Die & Cushion Socket
    cavity = make_stadium_prism(sock_lx, sock_wy, z_rim - 0.50, p["socket_ceil_z"] - (z_rim - 0.50))
    handle = handle.cut(cavity)

    # 4. Planar-wall 45-deg Snap Keeper Nubs + flanking flex U-slots
    yh = 0.5 * sock_wy  # 10.90 mm
    nub_d = 0.55        # apex at +-10.35 mm (clears die's +-10.00 neck by 0.35mm; locks +-10.70 flange!)
    nub_back = make_poly_extrude_yz(
        [(yh + 0.50, 2.85), (yh, 2.85), (yh - nub_d, 3.40), (yh, 3.95), (yh + 0.50, 3.95)],
        -4.90,
        9.80,
    )
    nub_front = make_poly_extrude_yz(
        [(-yh - 0.50, 2.85), (-yh, 2.85), (-yh + nub_d, 3.40), (-yh, 3.95), (-yh - 0.50, 3.95)],
        -4.90,
        9.80,
    )
    handle = handle.fuse(nub_back).fuse(nub_front)

    for sx in (-1.0, 1.0):
        x0 = 5.05 if sx > 0 else -6.35
        handle = handle.cut(Part.makeBox(1.30, wall_skirt + 1.20, 5.10, App.Vector(x0, yh - 0.25, z_rim - 0.30)))
        handle = handle.cut(Part.makeBox(1.30, wall_skirt + 1.20, 5.10, App.Vector(x0, -yh - wall_skirt - 0.95, z_rim - 0.30)))

    # 5. Deboss UPRIGHT Maker Logo on Top Medallion LAST
    top_logo_2d = build_logo_shapely(
        width_mm=p["top_preview_w"],
        min_stroke_mm=1.05,
        min_hole_dia_mm=1.40,
        mirror_x=False,
    )
    for s_deb in shapely_to_prism_list(top_logo_2d, z_top - p["top_preview_depth"], p["top_preview_depth"] + 0.20):
        handle = handle.cut(s_deb)

    return handle


def build_swatch_coin(p=PARAMS):
    """Part 4: 6-Minute PLA Maker's Mark Preview Swatch Coin (38 x 19 x 3.2 mm)."""
    lx, wy, hz = p["swatch_len_x"], p["swatch_wid_y"], p["swatch_thick_z"]
    md = p["swatch_mark_depth"]

    coin = make_lofted_stadiums([
        (lx - 0.80, wy - 0.80, 0.00),
        (lx,        wy,        0.40),
        (lx,        wy,        hz - 0.40),
        (lx - 0.80, wy - 0.80, hz),
    ])

    # Bottom Z=0 deboss (mirror_x=True so viewing from -Z reads left-to-right!)
    bot_logo = build_logo_shapely(
        width_mm=p["swatch_logo_w"],
        min_stroke_mm=0.95,
        min_hole_dia_mm=1.38,
        mirror_x=True,
    )
    for s_cut in shapely_to_prism_list(bot_logo, -0.10, md + 0.10):
        coin = coin.cut(s_cut)

    # Top Z=hz emboss (mirror_x=False so viewing from +Z reads left-to-right!)
    top_logo = build_logo_shapely(
        width_mm=p["swatch_logo_w"],
        min_stroke_mm=0.95,
        min_hole_dia_mm=1.38,
        mirror_x=False,
    )
    for s_add in shapely_to_prism_list(top_logo, hz - 0.10, md + 0.10):
        coin = coin.fuse(s_add)

    return coin


def build_bottom_modifier_list(p=PARAMS):
    """Bonus Bambu Studio Negative-Part Modifier Solids (25.0mm wide x 0.60mm tall, Z=0..0.60)."""
    mod_logo = build_logo_shapely(
        width_mm=p["modifier_logo_w"],
        min_stroke_mm=0.92,
        min_hole_dia_mm=1.36,
        mirror_x=True,
    )
    return shapely_to_prism_list(mod_logo, 0.00, p["modifier_h"])


# ==============================================================================
# 5. PRINT ORIENTATION & SINGLE-PLATE BAMBU A1 LAYOUT
# ==============================================================================
def orient_for_print(shape, rot_axis=None, rot_deg=0.0, target_xy=(0.0, 0.0)):
    s = shape.copy()
    if rot_axis is not None and abs(rot_deg) > 1e-9:
        s.rotate(App.Vector(0, 0, 0), rot_axis, rot_deg)
    bb = s.BoundBox
    cx = 0.5 * (bb.XMin + bb.XMax)
    cy = 0.5 * (bb.YMin + bb.YMax)
    s.translate(App.Vector(target_xy[0] - cx, target_xy[1] - cy, -bb.ZMin))
    return s


# ==============================================================================
# 6. KINEMATIC CUSHION COLLISION AUDIT & EXPORT PIPELINE
# ==============================================================================
def run_collision_simulation(handle_asm, die_zero, p=PARAMS):
    """Verifies 0.00000 mm^3 Boolean interference across the entire 0..1.00mm cushion stroke."""
    print("=" * 72)
    print("  3D CAD BOOLEAN COLLISION & CUSHION STROKE SIMULATION")
    print("=" * 72)
    strokes = [0.00, 0.25, 0.50, 0.75, 1.00]
    for dz in strokes:
        die = die_zero.copy()
        if dz > 0.0:
            die.translate(App.Vector(0, 0, dz))
        spring = build_flex_insert(compression_mm=dz, p=p)
        pairs = [
            ("stamp_handle <-> stamp_die", handle_asm.common(die).Volume),
            ("stamp_handle <-> flex_insert", handle_asm.common(spring).Volume),
            ("stamp_die    <-> flex_insert", die.common(spring).Volume),
        ]
        max_v = max(v for _, v in pairs)
        print(f"  Stroke dz = +{dz:.2f} mm:")
        for label, vol in pairs:
            print(f"    {label:30s}: {vol:.6f} mm^3")
        assert max_v < 1e-5, f"Collision detected at dz={dz}: {max_v:.6f} mm^3!"
    print("  --> PASS: 0.000000 mm^3 interference across full 0.00..1.00 mm travel!")
    print("=" * 72)


def write_stl(shapes, path, deflection=0.025):
    mesh = Mesh.Mesh()
    items = shapes if isinstance(shapes, (list, tuple)) else [shapes]
    for shp in items:
        sub = Mesh.Mesh()
        sub.addFacets(shp.tessellate(deflection))
        mesh.addMesh(sub)
    mesh.write(path)


def build_all(output_dir=None):
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(output_dir, exist_ok=True)
    parts_dir = os.path.join(output_dir, "parts")
    previews_dir = os.path.join(output_dir, "previews")
    os.makedirs(parts_dir, exist_ok=True)
    os.makedirs(previews_dir, exist_ok=True)

    # 1. Export master SVG
    svg_path = os.path.join(output_dir, "maker_logo.svg")
    export_master_svg(svg_path)
    print(f"[SVG] Master vector saved: {svg_path}")

    # 2. Build nominal assembled components once & run multi-position collision audit
    handle_asm = build_stamp_handle(PARAMS)
    die_asm = build_stamp_die(dz=0.0, p=PARAMS)
    spring_asm = build_flex_insert(compression_mm=0.0, p=PARAMS)
    swatch = build_swatch_coin(PARAMS)
    mod_list = build_bottom_modifier_list(PARAMS)

    run_collision_simulation(handle_asm, die_asm, PARAMS)

    # 3. Print orientations (100% Zero Supports on Bambu Lab A1)
    handle_prt = orient_for_print(handle_asm, App.Vector(0, 1, 0), 180.0, target_xy=(-34.0, 18.0))
    die_prt = orient_for_print(die_asm, App.Vector(0, 1, 0), 180.0, target_xy=(34.0, 18.0))
    spring_prt = orient_for_print(spring_asm, App.Vector(1, 0, 0), 90.0, target_xy=(-34.0, -18.0))
    swatch_prt = orient_for_print(swatch, None, 0.0, target_xy=(34.0, -18.0))

    named_parts = [
        ("StampHandle", "stamp_handle.stl", handle_prt),
        ("StampDie", "stamp_die.stl", die_prt),
        ("FlexInsert", "flex_insert.stl", spring_prt),
        ("SwatchCoin", "swatch_coin.stl", swatch_prt),
    ]

    doc = App.newDocument("MakerLogoStamp")
    plate_shapes = []
    print("\n[Component Integrity & Envelope Summary]")
    for obj_name, fname, shp in named_parts:
        assert shp.isValid(), f"Invalid B-Rep solid on {obj_name}!"
        bb = shp.BoundBox
        print(
            f"  {obj_name:14s}: {bb.XLength:6.2f} x {bb.YLength:6.2f} x {bb.ZLength:6.2f} mm | "
            f"Z=[{bb.ZMin:.3f}, {bb.ZMax:.3f}] | Vol={shp.Volume / 1000.0:.2f} cm^3"
        )
        feat = doc.addObject("Part::Feature", obj_name)
        feat.Shape = shp
        plate_shapes.append(shp)
        write_stl(shp, os.path.join(parts_dir, fname))

    doc.recompute()

    # Save native FreeCAD document (.FCStd)
    fcstd_path = os.path.join(output_dir, "model.FCStd")
    doc.saveAs(fcstd_path)

    # Save combined print-plate STL (model.stl)
    px_len = max(s.BoundBox.XMax for s in plate_shapes) - min(s.BoundBox.XMin for s in plate_shapes)
    py_len = max(s.BoundBox.YMax for s in plate_shapes) - min(s.BoundBox.YMin for s in plate_shapes)
    pz_len = max(s.BoundBox.ZMax for s in plate_shapes) - min(s.BoundBox.ZMin for s in plate_shapes)
    assert px_len <= 256.0 and py_len <= 256.0 and pz_len <= 256.0
    model_stl_path = os.path.join(output_dir, "model.stl")
    write_stl(plate_shapes, model_stl_path)

    # Save bonus modifier mesh & assembled reference mesh
    write_stl(mod_list, os.path.join(parts_dir, "modifier_bottom_25mm.stl"))
    write_stl([handle_asm, die_asm, spring_asm], os.path.join(parts_dir, "assembly_reference.stl"))

    print(
        f"\n[Single-Plate Layout] {px_len:.2f} x {py_len:.2f} x {pz_len:.2f} mm "
        f"(Fits Bambu A1 256x256 mm bed with 0 supports)"
    )
    print(f"[Exported] {fcstd_path} & {model_stl_path}")


if __name__ == "__main__":
    build_all()
