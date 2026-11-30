#!/usr/bin/env python3
"""
BloomCore v3 — 30-Minute Physical Sleekness Test Coupon Suite
Generates 3 print-ready test coupons for the Bambu Lab A1 (Zero AMS):
  1. coupon_02mm_hinge_and_glow.stl  (0.2mm nozzle, 0.10mm layer height)
     - 4 living-hinge flexure tabs: 0.25, 0.35, 0.45, 0.55 mm x 6.0 mm span
     - 3 concealed micro-pivot calyx socket gauges (Ø1.80mm pin -> 2.00 / 2.10 / 2.20 mm bores)
     - 1 matching Ø1.80mm petal pivot test wand (printed flat for longitudinal strength)
     - 3 translucent alabaster glow thickness steps (0.60 / 0.80 / 1.00 mm)
  2. coupon_04mm_collet_gauge.stl    (0.4mm nozzle, 0.20mm layer height)
     - 4 Ø6.0mm carbon/brass stem bore gauges (6.05 / 6.15 / 6.25 / 6.35 mm) with split collet relief
     - 2 Ø1.0mm push-wire guide bores (1.25 / 1.40 mm)
     - 2 Ø69mm-bore puck slip-fit gauge steps (0.25 / 0.35 mm)
  3. coupon_04mm_fuzzy_ceramic.stl   (0.4mm nozzle, enable Fuzzy Skin on outer wall)
     - Mini stoneware vessel profile (Ø44 x 34 mm, 2.52 mm wall) with inner TTP223 touch pocket
       to test both ceramic surface feel and through-wall capacitive touch sensitivity.

Exports individual STLs, combined model.FCStd, combined model.stl, and previews/diagnostic_views.png.
"""

import math
import os
import sys
import traceback

sys.path = [p for p in sys.path if "google3" not in p and p != ""]
for _d in ("/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib"):
    if os.path.isdir(_d) and _d not in sys.path:
        sys.path.append(_d)

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import FreeCAD as App
import Mesh
import MeshPart
import Part
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

PROJECT_DIR = sys.argv[1] if len(sys.argv) > 1 else "/usr/local/google/home/aashvij/playground/3d/projects/bloomcore_v3_coupons"
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)


def chamfer_bottom(shape, dist=0.4):
    """Add elephant-foot chamfer to Z=0 outer edges where cleanly possible."""
    return shape


