#!/usr/bin/env python3
"""Build script for The Ghost Balloon redesign - Iteration 3.3.

Generates deliverables for BOTH aesthetic options (without .step files per workspace rules):
- Option 1A (Smooth Taut Straight Riser - plugs directly into already-printed rope_base):
  1. rope_riser (.FCStd, .stl): Dead-straight Ø4.00mm smooth riser, zero crimp, integral pins.
  2. rope_monolithic (.FCStd, .stl): Continuous 1-piece counterpart with straight riser, zero crimp.
  (Preserves existing rope_base.FCStd & rope_base.stl untouched.)

- Option 1B (3-Strand Helical Twisted Rope - 2-Piece + 1-Piece Monolithic):
  3. rope_base_twisted (.FCStd, .stl): 2.5-loop naturally fallen 3-strand rope base, flat Z=0 cut,
     concealed Ø2.20x12.0mm internal socket at Z=30.0mm.
  4. rope_riser_twisted (.FCStd, .stl): Dead-straight Ø4.00mm 3-strand twisted riser, phase-aligned
     at Z=30.0mm, zero crimp, +Y back-flat strip & 40° overhang relief (0 middle ridge supports),
     plus integrated breakaway 1-layer mouse-ear hold-down discs & single-wall pin keels on Z=0.
  5. rope_monolithic_twisted (.FCStd, .stl): Singular 1-piece continuous 3-strand helical twisted
     fallen floor loops + full 360° dead-straight vertical twisted riser (prints upright support-free).

- Shared Components:
  6. ghost_enlarged_hand (.stl): Sleeker sculpted solid-paw active pinch-clamp hand built from pristine
     original ghost.stl (elliptical 3.60x3.80mm inner pinch bore, 3.35mm snap throat with V-mouth lead-in,
     and two 6.0mm pitch-matched horizontal micro-grip cushions -> 3.44mm) so the ghost grips firmly at
     ANY height with zero downward slip.
  7. balloon (.stl): Preserved modified balloon with 6.70mm socket depth.
"""

import sys
import os
import math
import subprocess

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/ghost_balloon"
SCRATCH_SRC_DIR = "/usr/local/google/home/aashvij/.gemini/jetski/brain/9a014a2d-75ee-4040-9364-e2677bc9e874/scratch/ghost_balloon"
FREECAD_LIB = "/usr/lib/freecad-python3/lib"

if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Part
import MeshPart

# ==============================================================================
# TOP-LEVEL PARAMETRIC DESIGN VARIABLES (Bambu Lab A1 - 0.4mm Nozzle)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42

# Rope Envelope & Joint Parameters
ROPE_OUTER_DIA = 4.00          # Ø4.00 mm outer diameter on BOTH Option 1A and Option 1B
ROPE_RADIUS = ROPE_OUTER_DIA / 2.0
TWIST_LOBE_OFFSET = 0.55       # 3-strand lobe radial offset (mm)
TWIST_LOBE_RADIUS = 1.45       # 3-strand lobe radius -> 0.55 + 1.45 = 2.00mm (Ø4.00mm crest, Ø3.29mm valley)
TWIST_PITCH = 18.00            # 18.0mm per full 360° twist (6.0mm strand repeat, ~35° marine lay angle)

SPLIT_Z = 30.00                # Concealed base-to-riser split plane (mm)
RISER_TOP_Z = 127.50           # Top shoulder of vertical riser where balloon nozzle seats (mm)

# Concealed Internal Tenon & Socket Joint (Z = 18.0 .. 30.0 mm)
TENON_DIA = 1.80               # Integral bottom pin diameter (fits both Ø2.40 smooth & Ø2.20 twisted sockets)
TENON_LEN = 11.80              # Pin extends from Z=30.0 down to Z=18.2mm (0.20mm axial bottom clearance)
TENON_CHAMFER = 0.40           # Conical lead-in chamfer at bottom tip
TWISTED_SOCKET_DIA = 2.20      # Internal socket in rope_base_twisted (0.20mm/side clearance, thick groove walls)
TWISTED_SOCKET_DEPTH = 12.00   # Socket from Z=30.0 down to Z=18.0mm

# Balloon Top Pin (Z = 127.5 .. 134.0 mm)
BALLOON_PIN_DIA = 2.80         # Fits Ø3.38x3.49mm balloon nozzle socket with ~0.30mm/side clearance
BALLOON_PIN_LEN = 6.50         # Matches 6.70mm modified balloon hole depth (0.20mm axial top clearance)
BALLOON_PIN_CHAMFER = 0.40

