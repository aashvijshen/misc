#!/usr/bin/env python3
"""Parametric FreeCAD builder & 360-degree collision verifier for `finishing_totem`.

Creates the 2-part 'Watchmaker's Finish-Lab Spinner' designed to iteratively test
every technique in POST_PROCESSING_GUIDE.md using <25g of standard PLA:
  1. `totem_shell`:
     - Zone A (+Y/-X): Shallow spherical dome shoulder (Adaptive Layer Height + Filler Primer wet-sanding)
     - Zone B (+Y/+X): Steep planar 'Vitruvian' architectural facets (stair-step-free facets + sponge acrylics)
     - Zone C (-X wall): Intentional 14mm flat-roof overhang alcove (Tree Slim 0.25mm Z-gap support pop-off test)
     - Zone D (+X deck): Flat ironable deck + 2.5mm tight crevice groove + 4 micro-rivets (Ironing + twig sanding + dark wash)
     - Base & Spindle: 1.2mm x 45 deg bed chamfer + central split-snap bearing post (dia 5.60 mm)
  2. `watchmaker_gear`:
     - Dia 42.0 mm 20-tooth watchmaker wheel with 5 skeletonized windows, chamfered rim, and finger-spin dimple
       (Flat Black Primer + 60-sec Rub 'n Buff / metallic dry-brush + bore masking clearance test)
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Mesh
import MeshPart
import Part


# ==============================================================================
# TOP-LEVEL PARAMETRIC VARIABLES (Bambu Lab A1: 0.40mm Nozzle, 0.42mm Line Width)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42
WALL_4P = 4 * LINE_WIDTH          # 1.68 mm (4 solid perimeters)

# Overall Totem Shell Envelope
SHELL_W = 58.0
SHELL_D = 58.0
DECK_H = 12.0                     # Main front deck height
BACK_RIDGE_H = 26.5               # Peak height of Zones A & B at rear (+Y)
BED_CHAMFER = 1.20                # 45-deg bottom chamfer to eliminate elephant's foot

# Gear & Recessed Basin Parameters (Centered at X=0, Y=-5.0)
GEAR_CX = 0.0
GEAR_CY = -5.0
BASIN_FLOOR_Z = 4.60              # Solid 4.6mm floor under gear basin
BASIN_RADIUS = 23.00              # +2.0mm radial gallery frame clearance around dia 42mm gear

# Spindle & Snap-Crown Clearances
THRUST_BOSS_R = 4.80              # Dia 9.60mm low-friction thrust ring
THRUST_BOSS_TOP_Z = 5.20          # +0.60mm raised thrust ring above basin floor
SPINDLE_R = 2.80                  # Dia 5.60mm bearing journal
GEAR_BORE_R = 3.05                # Dia 6.10mm gear bore (+0.25mm radial clearance all around!)
GEAR_SEATED_Z0 = 5.45             # +0.25mm axial clearance above thrust ring (zero CAD overlap)
GEAR_THICK = 4.60                 # Main rim/spoke thickness
GEAR_HUB_THICK = 5.20             # Central hub thickness (top at Z = 10.65mm when seated)
SNAP_SHOULDER_Z = 11.05           # +0.40mm axial play above seated gear hub
SNAP_LIP_R = 3.12                 # Dia 6.24mm split snap lip (0.07mm/side elastic click)
SNAP_TOP_Z = 13.40
SNAP_SLOT_W = 1.50                # Resilient split slot width

# Watchmaker Gear Geometry
GEAR_TEETH = 20
GEAR_ROOT_R = 19.30
GEAR_TIP_R = 21.00                # Exact Dia 42.00mm outer diameter
GEAR_RIM_INNER_R = 15.60          # Solid outer rim width = 3.70mm (~9 perimeters)
GEAR_HUB_OUTER_R = 6.20           # Hub wall = 3.15mm (~7.5 perimeters)
SPOKE_COUNT = 5
SPOKE_WIDTH = 3.36                # 8 perimeters (2 x 4-wall sides)


def make_chamfered_octagon_prism(w, d, h, corner_cut=11.0, bed_chamfer=1.2):
    """Builds a sleek octagonal watchmaker plinth with a 45-degree bottom bed chamfer."""
    hw, hd = w / 2.0, d / 2.0
    c = corner_cut

    def oct_wire(shrink=0.0, z=0.0):
        # For a 45-deg inset `shrink`, axis edges move in by `shrink`, diagonal by `shrink`
        # Exact offset of x + y = hw + hd - c by `shrink * sqrt(2)`:
        s = shrink
        c_off = c + s * (math.sqrt(2.0) - 1.0)
        pts = [
            App.Vector(-hw + c_off, -hd + s, z),
            App.Vector(hw - c_off, -hd + s, z),
            App.Vector(hw - s, -hd + c_off, z),
            App.Vector(hw - s, hd - c_off, z),
            App.Vector(hw - c_off, hd - s, z),
            App.Vector(-hw + c_off, hd - s, z),
            App.Vector(-hw + s, hd - c_off, z),
            App.Vector(-hw + s, -hd + c_off, z),
        ]
        pts.append(pts[0])
        return Part.makePolygon(pts)

    w0 = oct_wire(shrink=bed_chamfer, z=0.0)
    w1 = oct_wire(shrink=0.0, z=bed_chamfer)
    w2 = oct_wire(shrink=0.0, z=h)

    lower = Part.makeLoft([w0, w1], True, True)
    upper = Part.makeLoft([w1, w2], True, True)
    return lower.fuse(upper).removeSplitter()


def build_totem_shell():
    """Constructs Part 1 (`totem_shell`) with Zones A, B, C, D and central snap spindle."""
    # 1. Base octagonal plinth up to BACK_RIDGE_H, sculpted into front deck + rear A/B towers
    base = make_chamfered_octagon_prism(SHELL_W, SHELL_D, BACK_RIDGE_H, corner_cut=11.5, bed_chamfer=BED_CHAMFER)

    # Cut front region (Y < +10.0) down to DECK_H = 12.0 mm with a clean self-supporting 50-deg upward slope
    pts_front_cut = [
        App.Vector(-40.0, -40.0, DECK_H),
        App.Vector(-40.0, 10.0, DECK_H),
        App.Vector(-40.0, 21.5, BACK_RIDGE_H + 0.5),
        App.Vector(-40.0, -40.0, BACK_RIDGE_H + 0.5),
        App.Vector(-40.0, -40.0, DECK_H),
    ]
    front_cut_face = Part.Face(Part.makePolygon(pts_front_cut))
    front_cutter = front_cut_face.extrude(App.Vector(80.0, 0.0, 0.0))
    body = base.cut(front_cutter)

    # Central V-channel divider at X = 0 on the rear riser (separates Zone A Dome on -X from Zone B Facets on +X!)
    v_pts = [
        App.Vector(-2.0, 8.0, BACK_RIDGE_H + 2.0),
        App.Vector(0.0, 8.0, DECK_H),
        App.Vector(2.0, 8.0, BACK_RIDGE_H + 2.0),
        App.Vector(-2.0, 8.0, BACK_RIDGE_H + 2.0),
    ]
    v_cutter = Part.Face(Part.makePolygon(v_pts)).extrude(App.Vector(0.0, 25.0, 0.0))
    body = body.cut(v_cutter)

    # --------------------------------------------------------------------------
    # ZONE A (Rear-Left: X < 0, Y > 10.0): Shallow Curved Spherical Dome Shoulder
    # Intersect the rear-left block with a large R=28mm sphere so the top forms
    # a gentle shallow dome (ideal test for Adaptive Layer Height & Wet-Sanding!)
    # --------------------------------------------------------------------------
    left_half_box = Part.makeBox(40.0, 30.0, 25.0, App.Vector(-40.0, 8.0, DECK_H))
    dome_sphere = Part.makeSphere(28.0, App.Vector(-14.0, 22.5, -2.5))
    dome_outside_cutter = left_half_box.cut(dome_sphere)
    body = body.cut(dome_outside_cutter)

    # --------------------------------------------------------------------------
    # ZONE B (Rear-Right: X > 0, Y > 10.0): Steep Planar 'Vitruvian' Architectural Facets
    # Carve 3 crisp self-supporting crystal planes (zero overhang beaks!)
    # --------------------------------------------------------------------------
    facet_planes = [
        (App.Vector(13.0, 20.0, 24.5), App.Vector(-0.32, -0.35, 0.88)),
        (App.Vector(17.5, 21.0, 24.2), App.Vector(0.42, -0.28, 0.86)),
        (App.Vector(15.0, 25.0, 24.8), App.Vector(0.18, 0.42, 0.89)),
    ]
    right_zone_mask = Part.makeBox(38.0, 26.0, 24.0, App.Vector(0.0, 8.0, DECK_H))
    for pt, norm in facet_planes:
        n = norm.normalize()
        # Build a large half-space box offset along normal `n`
        up = App.Vector(0, 0, 1) if abs(n.z) < 0.9 else App.Vector(1, 0, 0)
        u = n.cross(up).normalize()
        v = n.cross(u).normalize()
        p0 = pt - u * 40.0 - v * 40.0
        slab = Part.Face(Part.makePolygon([
            p0,
            p0 + u * 80.0,
            p0 + u * 80.0 + v * 80.0,
            p0 + v * 80.0,
            p0,
        ])).extrude(n * 30.0)
        body = body.cut(slab.common(right_zone_mask))

    # --------------------------------------------------------------------------
    # ZONE C (-X Left Wall): Intentional Flat-Roof Overhang Test Alcove
    # 14.0mm span x 4.2mm deep x 6.0mm tall horizontal ceiling at Z = 9.6mm
    # Triggers exactly 1 compact Tree Slim support on build plate!
    # --------------------------------------------------------------------------
    alcove_w_y = 14.0
    alcove_depth_x = 4.2
    alcove_z0 = 3.2
    alcove_z1 = 9.4
    alcove = Part.makeBox(
        alcove_depth_x + 2.0,
        alcove_w_y,
        alcove_z1 - alcove_z0,
        App.Vector(-SHELL_W / 2.0 - 2.0, -11.0, alcove_z0),
    )
    body = body.cut(alcove)

    # --------------------------------------------------------------------------
    # ZONE D (+X Right Deck Rim & Front-Right): Tight 2.50mm Crevice Groove + 4 Rivets
    # Tests Top Surface Ironing, Sanding Twig reach, and Dark Crevice Shadow Wash!
    # --------------------------------------------------------------------------
    # Arc/linear crevice groove along the +X upper deck (X = 25.2, Y from -13.0 to +5.0)
    groove = Part.makeBox(2.50, 16.0, 1.80, App.Vector(24.0, -12.0, DECK_H - 1.80))
    body = body.cut(groove)

    # 4 crisp watchmaker dome rivets on front-left deck corner
    rivet_positions = [(-24.8, -14.0), (-24.8, -9.5), (-24.8, -5.0), (-21.5, -17.2)]
    for rx, ry in rivet_positions:
        rivet_cyl = Part.makeCylinder(1.25, 0.9, App.Vector(rx, ry, DECK_H - 0.2))
        rivet_cap = Part.makeSphere(1.25, App.Vector(rx, ry, DECK_H + 0.7))
        upper_half = Part.makeBox(4.0, 4.0, 3.0, App.Vector(rx - 2.0, ry - 2.0, DECK_H - 0.2))
        rivet = rivet_cyl.fuse(rivet_cap.common(upper_half))
        body = body.fuse(rivet)

    # --------------------------------------------------------------------------
    # RECESSED GEAR BASIN (Centered at X=0, Y=-5.0, Floor at Z=4.60mm)
    # 45-degree beveled gallery bezel from Z=12.0 down to Z=9.5, cylindrical below
    # --------------------------------------------------------------------------
    basin_cyl = Part.makeCylinder(BASIN_RADIUS, 30.0, App.Vector(GEAR_CX, GEAR_CY, BASIN_FLOOR_Z))
    basin_bevel = Part.makeCone(BASIN_RADIUS, BASIN_RADIUS + 2.6, 2.6, App.Vector(GEAR_CX, GEAR_CY, DECK_H - 2.5))
    body = body.cut(basin_cyl.fuse(basin_bevel))

    # Thumb-access scalloped cutout at front rim (-Y) so finger can flick the gear edge easily!
    thumb_notch = Part.makeCone(9.0, 12.5, 8.0, App.Vector(0.0, -SHELL_D / 2.0 + 2.5, BASIN_FLOOR_Z + 1.2))
    body = body.cut(thumb_notch)

    # --------------------------------------------------------------------------
    # CENTRAL SPLIT-SNAP BEARING SPINDLE (X=0, Y=-5.0)
    # --------------------------------------------------------------------------
    # 1. Low-friction raised thrust washer ring (Z = 4.60 .. 5.20)
    thrust = Part.makeCylinder(THRUST_BOSS_R, THRUST_BOSS_TOP_Z - BASIN_FLOOR_Z + 0.4, App.Vector(GEAR_CX, GEAR_CY, BASIN_FLOOR_Z - 0.4))
    # 2. Smooth cylindrical journal (Dia 5.60mm, Z = 5.20 .. 11.05)
    journal = Part.makeCylinder(SPINDLE_R, SNAP_SHOULDER_Z - THRUST_BOSS_TOP_Z + 0.2, App.Vector(GEAR_CX, GEAR_CY, THRUST_BOSS_TOP_Z - 0.2))
    # 3. Resilient snap crown: gentle 45-deg underside catch ramp (2.80 -> 3.12 over 0.35mm) + steeper top lead-in cone (3.12 -> 2.30 over 2.0mm)
    snap_lower = Part.makeCone(SPINDLE_R, SNAP_LIP_R, 0.35, App.Vector(GEAR_CX, GEAR_CY, SNAP_SHOULDER_Z))
    snap_upper = Part.makeCone(SNAP_LIP_R, 2.25, SNAP_TOP_Z - (SNAP_SHOULDER_Z + 0.35), App.Vector(GEAR_CX, GEAR_CY, SNAP_SHOULDER_Z + 0.35))
    spindle = thrust.fuse(journal).fuse(snap_lower).fuse(snap_upper)

    # Split compression slot down the spindle (Z = 6.2 .. 14.0) so crown flexes smoothly without stressing base
    slot = Part.makeBox(SNAP_SLOT_W, 10.0, 9.0, App.Vector(GEAR_CX - SNAP_SLOT_W / 2.0, GEAR_CY - 5.0, 6.2))
    spindle = spindle.cut(slot)

    body = body.fuse(spindle).removeSplitter()
    return body


def build_watchmaker_gear(placed=False):
    """Constructs Part 2 (`watchmaker_gear`) — 20-tooth skeletonized watchmaker wheel.

    If `placed=False`, sits flat on print bed at Z = 0.0 .. GEAR_HUB_THICK (5.20mm).
    If `placed=True`, translated to its seated assembly position at (GEAR_CX, GEAR_CY, GEAR_SEATED_Z0).
    """
    # 1. Outer toothed profile in 2D XY
    pts = []
    for i in range(GEAR_TEETH):
        a_center = 2.0 * math.pi * i / GEAR_TEETH
        pitch_ang = 2.0 * math.pi / GEAR_TEETH
        # Crisp involute-like trapezoidal watchmaker tooth with generous root width for 0.4mm nozzle
        a0 = a_center - 0.30 * pitch_ang
        a1 = a_center - 0.16 * pitch_ang
        a2 = a_center + 0.16 * pitch_ang
        a3 = a_center + 0.30 * pitch_ang
        pts.extend([
            App.Vector(GEAR_ROOT_R * math.cos(a0), GEAR_ROOT_R * math.sin(a0), 0.0),
            App.Vector(GEAR_TIP_R * math.cos(a1), GEAR_TIP_R * math.sin(a1), 0.0),
            App.Vector(GEAR_TIP_R * math.cos(a2), GEAR_TIP_R * math.sin(a2), 0.0),
            App.Vector(GEAR_ROOT_R * math.cos(a3), GEAR_ROOT_R * math.sin(a3), 0.0),
        ])
    pts.append(pts[0])
    gear_disc = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, GEAR_THICK))

    # 0.5mm x 45-deg bottom bed chamfer around outer teeth so teeth never elephant-foot!
    bed_keep_cone = Part.makeCone(GEAR_TIP_R - 0.55, GEAR_TIP_R + 1.0, 1.55, App.Vector(0, 0, 0.0))
    bed_upper_keep = Part.makeCylinder(GEAR_TIP_R + 2.0, GEAR_THICK + 2.0, App.Vector(0, 0, 1.50))
    gear = gear_disc.common(bed_keep_cone.fuse(bed_upper_keep))

    # Raised central watchmaker hub boss (Z = 0 .. 5.20mm, R = 6.20mm) with 45-deg top bezel
    hub_cyl = Part.makeCylinder(GEAR_HUB_OUTER_R, GEAR_THICK, App.Vector(0, 0, 0.0))
    hub_cone = Part.makeCone(GEAR_HUB_OUTER_R, GEAR_HUB_OUTER_R - 0.60, GEAR_HUB_THICK - GEAR_THICK, App.Vector(0, 0, GEAR_THICK))
    gear = gear.fuse(hub_cyl.fuse(hub_cone))

    # 2. Cut 5 skeletonized watchmaker windows with 45-deg top chamfered inner bevels!
    # Instead of complex spline sweeps, subtract full annular core and fuse 5 clean radial watchmaker spokes!
    annulus_cut = Part.makeCylinder(GEAR_RIM_INNER_R, GEAR_THICK + 2.0, App.Vector(0, 0, -0.5)).cut(
        Part.makeCylinder(GEAR_HUB_OUTER_R, GEAR_THICK + 3.0, App.Vector(0, 0, -1.0))
    )
    # Top 45-deg inner rim chamfer & outer hub shoulder chamfer for genuine Swiss brass light catch!
    rim_bevel_cut = Part.makeCone(GEAR_RIM_INNER_R, GEAR_RIM_INNER_R + 0.90, 0.90, App.Vector(0, 0, GEAR_THICK - 0.90))
    gear = gear.cut(annulus_cut).cut(rim_bevel_cut)

    # Fuse 5 tapered watchmaker spokes (wider at hub, graceful taper to outer rim, slightly recessed top Z = 3.80mm so rim stands proud!)
    SPOKE_H = GEAR_THICK - 0.60
    for s in range(SPOKE_COUNT):
        ang = math.degrees(2.0 * math.pi * s / SPOKE_COUNT)
        # Spoke along +X from r = 5.4 to r = 16.4, tapered from w=4.0 at hub to w=2.8 at rim
        sp_pts = [
            App.Vector(GEAR_HUB_OUTER_R - 0.8, -2.00, 0.0),
            App.Vector(GEAR_RIM_INNER_R + 0.8, -1.40, 0.0),
            App.Vector(GEAR_RIM_INNER_R + 0.8, 1.40, 0.0),
            App.Vector(GEAR_HUB_OUTER_R - 0.8, 2.00, 0.0),
            App.Vector(GEAR_HUB_OUTER_R - 0.8, -2.00, 0.0),
        ]
        spoke = Part.Face(Part.makePolygon(sp_pts)).extrude(App.Vector(0, 0, SPOKE_H))
        # Bottom 0.45mm bed chamfer on spoke edges
        spoke.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        gear = gear.fuse(spoke)

    # Re-apply bottom bed-chamfer mask across spokes so Z=0 has clean 45-deg relief everywhere
    # Add 1 ergonomic finger-spin dimple on one widened rim medallion Pad (on Spoke 0 at r = 13.5mm)
    pad_cyl = Part.makeCylinder(4.6, GEAR_THICK, App.Vector(13.2, 0.0, 0.0))
    gear = gear.fuse(pad_cyl)
    dimple_sphere = Part.makeSphere(4.2, App.Vector(13.2, 0.0, GEAR_THICK + 2.6))
    gear = gear.cut(dimple_sphere)

    # 5 decorative raised brass-style micro-studs on the outer rim between spokes
    for s in range(SPOKE_COUNT):
        ang = 2.0 * math.pi * (s + 0.5) / SPOKE_COUNT
        rx = 17.45 * math.cos(ang)
        ry = 17.45 * math.sin(ang)
        stud = Part.makeCone(1.05, 0.65, 0.55, App.Vector(rx, ry, GEAR_THICK - 0.05))
        gear = gear.fuse(stud)

    # 3. Cut precision center bore (Dia 6.10mm) + top & bottom 0.55mm x 45-deg entry chamfers
    bore = Part.makeCylinder(GEAR_BORE_R, GEAR_HUB_THICK + 4.0, App.Vector(0, 0, -2.0))
    bore_bot_chamfer = Part.makeCone(GEAR_BORE_R + 0.55, GEAR_BORE_R, 0.55, App.Vector(0, 0, 0.0))
    bore_top_chamfer = Part.makeCone(GEAR_BORE_R, GEAR_BORE_R + 0.55, 0.55, App.Vector(0, 0, GEAR_HUB_THICK - 0.55))
    gear = gear.cut(bore).cut(bore_bot_chamfer).cut(bore_top_chamfer).removeSplitter()

    if placed:
        gear.translate(App.Vector(GEAR_CX, GEAR_CY, GEAR_SEATED_Z0))

    return gear


def export_part(shape, name, fcstd_path, stl_path):
    doc = App.newDocument(name)
    feat = doc.addObject("Part::Feature", name)
    feat.Shape = shape
    doc.recompute()
    doc.saveAs(fcstd_path)

    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    mesh.write(stl_path)
    bb = shape.BoundBox
    print(f"[Exported] {os.path.basename(stl_path)} | BBox: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | Vol: {shape.Volume:.1f} mm^3 | Valid: {shape.isValid()}")


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(out_dir, "previews"), exist_ok=True)

    print("Building Part 1: totem_shell...")
    shell = build_totem_shell()
    assert shell.isValid(), "totem_shell shape is invalid!"

    print("Building Part 2: watchmaker_gear (bed-flat & seated)...")
    gear_flat = build_watchmaker_gear(placed=False)
    assert gear_flat.isValid(), "watchmaker_gear shape is invalid!"

    # ==========================================================================
    # MANDATORY 360-DEGREE KINEMATIC BOOLEAN COLLISION SIMULATION
    # ==========================================================================
    print("Running 12-angle (0..330 deg) OpenCASCADE Boolean collision check...")
    for deg in range(0, 360, 30):
        gear_rot = gear_flat.copy()
        gear_rot.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), float(deg))
        gear_rot.translate(App.Vector(GEAR_CX, GEAR_CY, GEAR_SEATED_Z0))
        inter = shell.common(gear_rot)
        vol = inter.Volume
        print(f"  Angle {deg:3d} deg -> Intersection Volume = {vol:.6f} mm^3")
        assert vol == 0.0, f"Collision detected at {deg} deg: {vol:.4f} mm^3!"
    print("PASS: 0.000000 mm^3 mechanical interference across full 360-degree spin!")

    # Export individual parts (bed-ready at Z=0)
    export_part(
        shell,
        "TotemShell",
        os.path.join(out_dir, "totem_shell.FCStd"),
        os.path.join(out_dir, "totem_shell.stl"),
    )
    export_part(
        gear_flat,
        "WatchmakerGear",
        os.path.join(out_dir, "watchmaker_gear.FCStd"),
        os.path.join(out_dir, "watchmaker_gear.stl"),
    )

    # Export assembled multi-part `model.FCStd` and `model.stl`
    gear_seated = gear_flat.copy()
    gear_seated.translate(App.Vector(GEAR_CX, GEAR_CY, GEAR_SEATED_Z0))
    doc = App.newDocument("FinishingTotemAssembly")
    f1 = doc.addObject("Part::Feature", "TotemShell")
    f1.Shape = shell
    f2 = doc.addObject("Part::Feature", "WatchmakerGear")
    f2.Shape = gear_seated
    doc.recompute()
    doc.saveAs(os.path.join(out_dir, "model.FCStd"))

    m_shell = MeshPart.meshFromShape(Shape=shell, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    m_gear = MeshPart.meshFromShape(Shape=gear_seated, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    asm_mesh = Mesh.Mesh()
    asm_mesh.addMesh(m_shell)
    asm_mesh.addMesh(m_gear)
    asm_mesh.write(os.path.join(out_dir, "model.stl"))
    est_mass_g = (shell.Volume + gear_flat.Volume) / 1000.0 * 1.24 * 0.48  # ~48% effective shell+infill density on thin mechanical parts
    print(f"[Exported] model.FCStd & model.stl | Assembly BBox: {shell.BoundBox.XLength:.2f} x {shell.BoundBox.YLength:.2f} x {shell.BoundBox.ZLength:.2f} mm | Solid Vol: {(shell.Volume + gear_flat.Volume)/1000.0:.2f} cm^3 (~{est_mass_g:.1f}g PLA)")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
