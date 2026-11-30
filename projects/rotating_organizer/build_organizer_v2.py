#!/usr/bin/env python3
"""Parametric FreeCAD builder for Rotating Organizer v2.1 (Botanical Edition — Max Real Estate & Lush Foliage).

Generates 5 support-free, click-detented, modular parts optimized for Bambu Lab A1:
  1. base.FCStd / base.stl       — Ø200mm 6-petal spoked wheel + R=27mm thrust rail + slim Ø22mm journal
  2. tray.FCStd / tray.stl       — Ø250mm max OD dish (2.6mm wall, Ø243mm ID) + 24-branch / 120-leaf garland
  3. pipe.FCStd / pipe.stl       — Sleek Ø24.4mm 16-flute reed stem + Ø64.8mm 8-petal calyx collar + click socket
  4. plug.FCStd / plug.stl       — Compact Ø36.0mm 8-petal rosette collar with 45° bayonet & click lock
  5. top_cap.FCStd / top_cap.stl — Compact Ø30.4mm 8-lobed lotus-bud finial cap for the uppermost spigot
"""

import math
import os
import sys
import time

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Part
import Mesh

OUTPUT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/rotating_organizer"


# ==============================================================================
# SHARED PARAMETRIC CONSTANTS (All dimensions in mm — Iteration v2.1)
# ==============================================================================
PARAMS = {
    # Tolerances (Bambu Lab A1, 0.4mm nozzle, 0.42mm line width)
    "radial_sliding_clearance": 0.20,   # Ø22.40mm tray bore on Ø22.00mm shaft
    "plug_bore_clearance": 0.22,        # Ø22.44mm plug bore on Ø22.00mm shaft
    "spigot_bore_clearance": 0.22,      # Ø18.04mm socket bore on Ø17.60mm spigot
    "axial_tray_clearance": 0.60,       # Vertical air gap between tray boss (14.50) and plug (15.10)

    # Slimmed Solid Journal & Plug Bayonet (shared by Base and Pipe)
    "shaft_r": 11.00,                   # Ø22.00mm solid main bearing journal (-8mm vs v2.0!)
    "shaft_h": 26.50,                   # Height from thrust rail peak to upper shoulder
    "plug_lug_r": 13.20,                # Ø26.40mm outer radius of plug-retaining lugs
    "plug_lug_w": 4.00,                 # Lug width along Y
    "thrust_rail_r": 27.00,             # Wide Ø54.0mm under-tray thrust race kept 100% intact for stability!

    # Slimmed Solid Spigot & Extension Bayonet (shared by Base top, Pipe top/bottom, and Top Cap)
    "spigot_r": 8.80,                   # Ø17.60mm solid coupling spigot
    "spigot_h": 9.80,                   # Sealed solid spigot height
    "spigot_lug_r": 10.75,              # Ø21.50mm outer radius of spigot lugs
    "spigot_lug_w": 3.60,               # Lug width along Y

    # Expanded Tray dimensions (250.00mm max OD envelope, groove-free 2.60mm hoop-stiff wall)
    "tray_outer_r": 124.10,             # Ø248.20mm base cylinder -> <= 250.00mm max OD with 0.88mm leaf relief!
    "tray_h": 50.00,                    # Full 50mm anti-fall rim height
    "tray_wall_t": 2.60,                # 6 perimeters @ 0.42mm -> Ø243.00mm usable inner diameter!
    "tray_floor_t": 3.20,               # 16 layers @ 0.20mm
    "tray_boss_r": 15.20,               # Compact Ø30.40mm central bearing hub (-9.6mm vs v2.0!)
    "tray_boss_h": 14.50,               # Anti-tilt central journal sleeve

    # Base dimensions
    "base_outer_r": 100.00,             # Ø200.00mm anti-tip outer wheel
    "base_ring_inner_r": 82.00,         # 18mm wide outer ring
    "base_hub_r": 34.00,                # Ø68.00mm inner hub
    "base_spoke_h": 8.00,               # Spokes 2.0mm below Z=10.0 thrust rail (zero tray rub!)
    "base_seat_z": 10.00,               # Z height where Tray 1 rests

    # Pipe dimensions (keeps exact 155.80mm vertical bottle clearance: 36.50 + 179.30 = 215.80mm Tray 2 Z!)
    "pipe_seat_z": 179.30,              # Z height on Pipe where Tray 2 rests
    "pipe_calyx_r": 32.00,              # Ø64.00mm nominal calyx support collar underneath Tray 2
}


# ==============================================================================
# HELPER GEOMETRY BUILDERS
# ==============================================================================
def revolve_rz_polygon(rz_points, angle_deg=360.0):
    """Revolves a closed 2D polygon in (R, Z) around the Z axis."""
    pts = [App.Vector(r, 0.0, z) for r, z in rz_points]
    if (pts[0] - pts[-1]).Length > 1e-6:
        pts.append(pts[0])
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    return face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), angle_deg)


def make_lobed_wire(z, base_r, amp_r, n_lobes, n_samples=160, phase_rad=0.0):
    """Creates a smooth closed periodic BSpline wire in XY at height z."""
    pts = []
    for i in range(n_samples):
        theta = 2.0 * math.pi * i / n_samples
        r = base_r + amp_r * math.cos(n_lobes * theta + phase_rad)
        pts.append(App.Vector(r * math.cos(theta), r * math.sin(theta), z))
    bs = Part.BSplineCurve()
    bs.interpolate(pts, PeriodicFlag=True)
    return Part.Wire([bs.toShape()])