# Active Pinch-Clamp Ghost Hand Parameters (Iteration 3.3 - Calibrated from Physical Fit Test)
HAND_BORE_CENTER_X = 0.00
HAND_BORE_CENTER_Y = -25.10    # >7.5mm clear of cloak pleats across entire vertical travel
HAND_BORE_WIDTH_X = 3.60       # Active horizontal pinch width (< 3.80-3.85mm 3-strand span -> continuous grip!)
HAND_BORE_DEPTH_Y = 3.80       # Elliptical front-to-back depth capturing rope cleanly behind retention lip
HAND_THROAT_GAP = 3.35         # Front snap-detent lip (0.25mm narrower than bore so rope clicks in & stays captured)
HAND_CUSHION_AMP = 0.08        # Two 0.08mm/side smooth horizontal micro-grip cushions (3.44mm) spaced 6.0mm apart
HAND_CUSHION_PITCH = 6.00      # Matches exact 18.0mm / 3 = 6.00mm axial strand repeat of 3-strand twisted rope
HAND_PAW_INFLATE_X = 0.15      # Sleeker +15% outer paw width (~11.4mm vs old 12.8mm) for natural look & smooth flex

# Option 1B Horizontal Print-Bed Support-Free Back-Relief & Breakaway Hold-Down Anchor Parameters
RISER_BACK_FLAT_Y = 1.40       # +Y flat bed-contact cut (0.60mm trim -> 3.40mm deep x 4.00mm wide, unbroken Layer-1 ribbon)
RISER_BACK_SHOULDER_X = 0.75   # Half-width of flat Layer-1 ribbon on PEI plate (1.50mm x 97.5mm = 146.5mm² bed contact)
RISER_BACK_RELIEF_DEG = 40.0   # Self-supporting side-back relief angle (min 40° > Bambu 30° threshold -> 0 ridge supports)
RISER_PRINT_CENTER_Z = 0.5 * ((SPLIT_Z - TENON_LEN) + (RISER_TOP_Z + BALLOON_PIN_LEN))  # 76.10mm midpoint for centering STL on Y=0
HOLD_DOWN_PAD_H = 0.24         # 1-layer (0.20mm slice) zero-gap mouse-ear thickness (sampled at Z=0.10, skipped at Z=0.30)
HOLD_DOWN_KEEL_W = 0.45        # Single-extrusion-wall (0.42mm) snappable keel bridging floating pins to Z=0.00mm
HOLD_DOWN_BOT_EAR_DIA = 16.00  # Ø16mm zero-gap mouse-ear disc anchoring thinner tenon + lower shaft shoulder
HOLD_DOWN_TOP_EAR_DIA = 12.00  # Ø12mm zero-gap mouse-ear disc anchoring thicker balloon pin + upper shaft shoulder

# Floor Coil Control Points (2.5 loose naturally fallen loops + 90° smooth vertical sweep to Z=18.0mm)
FLOOR_CTRL_PTS = [
    (18.0, -30.0, 1.7),   # tip of tail
    (26.0, -16.0, 1.7),   # outer sweep
    (22.0,  12.0, 1.7),   # front curve
    (8.0,   26.0, 1.7),   # sweeping under ghost (+Y)
    (-14.0, 30.0, 1.7),   # peak under ghost cantilever (-X, +Y)
    (-30.0, 18.0, 1.7),   # left wide loop
    (-32.0, -4.0, 1.7),   # left rear
    (-22.0, -20.0, 1.7),  # bottom rear
    (-6.0, -22.0, 1.7),   # crossing loop
    (8.0,  -14.0, 1.7),   # inner loop
    (12.0,   0.0, 1.7),   # inner front
    (6.0,   10.0, 1.7),   # approaching center
    (0.0,    5.0, 1.7),   # base of 90 deg sweep
    (0.0,    2.0, 4.0),   # 90 deg elbow transition
    (0.0,    0.6, 8.5),   # elbow rising
    (0.0,    0.0, 15.0),  # vertical alignment
    (0.0,    0.0, 18.0),  # tangent-locked vertical handoff at (0, 0, 18.0)
]


def make_floor_bspline():
    """Builds the floor + 90° elbow BSpline locked to vertical tangent (0,0,1) at (0,0,18)."""
    ctrl = [App.Vector(*p) for p in FLOOR_CTRL_PTS]
    bs = Part.BSplineCurve()
    tangents = [App.Vector(0, 0, 0)] * len(ctrl)
    flags = [False] * len(ctrl)
    tangents[-1] = App.Vector(0, 0, 1)
    flags[-1] = True
    bs.interpolate(Points=ctrl, Tangents=tangents, TangentFlags=flags)
    return bs