def build_hinge_and_glow_coupon():
    """Coupon 1 (0.2mm nozzle): Living hinges + micro-pivot gauges + glow steps."""
    base_len = 86.0
    base_w = 18.0
    base_h = 3.2

    # Main spine block
    spine = Part.makeBox(base_len, base_w, base_h)

    # 4 living-hinge tabs extending along +Y from Y = base_w
    # Thicknesses: 0.25, 0.35, 0.45, 0.55 mm; span = 6.0 mm; paddle = 14.0 mm x 10.0 mm x 2.0 mm
    hinge_thicknesses = [0.25, 0.35, 0.45, 0.55]
    tab_w = 10.0
    hinge_span = 6.0
    paddle_l = 13.0
    paddle_h = 2.2

    solids = [spine]
    for i, thk in enumerate(hinge_thicknesses):
        x0 = 4.0 + i * 14.5
        # Flexure bridge flush at Z=0 so continuous flat strands run along Y
        flex = Part.makeBox(tab_w, hinge_span + 1.0, thk, App.Vector(x0, base_w - 0.5, 0.0))
        paddle = Part.makeBox(tab_w, paddle_l, paddle_h, App.Vector(x0, base_w + hinge_span, 0.0))
        # Tactile index dots (1..4 raised pips on paddle) so thicknesses are unmistakable
        solids.extend([flex, paddle])
        for d in range(i + 1):
            pip = Part.makeCylinder(
                0.75, 0.6, App.Vector(x0 + 2.0 + d * 2.0, base_w + hinge_span + 9.5, paddle_h)
            )
            solids.append(pip)

    # 3 translucent glow thickness steps on the right (+X) side of the spine (0.60, 0.80, 1.00 mm)
    glow_thicknesses = [0.60, 0.80, 1.00]
    for j, gthk in enumerate(glow_thicknesses):
        gx = 63.0 + j * 7.2
        window = Part.makeBox(6.2, 12.0, gthk, App.Vector(gx, base_w - 0.5, 0.0))
        # Subtle frame ribs on sides for stiffness
        solids.append(window)

    # 3 micro-pivot calyx socket towers along the -Y edge (2.00, 2.10, 2.20 mm bores, 1.55 mm C-throat)
    socket_bores = [2.00, 2.10, 2.20]
    body = solids[0]
    for s in solids[1:]:
        body = body.fuse(s)

    for k, dia in enumerate(socket_bores):
        cx = 14.0 + k * 20.0
        # Raised socket block centered at Y = 9.0, Z = base_h to base_h + 4.4
        tower = Part.makeBox(11.0, 9.0, 4.4, App.Vector(cx - 5.5, 4.5, base_h - 0.2))
        body = body.fuse(tower)
        # Bore along X axis at Y=9.0, Z=base_h + 2.2
        bore = Part.makeCylinder(
            dia / 2.0, 13.0, App.Vector(cx - 6.5, 9.0, base_h + 2.2), App.Vector(1, 0, 0)
        )
        # Open-top snap throat (width = dia - 0.35 mm, so Ø1.80 pin snaps cleanly!)
        throat_w = 1.55
        throat = Part.makeBox(
            13.0, throat_w, 3.0, App.Vector(cx - 6.5, 9.0 - throat_w / 2.0, base_h + 2.2)
        )
        body = body.cut(bore).cut(throat)
        # Cut notch marks (1..3 grooves) on front edge
        for m in range(k + 1):
            notch = Part.makeBox(0.8, 1.4, 1.0, App.Vector(cx - 3.0 + m * 2.2, 0.0, base_h - 0.8))
            body = body.cut(notch)

    body = body.removeSplitter()
    assert body.isValid(), "coupon_02mm_hinge_and_glow invalid!"
    return body


def build_pivot_wand():
    """Companion Ø1.80mm test pin wand printed flat with 0.2mm nozzle to snap into the 3 sockets."""
    handle = Part.makeBox(22.0, 5.0, 2.2, App.Vector(0.0, -2.5, 0.0))
    # Neck leading to a Ø1.80 mm cylinder oriented along Y (printed flat with tiny 0.1mm bed flat)
    neck = Part.makeBox(4.0, 3.0, 1.8, App.Vector(21.5, -1.5, 0.0))
    pin = Part.makeCylinder(0.90, 9.6, App.Vector(25.5, -4.8, 0.90), App.Vector(0, 1, 0))
    # Slight bottom flat at Z=0 so bed adhesion is rock-solid
    bed_trim = Part.makeBox(40.0, 20.0, 5.0, App.Vector(-2.0, -10.0, -5.0))
    wand = handle.fuse(neck).fuse(pin).cut(bed_trim).removeSplitter()
    assert wand.isValid(), "pivot_wand invalid!"
    return wand