def make_beveled_bayonet_lug_pair(inner_r, outer_r, lug_w, z_bot_cone, z_band_bot, z_band_top, z_top_flat):
    """Builds a pair of opposing (+/-X) cylindrically-trimmed bayonet lugs with 45° chamfers."""
    dr_top = z_top_flat - z_band_top
    rz = [
        (inner_r - 1.5, z_bot_cone),
        (inner_r, z_bot_cone),
        (outer_r, z_band_bot),
        (outer_r, z_band_top),
        (outer_r - dr_top, z_top_flat),
        (inner_r - 1.5, z_top_flat),
    ]
    ring = revolve_rz_polygon(rz, 360.0)
    slab = Part.makeBox(
        2.0 * (outer_r + 2.0),
        lug_w,
        (z_top_flat - z_bot_cone) + 2.0,
        App.Vector(-(outer_r + 2.0), -lug_w / 2.0, z_bot_cone - 1.0),
    )
    return ring.common(slab)


def build_plug_and_spigot_top(z_seat):
    """Builds the slimmed Ø22mm bearing journal + Plug lugs + sealed Ø17.6mm Spigot + Spigot lugs."""
    sr = PARAMS["shaft_r"]
    sh = PARAMS["shaft_h"]
    sp_r = PARAMS["spigot_r"]
    sp_h = PARAMS["spigot_h"]

    z_sh = z_seat + sh  # Upper shoulder Z
    z_top = z_sh + sp_h

    rz = [
        (0.0, z_seat - 1.5),
        (sr, z_seat - 1.5),
        (sr, z_sh - 0.5),
        (sr - 0.5, z_sh),
        (sp_r, z_sh),
        (sp_r, z_top - 0.7),
        (sp_r - 0.7, z_top),
        (0.0, z_top),
    ]
    post = revolve_rz_polygon(rz, 360.0)

    # 1. Plug-retaining lugs: ΔZ = 17.50 -> 19.70 (45° bottom), 19.70 -> 21.50 (band), 21.50 -> 22.80 (45° top)
    plug_lugs = make_beveled_bayonet_lug_pair(
        inner_r=sr,
        outer_r=PARAMS["plug_lug_r"],
        lug_w=PARAMS["plug_lug_w"],
        z_bot_cone=z_seat + 17.50,
        z_band_bot=z_seat + 19.70,
        z_band_top=z_seat + 21.50,
        z_top_flat=z_seat + 22.80,
    )

    # 2. Spigot coupling lugs: ΔZ_s = 2.80 -> 4.75 (45° bottom), 4.75 -> 7.10 (band), 7.10 -> 8.30 (45° top)
    spigot_lugs = make_beveled_bayonet_lug_pair(
        inner_r=sp_r,
        outer_r=PARAMS["spigot_lug_r"],
        lug_w=PARAMS["spigot_lug_w"],
        z_bot_cone=z_sh + 2.80,
        z_band_bot=z_sh + 4.75,
        z_band_top=z_sh + 7.10,
        z_top_flat=z_sh + 8.30,
    )

    return post.fuse(plug_lugs).fuse(spigot_lugs)


def make_female_spigot_socket_cutter():
    """Builds the 100% support-free internal female bayonet cutter (with click-detents) for Ø17.6mm spigot."""
    r_bore = PARAMS["spigot_r"] + PARAMS["spigot_bore_clearance"]  # 9.02 mm
    r_pkt = PARAMS["spigot_lug_r"] + 0.28                          # 11.03 mm
    entry_w = 4.15                                                 # 0.55mm clearance over 3.60mm lug

    # 1. Central bore with 0.6mm bottom lead-in chamfer and 45° conical closed ceiling (apex at Z = 19.22 mm)
    z_cyl_top = 10.20
    z_apex = z_cyl_top + r_bore  # 19.22 mm (exact 45° cone!)
    bore_rz = [
        (0.0, -0.5),
        (r_bore + 0.6, -0.5),
        (r_bore + 0.6, 0.0),
        (r_bore, 0.60),
        (r_bore, z_cyl_top),
        (0.0, z_apex),
    ]
    cutter = revolve_rz_polygon(bore_rz, 360.0)

    # 2. Vertical entry channels along local +/-Y with 45° self-supporting roof
    dr = r_pkt - r_bore  # 2.01 mm
    entry_rz = [
        (r_bore - 1.0, -0.5),
        (r_pkt, -0.5),
        (r_pkt, 7.45),
        (r_bore, 7.45 + dr),       # 9.46 mm (exact 45° roof!)
        (r_bore - 1.0, 7.45 + dr),
    ]
    entry_ring = revolve_rz_polygon(entry_rz, 360.0)
    entry_slab = Part.makeBox(
        entry_w,
        2.0 * (r_pkt + 2.0),
        11.0,
        App.Vector(-entry_w / 2.0, -(r_pkt + 2.0), -0.5),
    )
    entry_cut = entry_ring.common(entry_slab)
    cutter = cutter.fuse(entry_cut)

    # 3. Horizontal bayonet lock pockets (45° floor + 45° roof -> zero supports!)
    pkt_rz = [
        (r_bore - 1.0, 2.40),
        (r_bore, 2.40),
        (r_pkt, 2.40 + dr),        # 4.41 mm (0.34mm below lug's 4.75mm band bottom!)
        (r_pkt, 7.45),
        (r_bore, 7.45 + dr),       # 9.46 mm (exact 45° roof!)
        (r_bore - 1.0, 7.45 + dr),
    ]
    for base_ang in [88.0, 268.0]:
        arc_pkt = revolve_rz_polygon(pkt_rz, 45.0)
        arc_pkt.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), base_ang)
        cutter = cutter.fuse(arc_pkt)

    # 4. Positive Click-Detent Rib at local θ = 104.5° and 284.5°
    detent_r_bump = PARAMS["spigot_lug_r"] - 0.32  # 10.43 mm
    for det_ang in [104.5, 284.5]:
        rad = math.radians(det_ang)
        cyl_r = 0.95
        center_r = detent_r_bump + cyl_r
        det_cyl = Part.makeCylinder(
            cyl_r, 5.40,
            App.Vector(center_r * math.cos(rad), center_r * math.sin(rad), 3.50)
        )
        det_cyl = det_cyl.common(cutter)
        cutter = cutter.cut(det_cyl)

    return cutter