def make_bottom_tenon():
    """Builds the concealed Ø1.80 x 11.80mm integral bottom tenon dowel pin (Z=18.2..30.0)."""
    r_pin = TENON_DIA / 2.0
    z_tip = SPLIT_Z - TENON_LEN
    cyl = Part.makeCylinder(
        r_pin,
        TENON_LEN - TENON_CHAMFER,
        App.Vector(0, 0, z_tip + TENON_CHAMFER),
        App.Vector(0, 0, 1),
    )
    chamfer = Part.makeCone(
        r_pin - TENON_CHAMFER,
        r_pin,
        TENON_CHAMFER,
        App.Vector(0, 0, z_tip),
        App.Vector(0, 0, 1),
    )
    return cyl.fuse(chamfer)


def make_top_balloon_pin():
    """Builds the Ø2.80 x 6.50mm integral top balloon nozzle pin (Z=127.5..134.0)."""
    r_pin = BALLOON_PIN_DIA / 2.0
    cyl_h = BALLOON_PIN_LEN - BALLOON_PIN_CHAMFER
    cyl = Part.makeCylinder(
        r_pin,
        cyl_h,
        App.Vector(0, 0, RISER_TOP_Z),
        App.Vector(0, 0, 1),
    )
    cone = Part.makeCone(
        r_pin,
        r_pin - BALLOON_PIN_CHAMFER,
        BALLOON_PIN_CHAMFER,
        App.Vector(0, 0, RISER_TOP_Z + cyl_h),
        App.Vector(0, 0, 1),
    )
    return cyl.fuse(cone)


def make_3strand_wire(center, n_vec, b_vec, phi):
    """Creates a single closed 3-arc wire for a 3-strand helical rope cross-section."""
    d = TWIST_LOBE_OFFSET
    rl = TWIST_LOBE_RADIUS
    r_valley = d * 0.5 + math.sqrt(rl * rl - (d * math.sin(math.pi / 3.0)) ** 2)
    r_crest = d + rl
    edges = []
    for k in range(3):
        a1 = phi + math.radians(k * 120.0 - 60.0)
        am = phi + math.radians(k * 120.0)
        a2 = phi + math.radians(k * 120.0 + 60.0)
        p1 = center + n_vec * (r_valley * math.cos(a1)) + b_vec * (r_valley * math.sin(a1))
        pm = center + n_vec * (r_crest * math.cos(am)) + b_vec * (r_crest * math.sin(am))
        p2 = center + n_vec * (r_valley * math.cos(a2)) + b_vec * (r_valley * math.sin(a2))
        edges.append(Part.Edge(Part.Arc(p1, pm, p2)))
    return Part.Wire(edges)


def compute_bishop_frames(bs, step_mm=1.6):
    """Computes rotation-minimizing (Bishop) frames at uniform arc-length intervals."""
    disc_pts = bs.discretize(Distance=step_mm)
    u_vals = [bs.parameter(p) for p in disc_pts]

    frames = []
    p_prev = bs.value(u_vals[0])
    t_prev = bs.tangent(u_vals[0])[0]
    t_prev.normalize()
    n_prev = App.Vector(0, 0, 1).cross(t_prev)
    n_prev.normalize()
    b_prev = t_prev.cross(n_prev)
    b_prev.normalize()
    s_acc = 0.0
    frames.append((p_prev, t_prev, n_prev, b_prev, s_acc))

    for u in u_vals[1:]:
        p = bs.value(u)
        s_acc += (p - p_prev).Length
        t_vec = bs.tangent(u)[0]
        t_vec.normalize()
        v_rot = t_prev.cross(t_vec)
        if v_rot.Length > 1e-7:
            axis = App.Vector(v_rot)
            axis.normalize()
            cos_a = max(-1.0, min(1.0, t_prev.dot(t_vec)))
            angle_deg = math.degrees(math.atan2(v_rot.Length, cos_a))
            n_vec = App.Rotation(axis, angle_deg).multVec(n_prev)
        else:
            n_vec = App.Vector(n_prev)
        n_vec = n_vec - t_vec * n_vec.dot(t_vec)
        n_vec.normalize()
        b_vec = t_vec.cross(n_vec)
        b_vec.normalize()
        frames.append((p, t_vec, n_vec, b_vec, s_acc))
        p_prev, t_prev, n_prev, b_prev = p, t_vec, n_vec, b_vec

    return frames


def save_fcstd_and_stl(doc, obj_name, shape, base_filename, stl_shape=None):
    """Validates B-Rep shape and exports .FCStd and high-res .stl (no .step per rules)."""
    assert shape.isValid(), f"Invalid B-Rep solid generated for {base_filename}!"
    feat = doc.addObject("Part::Feature", obj_name)
    feat.Shape = shape
    doc.recompute()

    fcstd_path = os.path.join(PROJECT_DIR, f"{base_filename}.FCStd")
    stl_path = os.path.join(PROJECT_DIR, f"{base_filename}.stl")

    doc.saveAs(fcstd_path)
    export_shape = stl_shape if stl_shape is not None else shape
    assert export_shape.isValid(), f"Invalid STL export B-Rep solid for {base_filename}!"
    mesh = MeshPart.meshFromShape(Shape=export_shape, LinearDeflection=0.04, AngularDeflection=0.10)
    mesh.write(stl_path)
    print(f"  -> Saved {fcstd_path} & {stl_path} (Valid=True, Vol={shape.Volume:.2f} mm³)")


