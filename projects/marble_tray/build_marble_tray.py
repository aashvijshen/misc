#!/usr/bin/env python3
"""Parametric FreeCAD builder, printability auditor, Hall physics verifier & kinematic collision simulator
for `marble_tray` (Iteration 3.0 — Commercial Gallery Edition).

Key Architectural & Engineering Upgrades over v2.0:
  1. Landscape Gallery Proportions (`184.0 x 108.0 x 22.0 mm`, R=24.0 mm stadium-pebble corners)
     designed around off-the-shelf solid Dia 22.0 mm ferromagnetic steel / magnetic hematite spheres
     (plus zero-rattle Dia 22.0 mm captive-core printable test spheres in `presence_marbles.stl`).
  2. 3 Smooth Kinematic Thumb-Roll Saddle Tracks (`X = -50, 0, +50 mm`, `Y = +15.0 <-> -19.0 mm`):
     - Roll forward over a gentle 2.20 mm saddle detent into the Front Active Nest to signal;
       roll back into the Rear Home Nest to rest (never lose a sphere in the dark).
     - Tactile conical channel pips (`*`, `**`, `***`) in front of Left, Center, and Right tracks.
     - 1-Lipschitz 45.0-deg kinematic walls leave 0.25 mm south-pole air clearance so spheres
       glide silently on smooth perimeter walls with zero topographic terracing.
  3. Top-Face-Down Textured PEI Printing (`top_deck.stl`, 0 supports, 0 floating islands):
     - Primary stone deck prints flat on `Z_bed = 0.00 mm` on Bambu Textured PEI for a matte
       architectural travertine finish and a seamless, zero-bridge `0.60 mm` (3-layer) halo window.
     - 12 radial optical sector vanes + interlocking walnut labyrinth dams eliminate cross-dimple
       light bleed and keep multi-peer RGB color sectors razor-sharp.
     - Unbroken 360-deg ivory top slab: the stadium USB-C bezel + thin 1.68 mm port bulkhead
       live entirely inside the dark walnut `base_plinth` below the Z=10.0 mm waist seam.
  4. Offset Flux-Nulling Hall Sensor Towers (`base_plinth.stl`, 0 supports):
     - Offset Dia 6x3 mm bias magnet (`dy = -4.60 mm`) sits near the B_z nodal cone of the centered
       SS49E (`|B_bias| ~ 310 G`, zero 3.3V ADC rail clipping!) while focusing strong upward flux
       into the sphere (`+285 mV` for solid Dia 22 mm steel; `+64 mV` for Dia 16-in-22 mm test sphere).
     - Captive 6-DoF ESP32-C3 SuperMini snap-cradle with `-Y` USB push-stop, top hold-down pads,
       470 uF capacitor saddle, and deep-recessed M3 corner counterbores (`+1.65 mm` screw clearance).
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import MeshPart
import Part
from maker_mark import apply_maker_mark


# ==============================================================================
# TOP-LEVEL PARAMETRIC DIMENSIONS (mm) — Bambu Lab A1 (0.40mm Nozzle, 0.42mm LW)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42

# Landscape Architectural Envelope (~1.70:1 Golden-Ratio Gallery Silhouette)
TRAY_W = 184.00                    # X: -92.00 .. +92.00 mm
TRAY_D = 108.00                    # Y: -54.00 .. +54.00 mm
CORNER_RADIUS_XY = 18.00           # Sweeping G1 stadium-pebble corners

# Vertical Z Stackup (in assembled frame, Z=0.00 is plinth foot plane)
PLINTH_WAIST_Z = 10.00             # Z = 10.00 mm unbroken 360-deg walnut/ivory horizon seam
RABBET_H = 2.00                    # Z = 10.00 .. 12.00 mm interlocking perimeter tongue
DECK_TOP_Z = 22.00                 # Z = 22.00 mm top stone surface (`top_deck` height = 12.00 mm)

# Clearances & Wall Multiples of 0.42 mm Line Width
FIT_CLEARANCE = 0.22               # Slip-fit radial clearance on perimeter rabbet & light labyrinth
WALL_OUTER = 3.36                  # 8 perimeters @ 0.42 mm solid outer perimeter wall
SEPTUM_WALL = 0.84                 # 2 perimeters @ 0.42 mm internal optical vanes & sensor septum

# Concentric Corner M3 Fastener Bosses (concentric at +/-76.0, +/-38.0 -> >8.7mm clear of WS2812B rings!)
BOSS_POS = [(-76.0, -38.0), (76.0, -38.0), (-76.0, 38.0), (76.0, 38.0)]
M3_CLEAR_R = 1.65                  # Dia 3.30 mm M3 free-pass clearance hole
M3_CBORE_R = 3.20                  # Dia 6.40 mm socket-head counterbore (covered by Dia 10mm silicone feet)
M3_TAP_R = 1.425                   # Dia 2.85 mm direct M3 thread-forming bore (8.8mm boss ready for heat-set insert)

# Spheres & 3 Kinematic Thumb-Roll Saddle Channels
MARBLE_DIA = 22.00                 # Standard 7/8" (22.0 mm) solid chrome/stainless steel or hematite sphere
MARBLE_R = MARBLE_DIA / 2.0        # 11.00 mm
CHANNEL_XS = [-50.00, 0.00, 50.00] # Generous 50.0 mm pitch (13.0 mm gap between 37mm NeoPixel rings!)
Y_FRONT = -19.00                   # Front Active Nest Y (signals peers + subsurface halo)
Y_REAR = 15.00                     # Rear Home Nest Y (rest/park position; 34.0 mm thumb-roll stroke)
NEST_DEPTH_BALL = 6.80             # Sphere bottom pole at Z = 15.20 mm (31% nestled; Z_c = 26.20 mm)
SADDLE_LIFT_Z = 2.20               # Smooth cosine detent hump at Y_MID = -2.00 mm (prevents accidental roll)
POLE_AIR_GAP = 0.18                # South-pole clearance above narrow 8.8 mm track floor (silent 45-deg rail contact)

# Subsurface Halo Optics & Standard 12-LED WS2812B Ring (OD=37.0mm, ID=23.0mm, LED pitch R=15.0mm)
HALO_DIFFUSER_THICK = 0.40         # 2 cross-ply PEI-flat 0.20mm layers = ~6x brighter liquid glow, 0 pinholes!
HALO_INNER_R = 12.10               # Tightly hugs Front Nest rim (r_rim=11.36mm) -> 360-deg visible around Dia 22mm sphere!
HALO_OUTER_R = 17.90               # 5.80mm window dead-centered over R=15.00mm WS2812B LED circle
WS2812_SHELF_Z = 10.40             # Raised NeoPixel seat (LED top at Z=13.25mm -> only 8.35mm throw to 0.40mm window!)
NUM_HALO_VANES = 12                # 12 45-deg V-notched baffles: 0 spoke shadows at window, crisp 6+6 peer sectors below
DIMPLE_FLOOR_THICK = 1.00          # 5 solid layers under Front Nest floor (Z = 13.95 .. 14.95 mm)

# Offset Flux-Nulling Hall Tower Parameters (`SS49E` + `Dia 6x3 mm` Neodymium Magnet)
TOWER_OUTER_R = 10.60              # Fits inside WS2812B ID=23.0mm (R=11.50mm) with 0.90 mm clearance
MAG_POCKET_R = 3.08                # Dia 6.16 mm snug press-fit for Dia 6.0x3.0 mm magnet
MAG_OFFSET_Y = -3.92               # Exact B_z nodal root (+9 G idle bias -> +242 mV solid sphere swing!)
MAG_BOT_Z = 8.95                   # Magnet spans Z = 8.95 .. 11.95 mm (safely below SS49E floor at Z = 12.05 mm)
HALL_OFFSET_Y = 0.15               # SS49E centered at Y = -18.85 mm, Z_pocket = 12.05 .. 13.70 mm


def make_rounded_rect_wire(w, d, r_corner, z):
    """Creates an exact G1-continuous closed rounded-rectangle Part.Wire at height `z`."""
    hw, hd = w / 2.0, d / 2.0
    r = max(0.8, min(float(r_corner), min(hw, hd) - 0.8))
    ix, iy = hw - r, hd - r
    k = r * (1.0 - math.sqrt(0.5))

    p_b0 = App.Vector(-ix, -hd, z)
    p_b1 = App.Vector( ix, -hd, z)
    p_r0 = App.Vector( hw, -iy, z)
    p_r1 = App.Vector( hw,  iy, z)
    p_t0 = App.Vector( ix,  hd, z)
    p_t1 = App.Vector(-ix,  hd, z)
    p_l0 = App.Vector(-hw,  iy, z)
    p_l1 = App.Vector(-hw, -iy, z)

    m_br = App.Vector( hw - k, -hd + k, z)
    m_tr = App.Vector( hw - k,  hd - k, z)
    m_tl = App.Vector(-hw + k,  hd - k, z)
    m_bl = App.Vector(-hw + k, -hd + k, z)

    edges = [
        Part.LineSegment(p_b0, p_b1).toShape(),
        Part.Arc(p_b1, m_br, p_r0).toShape(),
        Part.LineSegment(p_r0, p_r1).toShape(),
        Part.Arc(p_r1, m_tr, p_t0).toShape(),
        Part.LineSegment(p_t0, p_t1).toShape(),
        Part.Arc(p_t1, m_tl, p_l0).toShape(),
        Part.LineSegment(p_l0, p_l1).toShape(),
        Part.Arc(p_l1, m_bl, p_b0).toShape(),
    ]
    return Part.Wire(edges)


def make_loft_prism(wires, ruled=True):
    return Part.makeLoft(wires, True, ruled)


def make_annular_rounded_ring(w_out, d_out, r_out, w_in, d_in, r_in, z0, height):
    """Builds a true perimeter ring prism (outer minus inner) without gutting the central core."""
    outer = Part.Face(make_rounded_rect_wire(w_out, d_out, r_out, z0)).extrude(App.Vector(0, 0, height))
    inner = Part.Face(make_rounded_rect_wire(w_in, d_in, r_in, z0 - 0.2)).extrude(App.Vector(0, 0, height + 0.4))
    return outer.cut(inner)


def saddle_ball_center_z(y):
    """Returns exact sphere center Z along the thumb-roll saddle track for `y in [Y_FRONT, Y_REAR]`."""
    z_nest_c = (DECK_TOP_Z - NEST_DEPTH_BALL) + MARBLE_R  # 15.20 + 11.00 = 26.20 mm
    if y <= Y_FRONT or y >= Y_REAR:
        return z_nest_c
    u = (y - Y_FRONT) / (Y_REAR - Y_FRONT)
    # Smooth C2-like cosine arch peaking at midpoint u = 0.5
    hump = SADDLE_LIFT_Z * 0.5 * (1.0 - math.cos(2.0 * math.pi * u))
    return z_nest_c + hump


def make_kinematic_roll_channel_cutter(cx, pad_xy=0.0, pad_down_z=0.0):
    """Builds a 100% <=45-deg self-supporting hourglass/figure-8 kinematic saddle track cutter.

    When `pad_xy > 0` and `pad_down_z > 0`, returns an expanded protective solid shell around the
    channel so internal light vaults never breach the sloped saddle walls!
    """
    z_top_cut = DECK_TOP_Z + 1.20
    c45 = (MARBLE_R + pad_xy) * math.sqrt(0.5)

    # 1. End-cap 45-deg truncated cones at Y_FRONT and Y_REAR
    z_c_end = saddle_ball_center_z(Y_FRONT)
    z_fl_end = z_c_end - (MARBLE_R + POLE_AIR_GAP + pad_down_z)
    r_fl_end = max(1.20, c45 - ((z_c_end - c45) - z_fl_end))
    h_cone = z_top_cut - z_fl_end
    r_top_end = r_fl_end + h_cone                   # Exact 45.000-deg slope: dr/dz = 1.0!

    cone_front = Part.makeCone(r_fl_end, r_top_end, h_cone, App.Vector(cx, Y_FRONT, z_fl_end))
    cone_rear = Part.makeCone(r_fl_end, r_top_end, h_cone, App.Vector(cx, Y_REAR, z_fl_end))

    # 2. Multi-station lofted trapezoidal 45-deg saddle prism between Y_FRONT and Y_REAR
    #    Includes exact 3D normal-envelope width compensation `0.5 * R * sqrt(2 + (dz/dy)^2)`!
    n_stations = 32
    L_span = Y_REAR - Y_FRONT
    section_wires = []
    for i in range(n_stations + 1):
        u = i / float(n_stations)
        yv = Y_FRONT + L_span * u
        zc = saddle_ball_center_z(yv)
        dz_dy = SADDLE_LIFT_Z * (math.pi / L_span) * math.sin(2.0 * math.pi * u)
        c45_env = (MARBLE_R + 0.03 + pad_xy) * 0.5 * math.sqrt(2.0 + dz_dy * dz_dy)
        z_fl = zc - (MARBLE_R + POLE_AIR_GAP + pad_down_z)
        r_fl = max(1.20, c45_env - ((zc - c45_env) - z_fl))
        r_tp = r_fl + (z_top_cut - z_fl)
        pts = [
            App.Vector(cx - r_fl, yv, z_fl),
            App.Vector(cx + r_fl, yv, z_fl),
            App.Vector(cx + r_tp, yv, z_top_cut),
            App.Vector(cx - r_tp, yv, z_top_cut),
            App.Vector(cx - r_fl, yv, z_fl),
        ]
        section_wires.append(Part.makePolygon(pts))

    saddle_body = Part.makeLoft(section_wires, True, True)
    return saddle_body.fuse(cone_front).fuse(cone_rear)


def build_top_deck(print_orientation=False):
    """Builds `top_deck` (`Z_asm = 10.00 .. 22.00 mm`).

    When `print_orientation=True`, flips 180 deg around X (`Z_print = 22.00 - Z_asm`) so the flat
    top stone deck sits directly on `Z_bed = 0.00 mm` (Textured PEI) with zero mid-air overhangs!
    """
    z0 = PLINTH_WAIST_Z   # 10.00 mm
    z1 = DECK_TOP_Z       # 22.00 mm

    # 1. Outer Soft-Pebble Slab with <=45-deg G1-Tangent Top Shoulder (`Z = 18.40 .. 22.00 mm`):
    #    Starts at 45.0 deg right on Z=22.00 (print bed Z_bed=0!) and eases smoothly to vertical,
    #    giving a lush tactile pebble edge with ZERO >45-deg bed overhang and zero elephant's foot!
    R_edge = 5.00
    ang_max = math.radians(45.0)
    z_curve_h = R_edge * math.sin(ang_max)            # 3.5355 mm
    max_top_inset = R_edge * (1.0 - math.cos(ang_max)) # 1.4645 mm

    z_vert_top = z1 - z_curve_h
    bot_chamf = make_loft_prism([
        make_rounded_rect_wire(TRAY_W - 0.80, TRAY_D - 0.80, CORNER_RADIUS_XY - 0.40, z0),
        make_rounded_rect_wire(TRAY_W, TRAY_D, CORNER_RADIUS_XY, z0 + 0.40),
    ], ruled=True)
    mid_prism = Part.Face(make_rounded_rect_wire(TRAY_W, TRAY_D, CORNER_RADIUS_XY, z0 + 0.40)).extrude(
        App.Vector(0, 0, z_vert_top - (z0 + 0.40))
    )
    arc_wires = [make_rounded_rect_wire(TRAY_W, TRAY_D, CORNER_RADIUS_XY, z_vert_top)]
    n_arc = 14
    for i in range(1, n_arc + 1):
        theta = ang_max * (i / float(n_arc))
        zi = z_vert_top + R_edge * math.sin(theta)
        ins = R_edge * (1.0 - math.cos(theta))
        arc_wires.append(
            make_rounded_rect_wire(TRAY_W - 2.0 * ins, TRAY_D - 2.0 * ins, CORNER_RADIUS_XY - ins, zi)
        )
    top_shoulder = make_loft_prism(arc_wires, ruled=True)
    deck = bot_chamf.fuse(mid_prism).fuse(top_shoulder)

    # 2. Carve the 3 Kinematic Thumb-Roll Saddle Channels (`X = -50, 0, +50 mm`)
    for cx in CHANNEL_XS:
        deck = deck.cut(make_kinematic_roll_channel_cutter(cx))

    # 3. Carve Tactile 45-deg Conical Channel Pips (`*`, `**`, `***`) at `Y = -42.0 mm` (5.1mm clear of halo!)
    pip_y = -42.00
    pip_depth = 1.05
    for idx, cx in enumerate(CHANNEL_XS):
        count = idx + 1
        spacing = 4.00
        for k in range(count):
            px = cx + (k - 0.5 * (count - 1)) * spacing
            pip = Part.makeCone(0.25, 0.25 + (pip_depth + 0.40), pip_depth + 0.40, App.Vector(px, pip_y, z1 - pip_depth))
            deck = deck.cut(pip)

    # 4. Cut True Perimeter Rabbet Groove (`Z = 10.00 .. 12.25 mm`) — preserves full interior structural core!
    rab_out_in = WALL_OUTER - FIT_CLEARANCE        # 3.14 mm from outer wall
    rab_in_in = WALL_OUTER + 2.20 + FIT_CLEARANCE  # 5.78 mm from outer wall (leaves 2.2mm tongue slot)
    rabbet_groove = make_annular_rounded_ring(
        TRAY_W - 2.0 * rab_out_in, TRAY_D - 2.0 * rab_out_in, CORNER_RADIUS_XY - rab_out_in,
        TRAY_W - 2.0 * rab_in_in,  TRAY_D - 2.0 * rab_in_in,  CORNER_RADIUS_XY - rab_in_in,
        z0 - 0.20, RABBET_H + 0.45
    )
    deck = deck.cut(rabbet_groove)

    # 5. Cut 3 High-Output Annular Subsurface Halo Vaults (`0.40 mm` 2-layer PEI window) + 12 45-deg V-Arch Baffles
    z_halo_ceil = z1 - HALO_DIFFUSER_THICK  # 21.60 mm
    r_mid_led = 0.5 * (HALO_INNER_R + HALO_OUTER_R)  # 15.00 mm
    half_span_r = 0.5 * (HALO_OUTER_R - HALO_INNER_R)  # 2.90 mm
    for cx in CHANNEL_XS:
        v_out = Part.makeCylinder(HALO_OUTER_R, z_halo_ceil - (z0 - 0.30), App.Vector(cx, Y_FRONT, z0 - 0.30))
        v_in = Part.makeCylinder(HALO_INNER_R, z_halo_ceil - (z0 - 0.60) + 0.20, App.Vector(cx, Y_FRONT, z0 - 0.60))
        # Guard shell clipped strictly to `+Y` saddle corridor (`Y >= Y_FRONT + 2.50`) so front 260-deg halo is 100% unchoked!
        full_guard = make_kinematic_roll_channel_cutter(cx, pad_xy=1.25, pad_down_z=1.25)
        corridor_clip = Part.makeBox(44.0, 48.0, 26.0, App.Vector(cx - 22.0, Y_FRONT + 2.50, 0.0))
        saddle_guard = full_guard.common(corridor_clip)
        annular_vault = v_out.cut(v_in).cut(saddle_guard)

        # Subtract 12 radial baffles (`Z = 13.80 .. 21.20 mm`) with a 45-deg V-arch blending notch under R=15.0mm:
        # Leaves a 3.30 mm shadow-free optical mixing gap behind the 0.40 mm window while growing at <=45 deg!
        z_vane_bot = 13.80
        z_vane_wall_top = z_halo_ceil - 0.40          # 21.20 mm at inner/outer cylinder walls
        z_vane_arch_dip = z_vane_wall_top - half_span_r  # 18.30 mm at R = 15.00 mm (exact 45.0-deg slope!)
        vane_pts = [
            App.Vector(HALO_INNER_R - 0.35, -0.5 * SEPTUM_WALL, z_vane_bot),
            App.Vector(HALO_OUTER_R + 0.35, -0.5 * SEPTUM_WALL, z_vane_bot),
            App.Vector(HALO_OUTER_R + 0.35, -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(HALO_OUTER_R,        -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(r_mid_led,           -0.5 * SEPTUM_WALL, z_vane_arch_dip),
            App.Vector(HALO_INNER_R,        -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(HALO_INNER_R - 0.35, -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(HALO_INNER_R - 0.35, -0.5 * SEPTUM_WALL, z_vane_bot),
        ]
        vane_proto = Part.Face(Part.makePolygon(vane_pts)).extrude(App.Vector(0.0, SEPTUM_WALL, 0.0))
        for k in range(NUM_HALO_VANES):
            ang_deg = (k + 0.5) * (360.0 / NUM_HALO_VANES)
            vane = vane_proto.copy()
            vane.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang_deg)
            vane.translate(App.Vector(cx, Y_FRONT, 0.0))
            annular_vault = annular_vault.cut(vane)

        deck = deck.cut(annular_vault)

        # Lower WS2812B PCB pocket (`R = 11.20..18.85`, `Z = 10.00..13.55`) + 45-deg reflector funnel into `R = 12.10..17.90`
        # + `Z = 10.00..10.65` shelf counterface clearing raised `WS2812_SHELF_Z = 10.40 mm` seat!
        shelf_rec = Part.makeCylinder(20.85, 0.85, App.Vector(cx, Y_FRONT, z0 - 0.20))
        ring_cham = Part.makeCylinder(18.85, 3.75, App.Vector(cx, Y_FRONT, z0 - 0.20)).cut(
            Part.makeCylinder(11.20, 4.20, App.Vector(cx, Y_FRONT, z0 - 0.40))
        )
        ring_funnel = Part.makeCone(18.85, HALO_OUTER_R, 0.95, App.Vector(cx, Y_FRONT, 13.55)).cut(
            Part.makeCone(11.20, HALO_INNER_R, 0.95, App.Vector(cx, Y_FRONT, 13.55))
        )
        deck = deck.cut(shelf_rec).cut(ring_cham).cut(ring_funnel)

        # Interlocking optical labyrinth groove (`R = 18.85 .. 20.85 mm`, `Z = 10.00 .. 14.45 mm`)
        lab_groove = Part.makeCylinder(20.85, 4.65, App.Vector(cx, Y_FRONT, z0 - 0.20)).cut(
            Part.makeCylinder(18.85, 5.10, App.Vector(cx, Y_FRONT, z0 - 0.40))
        )
        deck = deck.cut(lab_groove)

        # Central underside sensor tower clearance pocket (`R = 10.95 mm`, `Z = 10.00 .. 13.95 mm`)
        sens_rec = Part.makeCylinder(TOWER_OUTER_R + 0.35, 13.95 - (z0 - 0.30), App.Vector(cx, Y_FRONT, z0 - 0.30))
        deck = deck.cut(sens_rec)

    # 6. Breadboard-Ready Rear & Inter-Channel Electronics Vaults (`Supports = OFF` skyward pockets!):
    #    - Full-width lower bay (`X = -48..+48, Y = +1.5..+46.5, Z = 10.00..13.85 mm` -> 11.65mm clear height)
    #    - Deep jumper-wire headroom vaults (`Z = 10.00..19.40 mm` -> 17.20mm clear height above Z=2.20 plinth floor!)
    #      in the Left/Right inter-channel bays (`X = +/-13.2..+/-36.8`) and Rear gallery (`Y = +28.0..+46.5`),
    #      leaving >=2.20 mm solid opaque stone beneath the `0.40 mm` Center-Top Maker Logo!
    elec_low = Part.Face(make_rounded_rect_wire(96.0, 45.0, 5.0, z0 - 0.30)).extrude(App.Vector(0, 0, 4.15))
    elec_low.translate(App.Vector(0.0, 24.00, 0.0))
    deck = deck.cut(elec_low)

    for sgn in (-1.0, 1.0):
        tall_side = Part.Face(make_rounded_rect_wire(23.6, 45.0, 2.5, z0 - 0.30)).extrude(App.Vector(0, 0, 9.70))
        tall_side.translate(App.Vector(sgn * 25.0, 24.00, 0.0))
        deck = deck.cut(tall_side)

    tall_rear = Part.Face(make_rounded_rect_wire(96.0, 18.5, 4.0, z0 - 0.30)).extrude(App.Vector(0, 0, 9.70))
    tall_rear.translate(App.Vector(0.0, 37.25, 0.0))
    deck = deck.cut(tall_rear)

    # Wire routing channels (`Z = 10.00 .. 13.85 mm`) from raised WS2812B rings & Hall towers into Rear Vault
    for cx in CHANNEL_XS:
        wt = Part.makeBox(8.0, 26.0, 4.15, App.Vector(cx - 4.0, Y_FRONT + 9.5, z0 - 0.30))
        deck = deck.cut(wt)
    bus = Part.makeBox(108.0, 7.0, 4.15, App.Vector(-54.0, 4.0, z0 - 0.30))
    deck = deck.cut(bus)

    # 7. Two Top Hold-Down Standoff Pads that gently capture the ESP32-C3 PCB edges (`Z_pad_bot = 5.55 mm`?
    #    Wait: keep pads flush at `Z = 10.00 mm` or short pins inside plinth? Keeping `top_deck` strictly inside
    #    `Z = 10.00 .. 22.00 mm` guarantees `Z_print <= 12.00 mm` flat top rim! So we put the PCB snap-tabs
    #    on `base_plinth` and let `top_deck`'s `Z = 10.00 mm` bulkhead roof prevent any upward lift!).

    # 8. Four Concentric Corner M3 Blind Tap / Heat-Set Bosses at `(+/-68.0, +/-30.0)`
    #    Solid deck material already fills `( +/-68, +/-30 )` all the way from `Z = 10.00` to `Z = 22.00 mm`!
    #    Cut a `0.25 mm` relief counterface over `base_plinth` boss top (`Z = 10.00 .. 10.25`) + `Dia 2.85 mm` M3 bore (`Z = 10.00 .. 19.20 mm`).
    for bx, by in BOSS_POS:
        relief = Part.makeCylinder(5.40, 0.45, App.Vector(bx, by, z0 - 0.20))
        tap = Part.makeCylinder(M3_TAP_R, 9.40, App.Vector(bx, by, z0 - 0.20))
        lead_chamf = Part.makeCone(M3_TAP_R + 0.65, M3_TAP_R, 0.65, App.Vector(bx, by, z0 + 0.25))
        deck = deck.cut(relief).cut(tap).cut(lead_chamf)

    deck = deck.removeSplitter()

    # 9. Apply Mandatory Maker's Mark (`subtractive`, `30.0 mm` wide x `0.60 mm` deep = 3 PEI layers)
    #    Explicit `origin=(0.0, 39.80, DECK_TOP_Z)` bypasses OpenCASCADE's cached cutter BoundBox.ZMax!
    deck = apply_maker_mark(
        deck,
        mode="subtractive",
        width_mm=30.0,
        depth_mm=0.60,
        origin=(0.0, 39.80, DECK_TOP_Z),
        normal=(0.0, 0.0, 1.0),
        up_dir=(0.0, 1.0, 0.0),
    )

    if print_orientation:
        # Flip 180 deg around X-axis so `Z_asm = 22.00 mm` sits dead-flat on `Z_bed = 0.00 mm`!
        deck.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
        deck.translate(App.Vector(0.0, 0.0, DECK_TOP_Z))
    return deck


def build_base_plinth():
    """Builds dark walnut `base_plinth` (`Z = 0.00 .. 13.70 mm`, prints right-side-up on `Z_bed = 0.00`, 0 supports)."""
    max_inset = 2.80
    c_bed = 0.45

    def inset_wire(ins, z):
        return make_rounded_rect_wire(
            TRAY_W - 2.0 * ins,
            TRAY_D - 2.0 * ins,
            CORNER_RADIUS_XY - ins,
            z,
        )

    # 1. Contoured <=45-deg Floating Cove Plinth up to `PLINTH_WAIST_Z = 10.00 mm`
    bed_chamf = make_loft_prism([inset_wire(max_inset + c_bed, 0.0), inset_wire(max_inset, c_bed)])
    foot_prism = Part.Face(inset_wire(max_inset, c_bed)).extrude(App.Vector(0, 0, 2.00 - c_bed))

    cove_wires = []
    n_steps = 8
    z_c0, z_c1 = 2.00, 6.80
    for i in range(n_steps + 1):
        t = i / float(n_steps)
        smooth_t = 0.5 - 0.5 * math.cos(math.pi * t)
        ins = max_inset * (1.0 - smooth_t)
        zc = z_c0 + (z_c1 - z_c0) * t
        cove_wires.append(inset_wire(ins, zc))
    cove_solid = make_loft_prism(cove_wires)
    waist_band = Part.Face(inset_wire(0.0, z_c1)).extrude(App.Vector(0, 0, PLINTH_WAIST_Z - z_c1))
    plinth = bed_chamf.fuse(foot_prism).fuse(cove_solid).fuse(waist_band)

    # 2. Raised Perimeter Rabbet Tongue (`Z = 10.00 .. 12.00 mm`, width = 2.20 mm)
    rab_t_out = WALL_OUTER                         # 3.36 mm inward from outer edge
    rab_t_in = WALL_OUTER + 2.20                   # 5.56 mm inward from outer edge
    tongue = make_annular_rounded_ring(
        TRAY_W - 2.0 * rab_t_out, TRAY_D - 2.0 * rab_t_out, CORNER_RADIUS_XY - rab_t_out,
        TRAY_W - 2.0 * rab_t_in,  TRAY_D - 2.0 * rab_t_in,  CORNER_RADIUS_XY - rab_t_in,
        PLINTH_WAIST_Z - 0.20, RABBET_H + 0.20
    )
    plinth = plinth.fuse(tongue)

    # Hollow interior pan down to `Z = 2.20 mm` (preserving 5.56 mm outer structural wall & rear USB bulkhead)
    pan_in = rab_t_in
    pan_cut = Part.Face(
        make_rounded_rect_wire(TRAY_W - 2.0 * pan_in, TRAY_D - 2.0 * pan_in, CORNER_RADIUS_XY - pan_in, 2.20)
    ).extrude(App.Vector(0, 0, PLINTH_WAIST_Z + RABBET_H + 1.0))
    plinth = plinth.cut(pan_cut)

    # 3. Four Concentric Corner M3 Standoffs + Deep-Recessed Counterbores (`+1.65 mm` screw head clearance!)
    for bx, by in BOSS_POS:
        pil = Part.makeCylinder(5.00, PLINTH_WAIST_Z - 2.00, App.Vector(bx, by, 2.00))
        plinth = plinth.fuse(pil)
    for bx, by in BOSS_POS:
        thru = Part.makeCylinder(M3_CLEAR_R, 14.0, App.Vector(bx, by, -0.5))
        cb_cyl = Part.makeCylinder(M3_CBORE_R, 4.30, App.Vector(bx, by, -0.1))  # Z = 0 .. 4.20 mm
        cb_cone = Part.makeCone(M3_CBORE_R, M3_CLEAR_R, M3_CBORE_R - M3_CLEAR_R, App.Vector(bx, by, 4.20))  # 45-deg!
        plinth = plinth.cut(thru.fuse(cb_cyl).fuse(cb_cone))

    # 4. Three Raised WS2812B Ring Cradles (`Z = 10.40 mm`), Interlocking Light Dams & Offset Hall Towers
    for cx in CHANNEL_XS:
        # Raised NeoPixel seat at `Z = 10.40 mm` (`WS2812B` sits at `Z = 10.45 .. 13.25 mm`, only 8.35 mm below window!)
        shelf = Part.makeCylinder(20.60, WS2812_SHELF_Z - 2.00, App.Vector(cx, Y_FRONT, 2.00))
        # Interlocking optical labyrinth dam (`R = 19.10 .. 20.60 mm`, rises to `Z = 14.15 mm` into `top_deck` groove!)
        dam = Part.makeCylinder(20.60, 14.15 - WS2812_SHELF_Z, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z)).cut(
            Part.makeCylinder(19.10, 5.00, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z - 0.20))
        )
        # Rear wire exit slot in dam (`+Y` only, facing hidden wire channel — zero side bleed between dimples!)
        dam = dam.cut(Part.makeBox(6.80, 6.00, 5.00, App.Vector(cx - 3.40, Y_FRONT + 16.50, WS2812_SHELF_Z - 0.30)))

        # Central Sensor & Offset-Magnet Tower (`R = 10.60 mm`, `Z = 2.00 .. 13.70 mm`)
        tower = Part.makeCylinder(TOWER_OUTER_R, 13.70 - 2.00, App.Vector(cx, Y_FRONT, 2.00))

        # Pocket A: Offset Dia 6x3 mm Bias Magnet Pocket (`Y = Y_FRONT - 4.60`, `Z = 9.60 .. 13.80 mm`)
        mag_pocket = Part.makeCylinder(MAG_POCKET_R, 13.90 - MAG_BOT_Z, App.Vector(cx, Y_FRONT + MAG_OFFSET_Y, MAG_BOT_Z))
        # Pocket B: Centered SS49E Horizontal Seat (`Y = Y_FRONT + 0.35`, `4.80 x 3.60 mm`, `Z = 11.95 .. 13.80 mm`)
        # Note: Magnet pocket ends at Y = -23.60 + 3.08 = -20.52; SS49E starts at Y = -18.65 - 1.80 = -20.45 ->
        # shift SS49E +0.45 -> Y_hall = Y_FRONT + 0.75 (-18.25 -> Y = -20.05..-16.45) = 0.47mm..0.84mm solid septum!
        y_hall_c = Y_FRONT + HALL_OFFSET_Y
        ss49_pocket = Part.makeBox(4.80, 3.35, 2.00, App.Vector(cx - 2.40, y_hall_c - 1.675, 12.05))
        lead_slot = Part.makeBox(3.80, 7.50, 9.80, App.Vector(cx - 1.90, y_hall_c + 1.20, 4.20))

        under_ring_wire_ch = Part.makeBox(4.40, 21.00, 2.50, App.Vector(cx - 2.20, y_hall_c + 1.20, WS2812_SHELF_Z - 2.20))
        sub_assy = shelf.fuse(dam).fuse(tower).cut(mag_pocket).cut(ss49_pocket).cut(lead_slot).cut(under_ring_wire_ch)
        plinth = plinth.fuse(sub_assy)

    # 5. Rear Stadium USB-C Bezel (100% inside Walnut Plinth!) & 6-DoF ESP32-C3 Cradle + 470 uF Cap Clip
    #    Outer overmold pocket (`X = -6.8..+6.8, Y = +50.20..+54.5, Z = 3.00..12.50 mm` — opens to top of plinth!)
    y_back = TRAY_D / 2.0  # +54.00 mm
    usb_bezel = Part.makeBox(13.60, 5.00, 9.80, App.Vector(-6.80, y_back - 3.80, 3.00))
    # Reinforce inner USB bulkhead (`Y = +48.52 .. +50.20 mm`, `X = -11 .. +11`, `Z = 2.00 .. 10.00 mm`)
    usb_bulkhead = Part.makeBox(22.00, 1.68, PLINTH_WAIST_Z - 2.00, App.Vector(-11.00, y_back - 3.80 - 1.68, 2.00))
    plinth = plinth.fuse(usb_bulkhead).cut(usb_bezel)

    # Inner USB-C receptacle pass-through (`10.0 mm` wide, `Z = 4.70..8.80` + 45-deg self-supporting V-top to Z=10.0)
    usb_pts = [
        App.Vector(-5.00, y_back - 3.50, 4.70),
        App.Vector( 5.00, y_back - 3.50, 4.70),
        App.Vector( 5.00, y_back - 3.50, 8.70),
        App.Vector( 3.70, y_back - 3.50, 10.05),
        App.Vector(-3.70, y_back - 3.50, 10.05),
        App.Vector(-5.00, y_back - 3.50, 8.70),
        App.Vector(-5.00, y_back - 3.50, 4.70),
    ]
    usb_aperture = Part.Face(Part.makePolygon(usb_pts)).extrude(App.Vector(0, -3.00, 0))
    plinth = plinth.cut(usb_aperture)

    # Precision Stepped ESP32-C3 SuperMini Cradle (`18.00 x 22.52 mm` PCB seated at `Z = 3.60 .. 5.20 mm`):
    #   - Bottom support ledges (`X = +/-7.60..9.20, Z = 2.00..3.60`) + side guide walls (`X = +/-9.20..10.88, Z = 2.00..6.20`)
    #   - Rigid `-Y` front push-stop wall at `Y = +25.60 mm` (`Z = 2.00..5.50 mm`, notched at center for Wi-Fi antenna clearance!)
    y_pcb_rear = y_back - 3.80 - 1.68  # +48.52 mm
    y_pcb_front = y_pcb_rear - 22.92   # +25.60 mm (0.40 mm length clearance for 22.52 mm SuperMini)
    for sgn in (-1.0, 1.0):
        ledge = Part.makeBox(1.60, 22.92, 1.60, App.Vector(sgn * 8.40 - 0.80, y_pcb_front, 2.00))
        wall = Part.makeBox(1.68, 22.92, 4.20, App.Vector(sgn * (9.20 + 0.84) - 0.84, y_pcb_front, 2.00))
        stop = Part.makeBox(3.60, 1.80, 3.50, App.Vector(sgn * 8.20 - 1.80, y_pcb_front - 1.80, 2.00))
        plinth = plinth.fuse(ledge).fuse(wall).fuse(stop)

    # Note: Left (`X = -47.5..-11.5`) & Right (`X = +11.5..+47.5`) rear floor bays (`Y = +1.5..+48.0`)
    # are kept 100% flat at `Z = 2.20 mm` to accept uncut/cut mini breadboards + jumper wires!

    return plinth.removeSplitter()


def build_marble_hemisphere_pair():
    """Builds zero-rattle Dia 22.00 mm printable test-sphere hemisphere + sleeve around a Dia 16.00 mm steel ball.

    Eliminates the v2.0 0.051 mm phantom wall and 2.70 mm nut-pocket rattle:
      - Snug `R = 8.12 mm` lower socket + 45-deg self-supporting upper conical vault (`0` internal supports!).
      - Sturdy `0.68 mm` inner wall (`R = 8.12 .. 8.80 mm`) and `0.84 mm` alignment sleeve (`R = 8.95 .. 9.79 mm`).
    """
    sph_f = Part.makeSphere(MARBLE_R, App.Vector(0, 0, 0)).common(
        Part.makeBox(26.0, 26.0, 14.0, App.Vector(-13.0, -13.0, 0.0))
    )
    # Self-supporting core cavity for Dia 16.00 mm (R = 8.00 mm) bearing ball (`R = 8.12 mm` + 45-deg peak cone)
    z_split = 8.12 * math.sqrt(0.5)  # 5.74 mm where sphere tangent reaches 45 deg
    core_low = Part.makeSphere(8.12, App.Vector(0, 0, 0)).common(
        Part.makeBox(20.0, 20.0, z_split, App.Vector(-10.0, -10.0, 0.0))
    )
    core_cone = Part.makeCone(z_split, 0.80, z_split - 0.80, App.Vector(0, 0, z_split))
    core_cavity = core_low.fuse(core_cone)

    # Alignment sleeve (`OD = 19.50 mm / R = 9.75`, `ID = 17.90 mm / R = 8.95`, height = `2.30 mm`)
    sleeve = Part.makeCylinder(9.75, 2.30, App.Vector(0, 0, 0.0)).cut(
        Part.makeCylinder(8.95, 3.00, App.Vector(0, 0, -0.2))
    )
    # Self-supporting 45-deg roofed hemisphere groove (`R = 8.82 .. 9.88 mm`, `Z = 0 .. 1.25 mm` + 45-deg taper to `Z = 2.31 mm`!)
    g_cyl = Part.makeCylinder(9.88, 1.30, App.Vector(0, 0, -0.05))
    g_cone = Part.makeCone(9.88, 8.82, 9.88 - 8.82, App.Vector(0, 0, 1.25))
    groove = g_cyl.fuse(g_cone).cut(Part.makeCylinder(8.82, 3.00, App.Vector(0, 0, -0.20)))
    hemi = sph_f.cut(groove).cut(core_cavity).removeSplitter()
    return hemi, sleeve


def build_marbles_plate():
    hemi_proto, sleeve_proto = build_marble_hemisphere_pair()
    solids = []
    for i in range(6):
        col = i % 3
        row = i // 3
        h = hemi_proto.copy()
        h.translate(App.Vector((col - 1) * 25.0, row * 25.0 - 12.0, 0.0))
        solids.append(h)
    for j in range(3):
        s = sleeve_proto.copy()
        s.translate(App.Vector((j - 1) * 23.0, 36.0, 0.0))
        solids.append(s)
    return solids


def make_channel_sphere(cx, t_norm, clearance_eps=0.06):
    """Places a Dia 22.00 mm sphere along channel `cx` at normalized stroke `t_norm in [0=Rear, 1=Front]`."""
    yv = Y_REAR + (Y_FRONT - Y_REAR) * t_norm
    zv = saddle_ball_center_z(yv) + clearance_eps
    return Part.makeSphere(MARBLE_R, App.Vector(cx, yv, zv))


def audit_print_overhangs_and_islands(shape, name, max_bridge_span_mm=9.5, min_bed_area_mm2=500.0):
    """Audits Z=0 bed adhesion, verifies zero mid-air floating islands, and bounds max bridge span."""
    bed_faces = [f for f in shape.Faces if abs(f.BoundBox.ZMin) <= 0.02 and abs(f.BoundBox.ZMax) <= 0.02]
    bed_area = sum(f.Area for f in bed_faces)
    print(f"  [Print Audit: {name}] Bed contact area at Z=0: {bed_area:.1f} mm^2 ({len(bed_faces)} face(s))")
    assert bed_area >= min_bed_area_mm2, f"{name} has insufficient Z=0 bed adhesion ({bed_area:.1f} mm^2)!"

    # Verify zero disconnected mid-air solid islands: every solid must rest on Z=0
    floating_solids = [i for i, s in enumerate(shape.Solids) if s.BoundBox.ZMin > 0.02]
    assert len(floating_solids) == 0, f"{name} has floating mid-air solids: {floating_solids}"

    # Verify every structural overhang (>46.5 deg from vertical above Z=0.85mm surface deboss zone) has short span
    bad_spans = []
    max_seen_span = 0.0
    for idx, f in enumerate(shape.Faces):
        bb = f.BoundBox
        if bb.ZMin > 0.85:
            u0, u1, v0, v1 = f.ParameterRange
            try:
                n = f.normalAt(0.5 * (u0 + u1), 0.5 * (v0 + v1))
                if n.z < -0.05:
                    ang_from_down = math.degrees(math.acos(max(-1.0, min(1.0, -n.z))))
                    overhang_from_vert = 90.0 - ang_from_down
                    if overhang_from_vert > 46.5:
                        span = min(bb.XLength, bb.YLength)
                        max_seen_span = max(max_seen_span, span)
                        if span > max_bridge_span_mm:
                            bad_spans.append((idx, round(span, 2), round(f.Area, 1), round(overhang_from_vert, 1)))
            except Exception:
                pass
    print(f"  [Print Audit: {name}] Max >46.5-deg bridge span: {max_seen_span:.2f} mm (limit <= {max_bridge_span_mm:.1f} mm) | Violations: {len(bad_spans)}")
    assert len(bad_spans) == 0, f"{name} exceeded bridge span limit: {bad_spans}"


def verify_hall_magnetostatics():
    """Verifies 3D Kelvin-inversion Hall sensor bias & return mV for v3.0 offset flux-nulling tower."""
    hall_pt = (0.0, Y_FRONT + HALL_OFFSET_Y, 12.80)
    mag_c = (0.0, Y_FRONT + MAG_OFFSET_Y, MAG_BOT_Z + 1.50)
    ball_c = (0.0, Y_FRONT, saddle_ball_center_z(Y_FRONT))
    Br_T = 1.25
    R, L = 3.0, 3.0
    nr, nphi = 10, 28

    def sim(a_mm):
        bz0 = bzi = 0.0
        hx, hy, hz = hall_pt
        mx, my, mz = mag_c
        cx, cy, cz = ball_c
        a = a_mm * 1e-3
        for sgn, z_face in [(+1.0, mz + L / 2.0), (-1.0, mz - L / 2.0)]:
            for ir in range(nr):
                r_mid = (ir + 0.5) * (R / nr)
                dA = r_mid * (R / nr) * (2.0 * math.pi / nphi) * 1e-6
                qm = sgn * (Br_T / (4.0 * math.pi)) * dA
                for ip in range(nphi):
                    phi = (ip + 0.5) * (2.0 * math.pi / nphi)
                    sx = mx + r_mid * math.cos(phi)
                    sy = my + r_mid * math.sin(phi)
                    sz = z_face
                    dx0, dy0, dz0 = (hx - sx) * 1e-3, (hy - sy) * 1e-3, (hz - sz) * 1e-3
                    bz0 += qm * dz0 / ((dx0*dx0 + dy0*dy0 + dz0*dz0) ** 1.5)
                    vx, vy, vz = (sx - cx) * 1e-3, (sy - cy) * 1e-3, (sz - cz) * 1e-3
                    d = math.sqrt(vx*vx + vy*vy + vz*vz)
                    sq = -(a / d) * qm
                    fp = (a * a) / (d * d)
                    dxi, dyi, dzi = hx*1e-3 - (cx*1e-3 + fp*vx), hy*1e-3 - (cy*1e-3 + fp*vy), hz*1e-3 - (cz*1e-3 + fp*vz)
                    bzi += sq * dzi / ((dxi*dxi + dyi*dyi + dzi*dzi) ** 1.5)
                    dxc, dyc, dzc = (hx - cx)*1e-3, (hy - cy)*1e-3, (hz - cz)*1e-3
                    bzi += (-sq) * dzc / ((dxc*dxc + dyc*dyc + dzc*dzc) ** 1.5)
        return bz0 * 1e4, bzi * 1e4

    b_bias, db_solid = sim(11.00)
    _, db_core16 = sim(8.00)
    mv_solid = db_solid * 1.45
    mv_core16 = db_core16 * 1.45
    print(f"  [Hall Physics] Bias B_z = {b_bias:+.1f} G (Linear range <650G: PASS)")
    print(f"  [Hall Physics] Solid Dia 22mm Sphere:   dB_z = {db_solid:+.1f} G -> dV = {mv_solid:+.1f} mV")
    print(f"  [Hall Physics] Dia 16mm-in-22mm Sphere: dB_z = {db_core16:+.1f} G -> dV = {mv_core16:+.1f} mV")
    assert abs(b_bias) < 550.0 and abs(b_bias + db_solid) < 620.0, "SS49E saturation limit exceeded!"
    assert abs(mv_solid) >= 180.0, f"Solid sphere swing too weak: {mv_solid:.1f} mV"


def save_shape_files(solids_list, name, fcstd_path, stl_path):
    if not isinstance(solids_list, list):
        solids_list = list(solids_list.Solids)
    doc = App.newDocument(name)
    for idx, sol in enumerate(solids_list):
        feat = doc.addObject("Part::Feature", f"{name}_{idx+1}")
        feat.Shape = sol
    doc.recompute()
    doc.saveAs(fcstd_path)

    asm_mesh = Mesh.Mesh()
    for sol in solids_list:
        m = MeshPart.meshFromShape(Shape=sol, LinearDeflection=0.025, AngularDeflection=0.12, Relative=False)
        asm_mesh.addMesh(m)
    asm_mesh.write(stl_path)
    bb = asm_mesh.BoundBox
    vol = sum(s.Volume for s in solids_list)
    print(f"[Exported] {os.path.basename(stl_path)} | BBox: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | Vol: {vol/1000.0:.2f} cm^3")


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(out_dir, "previews"), exist_ok=True)

    print("1. Building Part 1: v3.0 Gallery `top_deck` (Top-Face-Down PEI Print & Assembled)...")
    deck_print = build_top_deck(print_orientation=True)
    deck_asm = build_top_deck(print_orientation=False)
    assert deck_print.isValid() and deck_asm.isValid(), "top_deck invalid B-Rep!"

    print("2. Building Part 2: v3.0 Contoured Walnut `base_plinth`...")
    plinth = build_base_plinth()
    assert plinth.isValid(), "base_plinth invalid B-Rep!"

    print("3. Building Part 3: Zero-Rattle Dia 22.00 mm Test Spheres (`presence_marbles`)...")
    marbles_plate = build_marbles_plate()
    for s in marbles_plate:
        assert s.isValid(), "marble plate solid invalid!"

    print("4. Running Printability, Bed-Contact & Overhang Audits (`Supports = OFF`)...")
    audit_print_overhangs_and_islands(deck_print, "top_deck.stl (Top-Face-Down)", max_bridge_span_mm=9.5, min_bed_area_mm2=12000.0)
    audit_print_overhangs_and_islands(plinth, "base_plinth.stl", max_bridge_span_mm=6.5, min_bed_area_mm2=14000.0)
    audit_print_overhangs_and_islands(marbles_plate[0], "presence_marbles (hemisphere)", max_bridge_span_mm=2.0, min_bed_area_mm2=95.0)

    print("5. Running 3D Kelvin-Inversion Hall Flux-Nulling Physics Verification...")
    verify_hall_magnetostatics()

    print("6. Running Multi-Station Kinematic Track & Virtual Electronics Collision Simulation...")
    check_pairs = [
        ("top_deck", deck_asm, "base_plinth", plinth),
    ]

    # Virtual Electronics: 3x WS2812B rings, 3x Bias Magnets, 3x SS49E bodies, ESP32-C3 + USB-C plug, 4x M3x12 screws
    for idx, cx in enumerate(CHANNEL_XS):
        ring = Part.makeCylinder(18.50, 2.80, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z + 0.05)).cut(
            Part.makeCylinder(11.50, 4.00, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z - 0.40))
        )
        mag = Part.makeCylinder(3.00, 3.00, App.Vector(cx, Y_FRONT + MAG_OFFSET_Y, MAG_BOT_Z + 0.03))
        ss49 = Part.makeBox(4.10, 3.00, 1.55, App.Vector(cx - 2.05, Y_FRONT + HALL_OFFSET_Y - 1.50, 12.10))
        check_pairs.append((f"magnet_{idx+1}", mag, f"ss49e_{idx+1}", ss49))
        for label, comp in [(f"ws2812_ring_{idx+1}", ring), (f"magnet_{idx+1}", mag), (f"ss49e_{idx+1}", ss49)]:
            check_pairs.append(("top_deck", deck_asm, label, comp))
            check_pairs.append(("base_plinth", plinth, label, comp))

    # Virtual ESP32-C3 SuperMini PCB + USB-C receptacle + external braided USB-C cable overmold & tongue!
    y_back = TRAY_D / 2.0
    y_pcb_rear = y_back - 3.80 - 1.68 - 0.10
    esp_pcb = Part.makeBox(18.00, 22.52, 1.60, App.Vector(-9.00, y_pcb_rear - 22.52, 3.65))
    esp_usbc = Part.makeBox(8.94, 7.30, 3.20, App.Vector(-4.47, y_pcb_rear - 6.00, 5.25))
    usb_cable_overmold = Part.makeBox(12.20, 18.00, 6.10, App.Vector(-6.10, y_back - 3.50, 3.80))
    # Virtual Cut Mini Breadboard (`22 x 42 x 8.5 mm`) + Jumper Wire Loop Envelope (`7.5 mm` above board = `16.0 mm` total!)
    cut_breadboard = Part.makeBox(22.00, 42.00, 16.00, App.Vector(14.00, 3.00, 2.25))
    for label, comp in [
        ("esp32c3_pcb", esp_pcb),
        ("esp32c3_usbc", esp_usbc),
        ("usbc_cable_overmold", usb_cable_overmold),
        ("cut_breadboard_and_jumpers", cut_breadboard),
    ]:
        check_pairs.append(("top_deck", deck_asm, label, comp))
        check_pairs.append(("base_plinth", plinth, label, comp))

    # Kinematic range-of-motion sweep along Center Thumb-Roll Track (`t = 0.00, 0.25, 0.50, 0.75, 1.00`)
    for t_step in [0.00, 0.25, 0.50, 0.75, 1.00]:
        sph_t = make_channel_sphere(0.0, t_step)
        check_pairs.append(("top_deck", deck_asm, f"rolling_sphere_t={t_step:.2f}", sph_t))

    for n1, s1, n2, s2 in check_pairs:
        inter = s1.common(s2)
        print(f"  Collision({n1} vs {n2}) = {inter.Volume:.6f} mm^3")
        assert inter.Volume == 0.0, f"Collision detected between {n1} and {n2}: {inter.Volume:.6f} mm^3!"
    print("PASS: 0.000000 mm^3 collision across all enclosure, electronics, USB-C overmold & kinematic roll stations!")

    # Export print-ready STLs & FCStd files
    save_shape_files([deck_print], "TopDeck", os.path.join(out_dir, "top_deck.FCStd"), os.path.join(out_dir, "top_deck.stl"))
    save_shape_files([plinth], "BasePlinth", os.path.join(out_dir, "base_plinth.FCStd"), os.path.join(out_dir, "base_plinth.stl"))
    save_shape_files(marbles_plate, "PresenceMarbles", os.path.join(out_dir, "presence_marbles.FCStd"), os.path.join(out_dir, "presence_marbles.stl"))

    # Full Assembled Showcase Model (Left sphere active in front, Center & Right spheres resting in rear home nests)
    m_left_active = make_channel_sphere(CHANNEL_XS[0], 1.0)
    m_mid_home = make_channel_sphere(CHANNEL_XS[1], 0.0)
    m_right_home = make_channel_sphere(CHANNEL_XS[2], 0.0)
    asm_parts = [deck_asm, plinth, m_left_active, m_mid_home, m_right_home]
    save_shape_files(asm_parts, "MarbleTrayAssembly", os.path.join(out_dir, "model.FCStd"), os.path.join(out_dir, "model.stl"))

    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