# ==============================================================================
# PART 1: FLOATING PETAL BASE
# ==============================================================================
def build_base():
    t0 = time.time()
    r_out = PARAMS["base_outer_r"]          # 100.0 mm
    r_ring_in = PARAMS["base_ring_inner_r"] # 82.0 mm
    r_hub = PARAMS["base_hub_r"]            # 34.0 mm
    h_spoke = PARAMS["base_spoke_h"]        # 8.0 mm
    z_seat = PARAMS["base_seat_z"]          # 10.0 mm
    r_rail = PARAMS["thrust_rail_r"]        # 27.0 mm

    outer_rz = [
        (r_ring_in + 0.5, 0.0),
        (r_out - 2.4, 0.0),
        (r_out, 2.4),
        (r_out, h_spoke - 0.8),
        (r_out - 0.8, h_spoke),
        (r_ring_in + 0.8, h_spoke),
        (r_ring_in, h_spoke - 0.8),
        (r_ring_in, 0.5),
    ]
    outer_ring = revolve_rz_polygon(outer_rz, 360.0)

    hub_rz = [
        (0.0, 0.0),
        (r_hub - 0.5, 0.0),
        (r_hub, 0.5),
        (r_hub, h_spoke - 0.8),
        (r_hub - 0.8, h_spoke),
        (r_rail + 1.6, h_spoke),
        (r_rail + 0.6, z_seat),
        (r_rail - 0.6, z_seat),
        (r_rail - 1.6, h_spoke + 0.5),
        (PARAMS["shaft_r"], h_spoke + 0.5),
        (PARAMS["shaft_r"], z_seat),
        (0.0, z_seat),
    ]
    hub = revolve_rz_polygon(hub_rz, 360.0)

    spoke_w = 16.0
    spoke_len = (r_ring_in + 4.0) - (r_hub - 4.0)
    spoke_pts = [
        (-spoke_w / 2.0 + 0.5, 0.0),
        (spoke_w / 2.0 - 0.5, 0.0),
        (spoke_w / 2.0, 0.5),
        (spoke_w / 2.0, h_spoke - 0.9),
        (spoke_w / 2.0 - 0.9, h_spoke),
        (-spoke_w / 2.0 + 0.9, h_spoke),
        (-spoke_w / 2.0, h_spoke - 0.9),
        (-spoke_w / 2.0, 0.5),
    ]
    spoke_wire = Part.makePolygon([App.Vector(r_hub - 4.0, y, z) for y, z in spoke_pts + [spoke_pts[0]]])
    spoke_proto = Part.Face(spoke_wire).extrude(App.Vector(spoke_len, 0, 0))

    wheel = outer_ring.fuse(hub)
    for k in range(6):
        sp = spoke_proto.copy()
        sp.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), k * 60.0)
        wheel = wheel.fuse(sp)

    r_foot = 0.5 * (r_ring_in + r_out - 2.4)
    for k in range(6):
        ang = math.radians(k * 60.0)
        foot_cut = Part.makeCylinder(
            7.0, 0.60,
            App.Vector(r_foot * math.cos(ang), r_foot * math.sin(ang), -0.20)
        )
        wheel = wheel.cut(foot_cut)

    post = build_plug_and_spigot_top(z_seat)
    base_solid = wheel.fuse(post).removeSplitter()

    print(f"[Base] Built in {time.time() - t0:.2f}s | Valid={base_solid.isValid()}, Solids={len(base_solid.Solids)}", flush=True)
    return base_solid


# ==============================================================================
# PART 2: EXPANDED Ø250mm LUSH MULTI-BRANCH BOTANICAL TRAY
# ==============================================================================
def make_faceted_midrib_leaf(s_base, z_base, length, half_w, angle_deg, r_wall=124.10, h_proud=0.88):
    """Creates a 100% manifold, <=42°-beveled two-facet botanical leaf with a central midrib vein."""
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    stations = [
        (-1.05, -0.35, -0.40, 0.28, 0.92),
        (0.15, h_proud * 0.52, h_proud * 0.24, max(0.34, half_w * 0.24), max(0.34, half_w * 0.24) + 1.05),
    ]
    for t in [0.14, 0.28, 0.44, 0.60, 0.76, 0.90]:
        u_val = t * length
        env = math.sin(math.pi * (t ** 0.86))
        hr = h_proud * (0.38 + 0.62 * (env ** 0.45))
        hv = hr - 0.38 * env
        wr = max(0.30, half_w * 0.68 * env)
        wb = wr + (hr + 0.50) * 1.10
        stations.append((u_val, hr, hv, wr, wb))
    stations.append((length + 1.00, -0.35, -0.40, 0.24, 0.88))

    wires = []
    for u_val, hr, hv, wr, wb in stations:
        sk = s_base + u_val * ca
        zk = z_base + u_val * sa
        th = sk / r_wall
        ct, st = math.cos(th), math.sin(th)
        er = App.Vector(ct, st, 0.0)
        es = App.Vector(-st, ct, 0.0)
        ez = App.Vector(0.0, 0.0, 1.0)
        ev = es * (-sa) + ez * ca
        origin = er * r_wall + ez * zk
        pts = [
            origin + ev * (-wb) + er * (-0.50),
            origin + ev * (-wr) + er * hr,
            origin + er * hv,
            origin + ev * (+wr) + er * hr,
            origin + ev * (+wb) + er * (-0.50),
        ]
        wires.append(Part.makePolygon(pts + [pts[0]]))

    return Part.makeLoft(wires, True, True)