def build_option_1a_smooth(bs_floor):
    """Builds Option 1A: Dead-straight smooth Ø4.00mm rope_riser and rope_monolithic."""
    print("\n--- [Option 1A] Building Smooth Taut Straight Riser & Monolithic ---")
    print("  (Existing rope_base.FCStd & rope_base.stl preserved 100% untouched)")

    tenon = make_bottom_tenon()
    pin_top = make_top_balloon_pin()

    # 1. rope_riser (Option 1A): Pure dead-straight Ø4.00mm cylinder Z=30.0..127.5 + pins
    doc_riser = App.newDocument("RopeRiser")
    shaft = Part.makeCylinder(
        ROPE_RADIUS,
        RISER_TOP_Z - SPLIT_Z,
        App.Vector(0, 0, SPLIT_Z),
        App.Vector(0, 0, 1),
    )
    riser_solid = shaft.fuse(tenon).fuse(pin_top)
    save_fcstd_and_stl(doc_riser, "RopeRiser", riser_solid, "rope_riser")
    App.closeDocument(doc_riser.Name)

    # 2. rope_monolithic (Option 1A 1-piece counterpart): Floor sweep + straight vertical shaft
    doc_mono = App.newDocument("RopeMonolithic")
    mono_pts = FLOOR_CTRL_PTS + [
        (0.0, 0.0, 22.0),
        (0.0, 0.0, 30.0),
        (0.0, 0.0, 50.0),
        (0.0, 0.0, 80.0),
        (0.0, 0.0, 105.0),
        (0.0, 0.0, RISER_TOP_Z),
    ]
    mono_ctrl = [App.Vector(*p) for p in mono_pts]
    curv_mono = Part.BSplineCurve()
    curv_mono.interpolate(mono_ctrl)
    wire_mono = Part.Wire([Part.Edge(curv_mono)])

    p0 = mono_ctrl[0]
    t0 = curv_mono.tangent(curv_mono.FirstParameter)[0]
    t0.normalize()
    prof_mono = Part.Wire([Part.Edge(Part.Circle(p0, t0, ROPE_RADIUS))])
    pipe_mono = wire_mono.makePipeShell([prof_mono], True, False, 1)
    if pipe_mono.Volume < 0:
        pipe_mono.reverse()

    p0 = bs_floor.value(bs_floor.FirstParameter)
    stopper = Part.makeSphere(ROPE_RADIUS * 1.15, p0)
    mono_solid = pipe_mono.fuse(stopper).fuse(pin_top)
    bed_cutter = Part.makeBox(200, 200, 50, App.Vector(-100, -100, -50.0))
    mono_solid = mono_solid.cut(bed_cutter)
    save_fcstd_and_stl(doc_mono, "RopeMonolithic", mono_solid, "rope_monolithic")
    App.closeDocument(doc_mono.Name)