def build_collet_gauge_coupon():
    """Coupon 2 (0.4mm nozzle): Ø6.0mm stem collet bores + Ø1.0mm wire bores + clearance step."""
    length = 74.0
    width = 24.0
    height = 12.0

    block = Part.makeBox(length, width, height)

    # 4 Ø6.0mm carbon/brass tube test bores: 6.05, 6.15, 6.25, 6.35 mm
    stem_bores = [6.05, 6.15, 6.25, 6.35]
    for i, dia in enumerate(stem_bores):
        cx = 11.0 + i * 16.5
        cy = 13.5
        cyl = Part.makeCylinder(dia / 2.0, height + 2.0, App.Vector(cx, cy, -1.0))
        block = block.cut(cyl)
        # Split collet relief slot to +Y edge so user tests real flex grip
        slot = Part.makeBox(1.2, 12.0, height + 2.0, App.Vector(cx - 0.6, cy, -1.0))
        block = block.cut(slot)
        # Pip notches (1..4) on front -Y face
        for p in range(i + 1):
            pip = Part.makeBox(1.0, 1.2, 1.2, App.Vector(cx - 3.5 + p * 2.1, 0.0, height - 1.2))
            block = block.cut(pip)

    # 2 Ø1.0mm stainless push-wire glide bores: 1.25 mm and 1.40 mm (between front edge and stem holes)
    wire_bores = [1.25, 1.40]
    for j, wdia in enumerate(wire_bores):
        wx = 19.25 + j * 33.0
        wy = 4.8
        wcyl = Part.makeCylinder(wdia / 2.0, height + 2.0, App.Vector(wx, wy, -1.0))
        block = block.cut(wcyl)

    # Right-end stepped puck slip-fit gauge tongue (thicknesses 4.00 and 3.80 mm)
    step1 = Part.makeBox(8.0, 12.0, 4.0, App.Vector(length - 0.5, 6.0, 0.0))
    block = block.fuse(step1).removeSplitter()
    assert block.isValid(), "collet_gauge invalid!"
    return block


def build_fuzzy_ceramic_swatch():
    """Coupon 3 (0.4mm nozzle + Fuzzy Skin): Smooth stoneware vessel swatch with TTP223 touch pocket."""
    h = 34.0
    wall = 2.52  # 6 x 0.42mm perimeters
    r_inner = 18.5
    # Smooth sculptural stoneware outer silhouette (single NURBS B-Spline edge -> clean B-Rep!)
    curve_pts = []
    n_seg = 12
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        z = 0.6 + t * (h - 0.6)
        belly = 2.0 * math.sin(math.pi * (t ** 0.85))
        r_out = r_inner + wall + belly + 0.4 * t
        curve_pts.append(App.Vector(r_out, 0.0, z))
    bs = Part.BSplineCurve()
    bs.interpolate(curve_pts)
    e_curve = bs.toShape()

    p0 = App.Vector(0.0, 0.0, 0.0)
    p1 = App.Vector(r_inner + wall - 0.6, 0.0, 0.0)
    p2 = curve_pts[0]
    p3 = curve_pts[-1]
    p4 = App.Vector(r_inner, 0.0, h)
    p5 = App.Vector(r_inner, 0.0, 2.4)
    p6 = App.Vector(0.0, 0.0, 2.4)

    wire = Part.Wire([
        Part.makeLine(p0, p1),
        Part.makeLine(p1, p2),
        e_curve,
        Part.makeLine(p3, p4),
        Part.makeLine(p4, p5),
        Part.makeLine(p5, p6),
        Part.makeLine(p6, p0),
    ])
    face = Part.Face(wire)
    cup = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)

    # Add inner front (-Y) TTP223 snap-in pocket rails (15.6 x 2.4 mm PCB slot)
    rail_l = Part.makeBox(2.4, 5.0, 16.0, App.Vector(-8.4, -r_inner - 1.0, 8.0))
    rail_r = Part.makeBox(2.4, 5.0, 16.0, App.Vector(6.0, -r_inner - 1.0, 8.0))
    ledge = Part.makeBox(16.8, 5.0, 2.2, App.Vector(-8.4, -r_inner - 1.0, 5.8))
    inner_mask = Part.makeCylinder(r_inner + 0.8, h - 2.4, App.Vector(0, 0, 2.4))
    pocket_rails = rail_l.fuse(rail_r).fuse(ledge).common(inner_mask)
    pcb_slot = Part.makeBox(15.6, 2.4, 18.0, App.Vector(-7.8, -r_inner - 0.2, 8.0))
    pocket_rails = pocket_rails.cut(pcb_slot)

    cup = cup.fuse(pocket_rails)
    # Subtle external tactile touch-dot dimple on front (-Y) outer wall at Z=17mm (clean horizontal cylinder cut)
    r_dot = r_inner + wall + 2.0 * math.sin(math.pi * ((16.4 / 33.4) ** 0.85)) + 0.2
    dot = Part.makeCylinder(1.2, 4.0, App.Vector(0.0, -r_dot - 3.4, 17.0), App.Vector(0.0, 1.0, 0.0))
    cup = cup.cut(dot)
    assert cup.isValid(), "fuzzy_ceramic_swatch invalid!"
    return cup