def make_curved_offshoot_branch(p0_sz, p1_sz, p2_sz, r_wall=124.10, h_proud=0.56):
    """Lofts a graceful quadratic-Bézier curved secondary botanical branch twig on the cylinder wall.

    Every cross-section lies in an exact orthonormal plane (E_v, E_r) normal to the local Bézier tangent,
    with both root and tip diving smoothly inside r_wall at <=40° for 100% manifold, 0%-support relief.
    """
    n_pts = 11
    wires = []
    for i in range(n_pts + 1):
        # Extend t slightly beyond [0, 1] so buried end caps sit cleanly inside wall
        t = -0.07 + 1.14 * (i / n_pts)
        tc = max(0.0, min(1.0, t))
        om = 1.0 - tc
        sk = om * om * p0_sz[0] + 2.0 * om * tc * p1_sz[0] + tc * tc * p2_sz[0]
        zk = om * om * p0_sz[1] + 2.0 * om * tc * p1_sz[1] + tc * tc * p2_sz[1]
        ds = 2.0 * om * (p1_sz[0] - p0_sz[0]) + 2.0 * tc * (p2_sz[0] - p1_sz[0])
        dz = 2.0 * om * (p1_sz[1] - p0_sz[1]) + 2.0 * tc * (p2_sz[1] - p1_sz[1])
        dlen = math.hypot(ds, dz)
        ca, sa = ds / dlen, dz / dlen

        if i == 0:
            sk -= 0.95 * ca
            zk -= 0.95 * sa
            hr, wt, wb = -0.32, 0.25, 0.80
        elif i == n_pts:
            sk += 0.95 * ca
            zk += 0.95 * sa
            hr, wt, wb = -0.32, 0.22, 0.75
        else:
            # Gentle taper from thicker branch fork (tc=0) to delicate twig tip (tc=1)
            taper = 1.0 - 0.35 * tc
            hr = h_proud * (0.75 + 0.25 * math.sin(math.pi * tc)) * (0.85 + 0.15 * taper)
            wt = 0.36 * taper
            wb = wt + (hr + 0.45) * 1.12

        th = sk / r_wall
        ct, st = math.cos(th), math.sin(th)
        er = App.Vector(ct, st, 0.0)
        es = App.Vector(-st, ct, 0.0)
        ez = App.Vector(0.0, 0.0, 1.0)
        ev = es * (-sa) + ez * ca
        origin = er * r_wall + ez * zk
        pts = [
            origin + ev * (-wb) + er * (-0.45),
            origin + ev * (-wt) + er * hr,
            origin + ev * (+wt) + er * hr,
            origin + ev * (+wb) + er * (-0.45),
        ]
        wires.append(Part.makePolygon(pts + [pts[0]]))

    return Part.makeLoft(wires, True, True)


def make_beveled_berry(s_c, z_c, radius=1.65, r_wall=124.10, h_proud=0.68):
    """Creates an analytical <=42°-beveled botanical berry frustum on the cylinder wall."""
    th = s_c / r_wall
    er = App.Vector(math.cos(th), math.sin(th), 0.0)
    h_tot = h_proud + 0.50
    r_base = radius + h_tot * 0.95
    r_top = max(0.60, radius * 0.42)
    base_pt = er * (r_wall - 0.50) + App.Vector(0.0, 0.0, z_c)
    return Part.makeCone(r_base, r_top, h_tot, base_pt, er)


def build_continuous_vine_ring(r_wall=124.10, n_waves=12, z_mid=25.5, z_amp=5.8, h_proud=0.68):
    """Builds a continuous, closed 360° undulating S-curve primary vine branch."""
    r_embed = r_wall - 0.45
    r_peak = r_wall + h_proud
    halves = []
    for a_start, a_end in [(-3.0, 183.0), (177.0, 363.0)]:
        n_steps = 124
        wires = []
        for i in range(n_steps + 1):
            deg = a_start + (a_end - a_start) * i / n_steps
            theta = math.radians(deg)
            zc = z_mid + z_amp * math.sin(n_waves * theta)
            ct, st = math.cos(theta), math.sin(theta)
            pts = [
                App.Vector(r_embed * ct, r_embed * st, zc - 1.65),
                App.Vector(r_peak * ct, r_peak * st, zc - 0.46),
                App.Vector(r_peak * ct, r_peak * st, zc + 0.46),
                App.Vector(r_embed * ct, r_embed * st, zc + 1.65),
            ]
            wires.append(Part.makePolygon(pts + [pts[0]]))
        halves.append(Part.makeLoft(wires, True, True))
    return halves[0].fuse(halves[1])