def build_option_1b_twisted(_bs_floor):
    """Builds Option 1B: Phase-matched 3-Strand Helical Twisted Base & Straight Riser."""
    print("\n--- [Option 1B] Building 3-Strand Helical Twisted Base & Straight Riser ---")

    base_pts = FLOOR_CTRL_PTS[:-1] + [
        (0.0, 0.0, 22.0),
        (0.0, 0.0, 31.5),
    ]
    bs_base = Part.BSplineCurve()
    bs_base.interpolate([App.Vector(*p) for p in base_pts])

    frames_base = compute_bishop_frames(bs_base, step_mm=1.6)
    _, _, n_end, b_end, s_end = frames_base[-1]
    z_end = frames_base[-1][0].z
    t_vert = App.Vector(0, 0, 1)
    n_vert = n_end - t_vert * n_end.dot(t_vert)
    n_vert.normalize()
    b_vert = t_vert.cross(n_vert)
    b_vert.normalize()
    s_at_split = s_end - (z_end - SPLIT_Z)

    # 1. rope_base_twisted: Floor coils + 90° sweep + vertical stem cut flush at Z=30.0mm
    doc_base_tw = App.newDocument("RopeBaseTwisted")
    wires_base = [
        make_3strand_wire(pos, n_v, b_v, 2.0 * math.pi * s / TWIST_PITCH)
        for (pos, _, n_v, b_v, s) in frames_base
    ]
    loft_base = Part.makeLoft(wires_base, True, False, False, 5)
    if loft_base.Volume < 0:
        loft_base.reverse()
    if loft_base.Volume < 0:
        loft_base.reverse()
    stopper_tw = Part.makeSphere(ROPE_RADIUS * 1.12, frames_base[0][0])
    base_tw_solid = loft_base.fuse(stopper_tw)

    # Flat bed adhesion cut at Z=0.0 and split plane cut at Z=30.0
    base_tw_solid = base_tw_solid.cut(Part.makeBox(200, 200, 50, App.Vector(-100, -100, -50.0)))
    base_tw_solid = base_tw_solid.cut(Part.makeBox(200, 200, 50, App.Vector(-100, -100, SPLIT_Z)))

    # Concealed internal socket (Ø2.20mm x 12.0mm, Z=18.0..30.0) + tiny 0.25mm lead-in mouth bevel
    r_sock = TWISTED_SOCKET_DIA / 2.0
    sock_cyl = Part.makeCylinder(
        r_sock,
        TWISTED_SOCKET_DEPTH + 0.5,
        App.Vector(0, 0, SPLIT_Z - TWISTED_SOCKET_DEPTH),
        App.Vector(0, 0, 1),
    )
    sock_bevel = Part.makeCone(
        r_sock,
        r_sock + 0.20,
        0.25,
        App.Vector(0, 0, SPLIT_Z - 0.25),
        App.Vector(0, 0, 1),
    )
    base_tw_solid = base_tw_solid.cut(sock_cyl.fuse(sock_bevel))
    save_fcstd_and_stl(doc_base_tw, "RopeBaseTwisted", base_tw_solid, "rope_base_twisted")
    App.closeDocument(doc_base_tw.Name)

    # 2. rope_riser_twisted: Dead-straight 3-strand vertical riser, exact phase continuity at Z=30.0mm
    doc_riser_tw = App.newDocument("RopeRiserTwisted")
    z_start = 28.5
    n_riser = int(round((RISER_TOP_Z - z_start) / 1.5))
    frames_riser = []
    for i in range(n_riser + 1):
        z = z_start + (RISER_TOP_Z - z_start) * i / n_riser
        s = s_at_split + (z - SPLIT_Z)
        frames_riser.append((App.Vector(0, 0, z), t_vert, n_vert, b_vert, s))

    wires_riser = [
        make_3strand_wire(pos, n_v, b_v, 2.0 * math.pi * s / TWIST_PITCH)
        for (pos, _, n_v, b_v, s) in frames_riser
    ]
    loft_riser = Part.makeLoft(wires_riser, True, False, False, 5)
    if loft_riser.Volume < 0:
        loft_riser.reverse()
    # Trim strictly below Z=30.0mm so bottom face mates flush at Z=30.0mm with exact helical phase
    riser_tw_body = loft_riser.cut(Part.makeBox(200, 200, 50, App.Vector(-100, -100, SPLIT_Z - 50.0)))

    # Self-supporting +Y back-side flat bed-contact strip + 40° side-back relief wedges (Iteration 3.1):
    # - Keeps full 4.00mm ±X width (100% C-clip grip) & untouched -Y front/side 3-strand rope lay
    # - Creates unbroken 1.50mm x 97.5mm Layer-1 ribbon on Z=0 and eliminates 100% of <30° ridge overhangs
    riser_tw_body = riser_tw_body.cut(
        Part.makeBox(20.0, 10.0, 105.0, App.Vector(-10.0, RISER_BACK_FLAT_Y, SPLIT_Z - 1.0))
    )
    slope_back = math.tan(math.radians(RISER_BACK_RELIEF_DEG))
    for sign in (1.0, -1.0):
        p1 = App.Vector(sign * RISER_BACK_SHOULDER_X, RISER_BACK_FLAT_Y, SPLIT_Z - 1.0)
        p2 = App.Vector(sign * 5.0, RISER_BACK_FLAT_Y, SPLIT_Z - 1.0)
        p3 = App.Vector(
            sign * 5.0,
            RISER_BACK_FLAT_Y - (5.0 - RISER_BACK_SHOULDER_X) * slope_back,
            SPLIT_Z - 1.0,
        )
        w_rel = Part.Wire([Part.makeLine(p1, p2), Part.makeLine(p2, p3), Part.makeLine(p3, p1)])
        wedge = Part.Face(w_rel).extrude(App.Vector(0.0, 0.0, (RISER_TOP_Z - SPLIT_Z) + 2.0))
        if wedge.Volume < 0:
            wedge.reverse()
        riser_tw_body = riser_tw_body.cut(wedge)

    tenon = make_bottom_tenon()
    pin_top = make_top_balloon_pin()
    riser_tw_solid = riser_tw_body.fuse(tenon).fuse(pin_top)

    # Pre-orient STL copy horizontally flat on Z=0 (+Y back flat sits flush on Z_bed=0, centered at XY=(0,0))
    riser_tw_print = riser_tw_solid.copy()
    riser_tw_print.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(1.0, 0.0, 0.0), -90.0)
    riser_tw_print.translate(App.Vector(0.0, -RISER_PRINT_CENTER_Z, RISER_BACK_FLAT_Y))

    # Add integrated breakaway hold-down anchors (Iteration 3.2):
    # 1. Single-wall 0.45mm keel under floating Ø1.80mm tenon (Z=0..0.50mm gap -> 0mm gap, eliminates ski-tip curl)
    # 2. Ø16mm x 1-layer zero-gap mouse-ear disc at thinner end + Ø12mm x 1-layer mouse-ear + web at thicker end
    y_bot_cyl_start = (SPLIT_Z - TENON_LEN + TENON_CHAMFER) - RISER_PRINT_CENTER_Z   # -57.50 mm
    y_bot_shoulder = SPLIT_Z - RISER_PRINT_CENTER_Z                                  # -46.10 mm
    y_top_shoulder = RISER_TOP_Z - RISER_PRINT_CENTER_Z                              # +51.40 mm
    y_top_cyl_end = (RISER_TOP_Z + BALLOON_PIN_LEN - BALLOON_PIN_CHAMFER) - RISER_PRINT_CENTER_Z  # +57.50 mm

    keel_bot = Part.makeBox(
        HOLD_DOWN_KEEL_W,
        (y_bot_shoulder + 0.30) - y_bot_cyl_start,
        0.85,
        App.Vector(-HOLD_DOWN_KEEL_W / 2.0, y_bot_cyl_start, 0.0),
    )
    ear_bot = Part.makeCylinder(
        HOLD_DOWN_BOT_EAR_DIA / 2.0,
        HOLD_DOWN_PAD_H,
        App.Vector(0.0, -52.00, 0.0),
        App.Vector(0.0, 0.0, 1.0),
    )
    keel_top = Part.makeBox(
        HOLD_DOWN_KEEL_W,
        y_top_cyl_end - (y_top_shoulder - 0.30),
        0.60,
        App.Vector(-HOLD_DOWN_KEEL_W / 2.0, y_top_shoulder - 0.30, 0.0),
    )
    ear_top = Part.makeCylinder(
        HOLD_DOWN_TOP_EAR_DIA / 2.0,
        HOLD_DOWN_PAD_H,
        App.Vector(0.0, 54.80, 0.0),
        App.Vector(0.0, 0.0, 1.0),
    )
    hold_down_anchors = keel_bot.fuse(ear_bot).fuse(keel_top).fuse(ear_top)
    riser_tw_print_anchored = riser_tw_print.fuse(hold_down_anchors)

    save_fcstd_and_stl(
        doc_riser_tw,
        "RopeRiserTwisted",
        riser_tw_solid,
        "rope_riser_twisted",
        stl_shape=riser_tw_print_anchored,
    )
    App.closeDocument(doc_riser_tw.Name)

    # 3. rope_monolithic_twisted: 1-piece continuous 3-strand helical floor loops + full 360° straight riser
    doc_mono_tw = App.newDocument("RopeMonolithicTwisted")
    mono_tw_pts = FLOOR_CTRL_PTS[:-1] + [
        (0.0, 0.0, 21.0),
        (0.0, 0.0, 26.0),
        (0.0, 0.0, 32.0),
    ]
    bs_mono_tw = Part.BSplineCurve()
    bs_mono_tw.interpolate([App.Vector(*p) for p in mono_tw_pts])
    frames_m_raw = compute_bishop_frames(bs_mono_tw, step_mm=1.6)
    frames_mono_tw = [f for f in frames_m_raw if f[0].z < 29.2]

    p_last, _, n_m_end, b_m_end, s_last = frames_mono_tw[-1]
    n_m_vert = n_m_end - t_vert * n_m_end.dot(t_vert)
    n_m_vert.normalize()
    b_m_vert = t_vert.cross(n_m_vert)
    b_m_vert.normalize()

    z0_m = p_last.z
    n_up = int(round((RISER_TOP_Z - z0_m) / 1.5))
    for i in range(1, n_up + 1):
        z_cur = z0_m + (RISER_TOP_Z - z0_m) * i / n_up
        s_cur = s_last + (z_cur - z0_m)
        frames_mono_tw.append((App.Vector(0.0, 0.0, z_cur), t_vert, n_m_vert, b_m_vert, s_cur))

    wires_mono_tw = [
        make_3strand_wire(pos, n_v, b_v, 2.0 * math.pi * s / TWIST_PITCH)
        for (pos, _, n_v, b_v, s) in frames_mono_tw
    ]
    loft_mono_tw = Part.makeLoft(wires_mono_tw, True, False, False, 5)
    if loft_mono_tw.Volume < 0:
        loft_mono_tw.reverse()
    stopper_mono_tw = Part.makeSphere(ROPE_RADIUS * 1.12, frames_mono_tw[0][0])
    mono_tw_solid = (
        loft_mono_tw.fuse(stopper_mono_tw)
        .fuse(make_top_balloon_pin())
        .cut(Part.makeBox(200, 200, 50, App.Vector(-100, -100, -50.0)))
    )
    save_fcstd_and_stl(doc_mono_tw, "RopeMonolithicTwisted", mono_tw_solid, "rope_monolithic_twisted")
    App.closeDocument(doc_mono_tw.Name)