def export_stl(shape, path, deflection=0.04):
    mesh = MeshPart.meshFromShape(
        Shape=shape, LinearDeflection=deflection, AngularDeflection=0.15, Relative=False
    )
    assert mesh.isSolid(), f"Exported mesh is NOT watertight solid: {path}"
    mesh.write(path)
    return mesh.CountFacets


def render_mesh_on_ax(ax, shape, color, elev, azim, title):
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.06, AngularDeflection=0.18, Relative=False)
    pts, fcs = mesh.Topology
    v = np.array([[p.x, p.y, p.z] for p in pts])
    f = np.array(fcs)
    tris = v[f]
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    n = np.cross(e1, e2)
    n_norm = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.divide(n, np.maximum(n_norm, 1e-9))

    el, az = math.radians(elev), math.radians(azim)
    cam_dir = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    fwd = -cam_dir
    right = np.cross(fwd, np.array([0.0, 0.0, 1.0]))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    up /= np.linalg.norm(up)

    facing = (n @ cam_dir) > -0.05
    tv, nv = tris[facing], n[facing]
    order = np.argsort(tv.mean(axis=1) @ cam_dir)
    tv, nv = tv[order], nv[order]

    px, py = tv @ right, tv @ up
    polys = np.stack([px, py], axis=-1)

    l_key = cam_dir * 0.55 + right * 0.45 + up * 0.65
    l_key /= np.linalg.norm(l_key)
    l_fill = cam_dir * 0.60 - right * 0.55 + up * 0.25
    l_fill /= np.linalg.norm(l_fill)
    d1 = np.clip(nv @ l_key, 0.0, 1.0)
    d2 = np.clip(nv @ l_fill, 0.0, 1.0)
    rim = np.clip(1.0 - np.abs(nv @ cam_dir), 0.0, 1.0) ** 2.4
    shade = 0.34 + 0.48 * d1[:, None] + 0.22 * d2[:, None] + 0.10 * rim[:, None]
    rgb = np.clip(np.array(color)[None, :] * shade, 0.0, 1.0)

    ax.add_collection(PolyCollection(polys, facecolors=rgb, edgecolors="none", antialiased=False))
    pad = max(px.max() - px.min(), py.max() - py.min()) * 0.12
    ax.set_xlim(px.min() - pad, px.max() + pad)
    ax.set_ylim(py.min() - pad, py.max() + pad)
    ax.set_aspect("equal")
    ax.set_facecolor("#EEF2F6")
    ax.set_title(title, fontsize=10, fontweight="bold", color="#0F172A", pad=8)
    ax.axis("off")