def build_tray():
    t0 = time.time()
    r_out = PARAMS["tray_outer_r"]      # 124.10 mm -> <= 250.00 mm max OD with 0.88mm relief!
    h_tray = PARAMS["tray_h"]           # 50.00 mm
    t_wall = PARAMS["tray_wall_t"]      # 2.60 mm -> r_in = 121.50 mm (Ø243.00mm ID!)
    t_floor = PARAMS["tray_floor_t"]    # 3.20 mm
    r_in = r_out - t_wall               # 121.50 mm
    r_boss = PARAMS["tray_boss_r"]      # 15.20 mm (Ø30.40mm slim hub!)
    h_boss = PARAMS["tray_boss_h"]      # 14.50 mm
    r_bore = PARAMS["shaft_r"] + PARAMS["radial_sliding_clearance"]  # 11.20 mm

    lip_c_r = 0.5 * (r_out + r_in)      # 122.80 mm
    lip_rad = 0.5 * t_wall              # 1.30 mm

    # 1. Analytical revolved main dish
    rz = [
        (r_bore + 0.60, 0.00),
        (r_out - 2.80, 0.00),            # Wide flat bed contact out to R=121.30mm
        (r_out, 2.80),                   # 2.8mm x 45° bottom shadow/print chamfer
        # Lower ceramic framing bead (Z = 5.2 -> 7.0, 0.48mm proud, 45° slopes)
        (r_out, 5.20),
        (r_out + 0.48, 5.68),
        (r_out + 0.48, 6.52),
        (r_out, 7.00),
        # Lush botanical canvas band (Z = 7.00 -> 44.00)
        (r_out, 44.00),
        # Upper ceramic framing bead (Z = 44.0 -> 45.8, 0.48mm proud, 45° slopes)
        (r_out + 0.48, 44.48),
        (r_out + 0.48, 45.32),
        (r_out, 45.80),
        (r_out, h_tray - lip_rad),
    ]
    for k in range(1, 8):
        a = math.pi * k / 8.0
        rz.append((lip_c_r + lip_rad * math.cos(a), (h_tray - lip_rad) + lip_rad * math.sin(a)))
    rz.append((r_in, h_tray - lip_rad))

    # Compact 1.80mm inner corner fillet onto Z=3.20mm floor (maximizes flat bottle standing area!)
    fil_r = 1.80
    rz.append((r_in, t_floor + fil_r))
    for k in range(1, 6):
        a = 0.5 * math.pi * k / 6.0
        rz.append(((r_in - fil_r) + fil_r * math.cos(a), (t_floor + fil_r) - fil_r * math.sin(a)))
    rz.append((r_in - fil_r, t_floor))

    # 3 subtle concentric ceramic ripple rings across the expanded floor (R = 105, 76, 46 mm)
    for r_rip in [105.0, 76.0, 46.0]:
        rz.extend([
            (r_rip + 1.00, t_floor),
            (r_rip + 0.62, t_floor + 0.38),
            (r_rip - 0.62, t_floor + 0.38),
            (r_rip - 1.00, t_floor),
        ])

    # Compact 1.20mm fillet up the slim Ø30.40mm central bearing boss to Z=14.50mm
    boss_fil = 1.20
    rz.append((r_boss + boss_fil, t_floor))
    for k in range(1, 5):
        a = 0.5 * math.pi * k / 5.0
        rz.append(((r_boss + boss_fil) - boss_fil * math.sin(a), (t_floor + boss_fil) - boss_fil * math.cos(a)))
    rz.extend([
        (r_boss, t_floor + boss_fil),
        (r_boss, h_boss - 0.50),
        (r_boss - 0.50, h_boss),
        (r_bore + 0.50, h_boss),
        (r_bore, h_boss - 0.50),
        (r_bore, 0.60),
    ])

    dish = revolve_rz_polygon(rz, 360.0)

    # 2. Cut two opposing vertical keyhole slots along X-axis so Tray drops smoothly past Ø26.4mm lugs
    key_w = 4.80
    r_key = 13.75  # 0.55mm clearance over R=13.20mm lugs; leaves 1.45mm solid outer boss wall
    key_cyl = Part.makeCylinder(r_key, h_boss + 2.0, App.Vector(0, 0, -1.0))
    key_slab = Part.makeBox(2.0 * (r_key + 2.0), key_w, h_boss + 2.0, App.Vector(-(r_key + 2.0), -key_w / 2.0, -1.0))
    dish = dish.cut(key_cyl.common(key_slab))

    # 3. Sculpt the Lush Multi-Branch & 120-Leaf Botanical Garland around R = 124.10 mm!
    # Arc period P = 2 * pi * 124.10 / 12 = 64.9786 mm; glide-reflection half-period H = 32.4893 mm.
    P = 2.0 * math.pi * r_out / 12.0
    H = 0.5 * P

    vine_ring = build_continuous_vine_ring(r_wall=r_out, n_waves=12, z_mid=25.5, z_amp=5.8, h_proud=0.68)

    # A) Forked Curved Offshoot Branches (2 per wave = 24 secondary branches!)
    br_up = make_curved_offshoot_branch((2.0, 26.6), (11.2, 35.4), (22.0, 37.2), r_wall=r_out, h_proud=0.56)
    br_lo = make_curved_offshoot_branch((2.0 + H, 51.0 - 26.6), (11.2 + H, 51.0 - 35.4), (22.0 + H, 51.0 - 37.2), r_wall=r_out, h_proud=0.56)

    # B) Upper 3-Leaf Offshoot Sprig + Lower Glide-Reflected 3-Leaf Offshoot Sprig (6 sprig leaves/wave = 72!)
    u1 = make_faceted_midrib_leaf(s_base=9.2,  z_base=33.8, length=9.4,  half_w=2.35, angle_deg=54.0,  r_wall=r_out, h_proud=0.80)
    u2 = make_faceted_midrib_leaf(s_base=13.2, z_base=35.6, length=9.6,  half_w=2.40, angle_deg=-16.0, r_wall=r_out, h_proud=0.80)
    u3 = make_faceted_midrib_leaf(s_base=21.2, z_base=37.0, length=11.2, half_w=2.70, angle_deg=12.0,  r_wall=r_out, h_proud=0.84)

    l1 = make_faceted_midrib_leaf(s_base=9.2 + H,  z_base=51.0 - 33.8, length=9.4,  half_w=2.35, angle_deg=-54.0, r_wall=r_out, h_proud=0.80)
    l2 = make_faceted_midrib_leaf(s_base=13.2 + H, z_base=51.0 - 35.6, length=9.6,  half_w=2.40, angle_deg=16.0,  r_wall=r_out, h_proud=0.80)
    l3 = make_faceted_midrib_leaf(s_base=21.2 + H, z_base=51.0 - 37.0, length=11.2, half_w=2.70, angle_deg=-12.0, r_wall=r_out, h_proud=0.84)

    # C) 4 Main-Vine Hero & Mid Leaves per wave (= 48 main-vine leaves -> 120 sculpted midrib leaves total!)
    m1 = make_faceted_midrib_leaf(s_base=17.5,     z_base=31.2,        length=13.0, half_w=3.20, angle_deg=-34.0, r_wall=r_out, h_proud=0.86)
    m2 = make_faceted_midrib_leaf(s_base=17.5 + H, z_base=51.0 - 31.2, length=13.0, half_w=3.20, angle_deg=34.0,  r_wall=r_out, h_proud=0.86)
    m3 = make_faceted_midrib_leaf(s_base=29.2,     z_base=27.3,        length=11.0, half_w=2.75, angle_deg=28.0,  r_wall=r_out, h_proud=0.84)
    m4 = make_faceted_midrib_leaf(s_base=29.2 + H, z_base=51.0 - 27.3, length=11.0, half_w=2.75, angle_deg=-28.0, r_wall=r_out, h_proud=0.84)

    # D) 4 Botanical Berry Buds per wave (= 48 berries total!)
    b1 = make_beveled_berry(s_c=4.2,      z_c=34.8,        radius=1.60, r_wall=r_out, h_proud=0.66)
    b2 = make_beveled_berry(s_c=43.0,     z_c=28.8,        radius=1.50, r_wall=r_out, h_proud=0.64)
    b3 = make_beveled_berry(s_c=4.2 + H,  z_c=51.0 - 34.8, radius=1.60, r_wall=r_out, h_proud=0.66)
    b4 = make_beveled_berry(s_c=43.0 - H, z_c=51.0 - 28.8, radius=1.50, r_wall=r_out, h_proud=0.64)

    # Pre-fuse one 30° botanical cluster first so polar array is fast and clean!
    cluster_parts = [br_up, br_lo, u1, u2, u3, l1, l2, l3, m1, m2, m3, m4, b1, b2, b3, b4]
    one_cluster = cluster_parts[0].fuse(cluster_parts[1:])

    all_clusters = [one_cluster]
    for k in range(1, 12):
        c = one_cluster.copy()
        c.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), k * 30.0)
        all_clusters.append(c)

    tray_solid = dish.fuse([vine_ring] + all_clusters)

    print(f"[Tray] Built in {time.time() - t0:.2f}s | Valid={tray_solid.isValid()}, Solids={len(tray_solid.Solids)}", flush=True)
    return tray_solid