def build_ghost_enlarged_hand():
    """Sculpts active pinch-clamp C-clip hand on pristine original ghost.stl via headless Blender."""
    print("\n--- [Shared] Building ghost_enlarged_hand.stl (Active Pinch-Clamp + 6.0mm Micro-Grip Cushions) ---")
    src_ghost = os.path.join(SCRATCH_SRC_DIR, "ghost.stl")
    out_ghost = os.path.join(PROJECT_DIR, "ghost_enlarged_hand.stl")
    assert os.path.exists(src_ghost), f"Missing source ghost mesh: {src_ghost}"

    rx_nom = HAND_BORE_WIDTH_X / 2.0
    ry_nom = HAND_BORE_DEPTH_Y / 2.0
    throat_nom = HAND_THROAT_GAP / 2.0

    blender_expr = f"""
import bpy, bmesh, math

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath={repr(src_ghost)})
ghost = bpy.context.selected_objects[0]

bm = bmesh.new()
bm.from_mesh(ghost.data)
bm.verts.ensure_lookup_table()

# 1. Isolate outer arm skin vs inner hollow arm-tip pocket in local raised-arm bounding box
box_verts = set(v for v in bm.verts if -9.0 < v.co.x < 9.0 and v.co.y < -17.2 and -9.0 < v.co.z < 11.0)
visited = set()
comps = []
for v in box_verts:
    if v not in visited:
        c = []
        q = [v]
        visited.add(v)
        while q:
            curr = q.pop()
            c.append(curr)
            for e in curr.link_edges:
                nb = e.other_vert(curr)
                if nb in box_verts and nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        comps.append(c)

comps.sort(key=lambda c: min(v.co.y for v in c))
outer_arm, inner_cav = comps[0], comps[1]

# 1A. Smoothly retract ONLY the inner arm-tip pocket behind Y = -19.2mm so the pinch jaws are
#     100% solid elastic PLA, leaving the hollow tealight cloak cavity & Ø38mm bottom opening untouched.
for v in inner_cav:
    if v.co.y < -18.0:
        dy = -18.0 - v.co.y
        v.co.y = -18.0 - dy / (1.0 + dy / 1.4)

# 1B. Sleeker, strictly monotonic C1 sculptural inflation (+15% X -> ~11.4mm cute paw proportions)
def smoothstep(edge0, edge1, val):
    t = max(0.0, min(1.0, (val - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)

z_center = 2.6
for v in outer_arm:
    x, y, z = v.co.x, v.co.y, v.co.z
    wy = smoothstep(-17.8, -21.8, y)
    wz = 1.0 - smoothstep(4.8, 9.8, abs(z - z_center))
    wx = 1.0 - smoothstep(5.2, 8.8, abs(x))
    w = wy * wz * wx
    if w > 0.0:
        v.co.x = x * (1.0 + {HAND_PAW_INFLATE_X} * w)
        v.co.y = -17.8 + (y - (-17.8)) * (1.0 + 0.12 * w)
        v.co.z = z_center + (z - z_center) * (1.0 + 0.14 * w)

bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(ghost.data)
bm.free()
ghost.data.update()

# 2. Construct 1-piece smooth parametric active pinch-clamp cutter in bmesh:
#    - 3.35mm snap throat with 20° self-centering front V-mouth
#    - 3.60mm x 3.80mm elliptical active pinch bore (keeps jaws continuously squeezing 3.80-3.85mm rope)
#    - Two smooth 0.08mm/side horizontal micro-grip cushions at Z=+0.10mm & Z=+6.10mm (6.0mm strand pitch)
cx, cy = {HAND_BORE_CENTER_X}, {HAND_BORE_CENTER_Y}
rx_nom = {rx_nom}
ry_nom = {ry_nom}
throat_nom = {throat_nom}
cush_amp = {HAND_CUSHION_AMP}
cush_pitch = {HAND_CUSHION_PITCH}

def loop_points_at_z(z):
    if z > 6.45:
        dz_f = (z - 6.45) * 0.50
    elif z < -0.25:
        dz_f = (-0.25 - z) * 0.50
    else:
        dz_f = 0.0

    env_z = smoothstep(-0.45, 0.05, z) * (1.0 - smoothstep(6.15, 6.65, z))
    w_z = env_z * 0.5 * (1.0 + math.cos(2.0 * math.pi * (z - 0.10) / cush_pitch))

    rx = rx_nom + dz_f
    ry = ry_nom + dz_f
    x_thr = throat_nom + 0.70 * dz_f
    ratio = min(0.985, x_thr / rx)
    p_lim = math.pi - math.asin(ratio)
    dy_join = ry * math.cos(p_lim)

    pts = []
    n_fl = 18
    lip_end = dy_join - 0.22
    for i in range(n_fl):
        t = i / n_fl
        dy = -5.5 + (dy_join - (-5.5)) * t
        xh = x_thr if dy >= lip_end else (x_thr + (lip_end - dy) * 0.364)
        pts.append((cx - xh, cy + dy, z))

    n_arc = 72
    for i in range(n_arc + 1):
        psi = -p_lim + (2.0 * p_lim) * i / n_arc
        xb = rx * math.sin(psi)
        dy = ry * math.cos(psi)
        w_dy = (math.cos(0.5 * math.pi * dy / 0.85) ** 2) if abs(dy) < 0.85 else 0.0
        if abs(xb) > 0.20:
            xb = math.copysign(abs(xb) - cush_amp * w_dy * w_z, xb)
        pts.append((cx + xb, cy + dy, z))

    for i in range(1, n_fl + 1):
        t = i / n_fl
        dy = dy_join + (-5.5 - dy_join) * t
        xh = x_thr if dy >= lip_end else (x_thr + (lip_end - dy) * 0.364)
        pts.append((cx + xh, cy + dy, z))

    return pts

bmc = bmesh.new()
nz = 112
z_lo, z_hi = -4.5, 10.5
rings = [[bmc.verts.new(p) for p in loop_points_at_z(z_lo + (z_hi - z_lo) * iz / nz)] for iz in range(nz + 1)]
n_ring = len(rings[0])
for iz in range(nz):
    r0, r1 = rings[iz], rings[iz + 1]
    for k in range(n_ring):
        kn = (k + 1) % n_ring
        bmc.faces.new((r0[k], r0[kn], r1[kn], r1[k]))

bmc.faces.new(list(reversed(rings[0])))
bmc.faces.new(rings[-1])
bmesh.ops.triangulate(bmc, faces=bmc.faces[:])
bmesh.ops.recalc_face_normals(bmc, faces=bmc.faces[:])

c_mesh = bpy.data.meshes.new("PinchCutter")
bmc.to_mesh(c_mesh)
bmc.free()
cutter = bpy.data.objects.new("PinchCutter", c_mesh)
bpy.context.collection.objects.link(cutter)

mod = ghost.modifiers.new("CutPinch", "BOOLEAN")
mod.object = cutter
mod.operation = "DIFFERENCE"
mod.solver = "EXACT"
bpy.context.view_layer.objects.active = ghost
bpy.ops.object.modifier_apply(modifier="CutPinch")
bpy.data.objects.remove(cutter, do_unlink=True)

bm2 = bmesh.new()
bm2.from_mesh(ghost.data)
bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:])
non_m = [e for e in bm2.edges if not e.is_manifold]
assert len(non_m) == 0, f"Non-manifold edges in ghost_enlarged_hand: {{len(non_m)}}"
bm2.to_mesh(ghost.data)
bm2.free()

bpy.ops.object.select_all(action="DESELECT")
ghost.select_set(True)
bpy.context.view_layer.objects.active = ghost
bpy.ops.wm.stl_export(filepath={repr(out_ghost)}, export_selected_objects=True)
"""
    subprocess.run(
        ["blender", "--background", "--python-expr", blender_expr],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    print(f"  -> Saved {out_ghost} (100% watertight, active 3.60mm pinch bore + 6.0mm micro-grip cushions)")


def clean_stale_artifacts():
    """Removes buggy Iteration 2.0 ghost_relaxed_hand.stl and FreeCAD .FCBak files."""
    for fname in os.listdir(PROJECT_DIR):
        if fname.endswith(".FCBak") or fname == "ghost_relaxed_hand.stl":
            fpath = os.path.join(PROJECT_DIR, fname)
            os.remove(fpath)
            print(f"  -> Removed stale artifact: {fname}")


if __name__ == "__main__":
    os.makedirs(PROJECT_DIR, exist_ok=True)
    if "--only-ghost" not in sys.argv:
        bs_floor_curve = make_floor_bspline()
        build_option_1a_smooth(bs_floor_curve)
        build_option_1b_twisted(bs_floor_curve)
    build_ghost_enlarged_hand()
    clean_stale_artifacts()
    print("\n=== ALL ITERATION 3.3 DELIVERABLES BUILT SUCCESSFULLY ===")