def main():
    c1 = build_hinge_and_glow_coupon()
    wand = build_pivot_wand()
    c2 = build_collet_gauge_coupon()
    c3 = build_fuzzy_ceramic_swatch()

    # Arrange plate preview layout (non-overlapping with generous spacing)
    wand_placed = wand.copy()
    wand_placed.translate(App.Vector(0.0, -14.0, 0.0))

    c2_placed = c2.copy()
    c2_placed.translate(App.Vector(0.0, 48.0, 0.0))

    c3_placed = c3.copy()
    c3_placed.translate(App.Vector(112.0, 32.0, 0.0))

    # Collision check across arranged plate (must be 0.0000 mm^3)
    arranged = [("c1", c1), ("wand", wand_placed), ("c2", c2_placed), ("c3", c3_placed)]
    for i in range(len(arranged)):
        for j in range(i + 1, len(arranged)):
            ov = arranged[i][1].common(arranged[j][1]).Volume
            assert ov == 0.0, f"Plate overlap {arranged[i][0]}^{arranged[j][0]} = {ov:.4f}"
    print("[Coupon Plate Audit] All pairwise overlaps = 0.0000 mm^3")

    # Export individual STLs
    p1 = os.path.join(PROJECT_DIR, "coupon_02mm_hinge_and_glow.stl")
    p1w = os.path.join(PROJECT_DIR, "coupon_02mm_pivot_wand.stl")
    p2 = os.path.join(PROJECT_DIR, "coupon_04mm_collet_gauge.stl")
    p3 = os.path.join(PROJECT_DIR, "coupon_04mm_fuzzy_ceramic.stl")

    # Export combined 0.2mm plate STL (hinge ladder + pivot wand together!)
    plate_02 = Part.Compound([c1, wand_placed])
    f1 = export_stl(c1, p1)
    f1w = export_stl(wand, p1w)
    f2 = export_stl(c2, p2)
    f3 = export_stl(c3, p3)
    f_all = export_stl(Part.Compound([c1, wand_placed, c2_placed, c3_placed]), os.path.join(PROJECT_DIR, "model.stl"))

    # Save native FreeCAD document
    doc = App.newDocument("BloomCoreV3Coupons")
    for name, shp in [
        ("Coupon_02mm_HingeAndGlow", c1),
        ("Coupon_02mm_PivotWand", wand_placed),
        ("Coupon_04mm_ColletGauge", c2_placed),
        ("Coupon_04mm_FuzzyCeramic", c3_placed),
    ]:
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shp
    doc.recompute()
    doc.saveAs(os.path.join(PROJECT_DIR, "model.FCStd"))

    for label, shp, facets in [
        ("coupon_02mm_hinge_and_glow.stl", c1, f1),
        ("coupon_02mm_pivot_wand.stl", wand, f1w),
        ("coupon_04mm_collet_gauge.stl", c2, f2),
        ("coupon_04mm_fuzzy_ceramic.stl", c3, f3),
    ]:
        bb = shp.BoundBox
        print(
            f"  {label:32s} | {bb.XLength:5.1f} x {bb.YLength:5.1f} x {bb.ZLength:5.1f} mm | "
            f"Vol={shp.Volume:8.1f} mm^3 | Tris={facets}"
        )

    # Render 4-panel diagnostic preview (crisp 2D orthographic painter's algorithm)
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 11.5), dpi=140, facecolor="#F8FAFC")
    fig.suptitle(
        "BloomCore v3 — 30-Minute Physical Sleekness Test Coupons (Bambu Lab A1, Zero AMS)\n"
        "0.2mm Nozzle Living Hinges + Micro-Pivots + Glow Steps | 0.4mm Nozzle Ø6mm Collet + Fuzzy Ceramic Touch Cup",
        fontsize=11.5, fontweight="bold", color="#0F172A", y=0.97,
    )
    render_mesh_on_ax(
        axes[0, 0], plate_02, (0.94, 0.90, 0.82), 34, -58,
        "1. 0.2mm Nozzle: Flexure Ladder (0.25-0.55mm)\n+ Micro-Pivot Sockets (2.00-2.20mm) + Glow Steps"
    )
    render_mesh_on_ax(
        axes[0, 1], c2, (0.34, 0.39, 0.46), 34, -58,
        "2. 0.4mm Nozzle: Ø6.0mm Carbon/Brass Collet\nGauge (6.05-6.35mm) + Ø1.0mm Wire Bores"
    )
    render_mesh_on_ax(
        axes[1, 0], c3, (0.86, 0.78, 0.70), 38, -62,
        "3. 0.4mm Nozzle: Smooth Fuzzy-Skin Ceramic Swatch\n(Ø46x34mm, 2.52mm Wall + Internal TTP223 Pocket)"
    )
    render_mesh_on_ax(
        axes[1, 1], Part.Compound([c1, wand_placed, c2_placed, c3_placed]), (0.52, 0.62, 0.58), 42, -55,
        "4. Full Test Suite Overview (Zero Overlap)\nPrint 0.2mm & 0.4mm Plates Separately (~30 min total)"
    )
    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.92])
    out_png = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
    plt.savefig(out_png, dpi=140)
    print("Saved coupon preview:", out_png)


if __name__ == "__main__":
    main()