# ==============================================================================
# PART 3: SLEEK FLUTED STEM & PETAL-CALYX EXTENSION PIPE
# ==============================================================================
def build_pipe():
    t0 = time.time()
    z_seat = PARAMS["pipe_seat_z"]      # 179.30 mm
    r_rail = PARAMS["thrust_rail_r"]    # 27.00 mm

    # Z = 0.00 .. 9.50: Ø29.60mm solid-bottom root skirt (3.77mm wall around internal socket!)
    root_solid = Part.makeLoft([
        make_lobed_wire(0.00, 14.30, 0.00, 16),
        make_lobed_wire(0.50, 14.80, 0.00, 16),
        make_lobed_wire(9.50, 14.80, 0.00, 16),
    ], True, True)

    # Z = 9.50 .. 12.90: <=45° transition into sleek Ø24.40mm 16-flute reed column (R = 11.80 ± 0.40)
    stem_transition = Part.makeLoft([
        make_lobed_wire(9.50, 14.80, 0.00, 16),
        make_lobed_wire(12.90, 11.80, 0.40, 16),
    ], True, True)

    fluted_stem = Part.makeLoft([
        make_lobed_wire(12.90, 11.80, 0.40, 16),
        make_lobed_wire(156.50, 11.80, 0.40, 16),
    ], True, True)

    # Z = 156.50 .. 178.00: <=43.5° flare into Ø64.80mm 8-scalloped Petal-Calyx collar (kept wide under Tray 2!)
    calyx_flare = Part.makeLoft([
        make_lobed_wire(156.50, 11.80, 0.40, 16),
        make_lobed_wire(167.25, 21.50, 0.80, 8),
        make_lobed_wire(178.00, 31.20, 1.20, 8),
    ], True, True)

    calyx_rim = Part.makeLoft([
        make_lobed_wire(178.00, 31.20, 1.20, 8),
        make_lobed_wire(178.50, 31.20, 1.20, 8),
    ], True, True)

    rail_rz = [
        (0.0, 177.50),
        (r_rail + 1.4, 177.50),
        (r_rail + 1.4, 178.50),
        (r_rail + 0.6, z_seat),
        (r_rail - 0.6, z_seat),
        (r_rail - 1.4, 178.50),
        (0.0, 178.50),
    ]
    rail = revolve_rz_polygon(rail_rz, 360.0)

    upper_post = build_plug_and_spigot_top(z_seat)

    pipe_body = root_solid.fuse(stem_transition).fuse(fluted_stem).fuse(calyx_flare).fuse(calyx_rim).fuse(rail).fuse(upper_post)
    socket_cutter = make_female_spigot_socket_cutter()
    pipe_solid = pipe_body.cut(socket_cutter).removeSplitter()

    print(f"[Pipe] Built in {time.time() - t0:.2f}s | Valid={pipe_solid.isValid()}, Solids={len(pipe_solid.Solids)}", flush=True)
    return pipe_solid


# ==============================================================================
# PART 4: COMPACT Ø36.0mm 8-PETAL ROSETTE RETAINING PLUG
# ==============================================================================
def build_plug():
    t0 = time.time()
    h_plug = 8.80
    r_bore = PARAMS["shaft_r"] + PARAMS["plug_bore_clearance"]  # 11.22 mm
    r_pkt = PARAMS["plug_lug_r"] + 0.28                         # 13.48 mm
    entry_w = 4.50                                              # 0.50mm clearance over 4.00mm lug
    dr = r_pkt - r_bore                                         # 2.26 mm

    # Compact Ø36.00mm 8-petal rosette (R = 16.80 ± 1.20 -> max R = 18.00mm = Ø36.00mm!)
    p0 = Part.makeLoft([
        make_lobed_wire(0.00, 16.30, 1.15, 8),
        make_lobed_wire(0.50, 16.80, 1.20, 8),
        make_lobed_wire(6.80, 16.80, 1.20, 8),
        make_lobed_wire(h_plug, 14.90, 0.95, 8),
    ], True, True)

    bore_rz = [
        (0.0, -0.5),
        (r_bore + 0.5, -0.5),
        (r_bore + 0.5, 0.0),
        (r_bore, 0.50),
        (r_bore, h_plug - 0.45),
        (r_bore + 0.45, h_plug),
        (r_bore + 0.45, h_plug + 0.5),
        (0.0, h_plug + 0.5),
    ]
    cutter = revolve_rz_polygon(bore_rz, 360.0)

    entry_rz = [
        (r_bore - 1.0, -0.5),
        (r_pkt, -0.5),
        (r_pkt, 6.54),
        (r_bore, 6.54 + dr),       # 8.80 mm (exact 45° self-supporting roof!)
        (r_bore - 1.0, 6.54 + dr),
    ]
    entry_ring = revolve_rz_polygon(entry_rz, 360.0)
    entry_slab = Part.makeBox(
        entry_w,
        2.0 * (r_pkt + 2.0),
        11.0,
        App.Vector(-entry_w / 2.0, -(r_pkt + 2.0), -0.5),
    )
    cutter = cutter.fuse(entry_ring.common(entry_slab))

    pkt_rz = [
        (r_bore - 1.0, 2.00),
        (r_bore, 2.00),
        (r_pkt, 2.00 + dr),        # 4.26 mm (0.34mm below lug's 4.60mm band bottom!)
        (r_pkt, 6.54),
        (r_bore, 6.54 + dr),       # 8.80 mm (exact 45° roof!)
        (r_bore - 1.0, 6.54 + dr),
    ]
    for base_ang in [88.0, 268.0]:
        arc_pkt = revolve_rz_polygon(pkt_rz, 45.0)
        arc_pkt.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), base_ang)
        cutter = cutter.fuse(arc_pkt)

    detent_r_bump = PARAMS["plug_lug_r"] - 0.32  # 12.88 mm
    for det_ang in [104.5, 284.5]:
        rad = math.radians(det_ang)
        cyl_r = 1.00
        center_r = detent_r_bump + cyl_r
        det_cyl = Part.makeCylinder(
            cyl_r, 5.00,
            App.Vector(center_r * math.cos(rad), center_r * math.sin(rad), 3.00)
        )
        det_cyl = det_cyl.common(cutter)
        cutter = cutter.cut(det_cyl)

    plug_solid = p0.cut(cutter)

    v_groove = revolve_rz_polygon([
        (13.20, h_plug + 0.2),
        (14.00, h_plug + 0.2),
        (13.60, h_plug - 0.38),
    ], 360.0)
    plug_solid = plug_solid.cut(v_groove).removeSplitter()

    print(f"[Plug] Built in {time.time() - t0:.2f}s | Valid={plug_solid.isValid()}, Solids={len(plug_solid.Solids)}", flush=True)
    return plug_solid


# ==============================================================================
# PART 5: COMPACT Ø30.4mm LOTUS / LEAF-BUD FINIAL TOP CAP
# ==============================================================================
def build_top_cap():
    t0 = time.time()
    # Sculpted 8-lobed closed lotus bud (Z = 0.00 .. 23.50 mm, OD = 30.4mm, all overhangs <= 42°!)
    # Internal socket ceiling apex is at Z = 19.22 mm -> leaves 4.28mm solid bud crown!
    bud_profiles = [
        make_lobed_wire(0.00, 13.50, 0.40, 8),   # 0.5mm bottom bed chamfer
        make_lobed_wire(0.50, 14.00, 0.45, 8),   # Ø28.9mm base matching Pipe skirt & fitting inside Plug
        make_lobed_wire(6.20, 14.35, 0.85, 8),   # Ø30.4mm pinch waist
        make_lobed_wire(12.20, 11.40, 0.72, 8),  # Graceful inward bud taper (<= 30°)
        make_lobed_wire(17.80, 7.00, 0.48, 8),   # Upper petal convergence (<= 40°)
        make_lobed_wire(21.80, 3.60, 0.22, 8),   # Crown shoulder (<= 42°)
        make_lobed_wire(23.50, 2.10, 0.04, 8),   # Soft bud finial tip
    ]
    bud = Part.makeLoft(bud_profiles, True, False)

    socket_cutter = make_female_spigot_socket_cutter()
    cap_solid = bud.cut(socket_cutter).removeSplitter()

    print(f"[TopCap] Built in {time.time() - t0:.2f}s | Valid={cap_solid.isValid()}, Solids={len(cap_solid.Solids)}", flush=True)
    return cap_solid


# ==============================================================================
# EXPORT & AUDIT PIPELINE
# ==============================================================================
def save_part(name, shape, deflection=0.04):
    assert shape.isValid(), f"CRITICAL: {name} B-Rep is invalid!"
    assert len(shape.Solids) == 1, f"CRITICAL: {name} has {len(shape.Solids)} solids (expected 1)!"

    fcstd_path = os.path.join(OUTPUT_DIR, f"{name}.FCStd")
    stl_path = os.path.join(OUTPUT_DIR, f"{name}.stl")

    doc = App.newDocument(name)
    feat = doc.addObject("Part::Feature", name.capitalize())
    feat.Shape = shape
    doc.recompute()
    doc.saveAs(fcstd_path)
    App.closeDocument(doc.Name)

    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    assert mesh.isSolid(), f"CRITICAL: {name} STL mesh is NOT watertight/solid!"
    mesh.write(stl_path)

    verts = shape.tessellate(0.05)[0]
    dx = max(v.x for v in verts) - min(v.x for v in verts)
    dy = max(v.y for v in verts) - min(v.y for v in verts)
    dz = max(v.z for v in verts) - min(v.z for v in verts)
    assert dx <= 256.0 and dy <= 256.0 and dz <= 256.0, f"{name} exceeds Bambu A1 256mm build volume!"
    if name == "tray":
        assert dx <= 250.15 and dy <= 250.15, f"Tray OD ({dx:.2f}, {dy:.2f}) exceeds 250mm target!"
    print(f"  -> Saved {name}.FCStd & {name}.stl | Watertight=True | Dim={dx:.2f} x {dy:.2f} x {dz:.2f} mm | Vol={shape.Volume/1000:.2f} cm³", flush=True)


def export_assembled_model(shapes_by_name):
    """Exports the full 2-layer assembled organizer as model.FCStd and model.stl."""
    def placed(sh, z=0.0, rot_z=0.0):
        c = sh.copy()
        if abs(rot_z) > 1e-6:
            c.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), rot_z)
        if abs(z) > 1e-6:
            c.translate(App.Vector(0, 0, z))
        return c

    assembly_spec = [
        ("Base",    shapes_by_name["base"],    0.00,   0.0,   0.04),
        ("Tray_1",  shapes_by_name["tray"],    10.00,  12.0,  0.04),
        ("Plug_1",  shapes_by_name["plug"],    25.10,  60.0,  0.03),
        ("Pipe",    shapes_by_name["pipe"],    36.50,  60.0,  0.04),
        ("Tray_2",  shapes_by_name["tray"],    215.80, 27.0,  0.04),
        ("Plug_2",  shapes_by_name["plug"],    230.90, 120.0, 0.03),
        ("Top_Cap", shapes_by_name["top_cap"], 242.30, 120.0, 0.03),
    ]

    doc = App.newDocument("model")
    combined_mesh = Mesh.Mesh()
    for obj_name, proto_shape, z_pos, rot_deg, defl in assembly_spec:
        psh = placed(proto_shape, z=z_pos, rot_z=rot_deg)
        feat = doc.addObject("Part::Feature", obj_name)
        feat.Shape = psh
        m = Mesh.Mesh()
        m.addFacets(psh.tessellate(defl))
        combined_mesh.addMesh(m)

    doc.recompute()
    fcstd_path = os.path.join(OUTPUT_DIR, "model.FCStd")
    stl_path = os.path.join(OUTPUT_DIR, "model.stl")
    doc.saveAs(fcstd_path)
    App.closeDocument(doc.Name)
    combined_mesh.write(stl_path)
    print(f"  -> Saved assembled model.FCStd & model.stl (7 components, {combined_mesh.CountFacets} facets)", flush=True)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, "previews"), exist_ok=True)

    parts = [
        ("base", build_base, 0.04),
        ("plug", build_plug, 0.03),
        ("top_cap", build_top_cap, 0.03),
        ("pipe", build_pipe, 0.04),
        ("tray", build_tray, 0.04),
    ]
    built = {}
    for name, builder, defl in parts:
        sh = builder()
        save_part(name, sh, deflection=defl)
        built[name] = sh

    export_assembled_model(built)

    # Clean up any .FCBak files automatically
    for fn in os.listdir(OUTPUT_DIR):
        if fn.endswith(".FCBak"):
            os.remove(os.path.join(OUTPUT_DIR, fn))

    print("\nALL 5 v2.1 PARTS + ASSEMBLED MODEL GENERATED & VERIFIED WATERTIGHT!", flush=True)


if __name__ == "__main__":
    main()
