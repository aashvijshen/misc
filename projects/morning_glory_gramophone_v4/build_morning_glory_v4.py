#!/usr/bin/env python3
"""Morning-Glory Gramophone v4 — exposed acacia plinth + gold miniature tonearm (Ideator-05).

Headless Blender 5.0.1 generator + Exact Boolean verifier.
Lineage: MCTS 26 -> 69 -> 97 (v3) -> 99 (v3.1) -> v4. Earlier versions stay untouched in their folders.

What v4 changes, acting on Critic-02's teardown (Forum 522efdd5, posts 8cd8e8ba / ebffcd0b):
  * "Ivory double-decker box burying the acacia": the base ring and corner bolts are gone. A round,
    48-flute cream drum (Ø93.6 mm) now sits ON the uncut Ø100 x 10 mm acacia coaster, so the whole wood
    edge reads as a plinth. A thin adhesive gel/transfer-tape ring holds it (zero woodworking).
  * "Missing miniature tonearm": a single support-free gold part, printed upside-down, with a pivot peg
    in the deck and a headshell + stylus hovering 0.6 mm above the record (swing it aside to wind).
  * "Tilted horn cantilever": a slimmer neck tilted to 36 deg, and the bloom socket engagement
    deepened from 10 to 15 mm.
  * Fewer parts and no bolts: five prints (drum, neck, bloom, record, tonearm).

What v4.2 changes (Critic-01 fe041be7, Critic-03 eff9c991 / 1a30723b):
  * VHB stack-up designed in: 0.90 mm bond line (1.0 mm VHB 4910, ~10 % roll-down compression) under BOTH the
    drum's new printed foot land (43-deg internal cone, R 42.5 -> 46.1) and the movement bedplate. The pads are a
    0.05 mm line-on-line backup stop; arbor height relative to deck / platter / tonearm is unchanged.
  * Record bore: three crush ribs crest at r 1.44 on the Ø3.00 shaft (0.06 mm radial interference each); the
    audit reports it as an intentional PRESS-FIT with a bounded interference volume.
  * Bloom: tanh-bounded pleats with a normal-compensated wall (no 0.14 mm crease), and a square seat bead at the
    mouth (vertical outer face, >= 2.6 mm normal wall, ~1,000 mm2 on the PEI).
  * Neck: outer wall swells to a flush R 12.2 collar = bloom socket OD, so the joint is a single seam line.
  * Tonearm: sculpted tapered cartridge (0.8 mm vertical band at the bed), needle cone and finger-lift tab.

Exports (slice-ready, support-free):
  cabinet_drum.stl, swan_neck.stl, morning_glory_bloom.stl, record_platter.stl, tonearm.stl,
  model.stl, model.blend
"""

import importlib.util
import math
import os

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
V2_PATH = os.path.abspath(os.path.join(HERE, "..", "acacia_vinyl_gramophone", "build_gramophone.py"))
# Exports go to MG_OUT_DIR when set (the verifier rebuilds into scratch and compares STL hashes, so the deliverable
# STLs keep their timestamps); default is the project folder.
OUT = os.environ.get("MG_OUT_DIR", HERE)
_spec = importlib.util.spec_from_file_location("gramophone_v2_helpers", V2_PATH)
bg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bg)

# Plinth + movement (centred on the origin).
# v4.2 bond-line stack-up (Critic-01 fe041be7): the 1.0 mm 3M VHB 4910 is designed in, not assumed away.
# Both the drum foot land and the movement bedplate sit on a 0.90 mm bond line (1.00 mm tape compressed ~10 %
# by the 15 psi roll-down), so the drum and the movement rise together and the arbor height relative to the
# deck, platter and tonearm is unchanged. The coaster top is therefore 0.90 mm below both printed seats.
COASTER_R_MAX = 50.45
COASTER_TOP = 9.10
COASTER_BOT = COASTER_TOP - 10.00           # -0.90 (uncut 10 mm acacia coaster)
VHB_BOND = 0.90
MOV_BASE = COASTER_TOP + VHB_BOND           # 10.00: movement bedplate underside (on two 20 x 20 mm VHB squares)
CAB_BOT = COASTER_TOP + VHB_BOND            # 10.00: drum foot land (on a die-cut VHB ring, OD 92 / ID 85.2)
PAD_BOT = MOV_BASE + 3.00 + 0.05            # 13.05: line-on-line backup stop over the 3.0 mm zinc flange
FOOT_IN_R = 42.50                           # printed foot land R 42.5 -> 46.1 (clears the bedplate corner R 41.4)
FOOT_BAND_H = 1.20                          # vertical inner band at the land edge (90-deg corner)
FOOT_CONE_DZ = 2.25                         # then a 43-deg internal cone up to the 44.6 cavity wall
DECK_BOT = 31.80                            # v4.1: 4.0 -> 3.2 mm deck (Critic-01 target < 4.5 h)
DECK_TOP = 35.00
CAB_R = 46.80
CAB_CAV_R = 44.60                           # v4.1: 2.8 -> 2.2 mm wall (1.6 mm at flute roots)
MX, MY = -6.0, -6.0
MOV_TOP = MOV_BASE + 20.5                   # 30.50

ARBOR = (-17.0, -6.0)                       # 10 mm inboard of the body's left end, on its centreline
SHAFT_R = 1.50
BORE_R = 1.62                               # v4.2: bore between ribs (0.12 mm radial clearance)
BORE_RIB_R = 1.44                           # v4.2: crush-rib crest -> 0.06 mm radial interference on the Ø3.00 shaft
SHAFT_TOP = 38.40
HUB_R = 5.20
HUB_CLEAR_R = 5.60
HUB_BOT = 31.30
DISC_R = 24.00
DISC_BOT = 36.80
DISC_TOP = 40.40
BORE_TOP = 38.60

THROAT = (17.0, 27.0)
THROAT_IN_R = 6.50
SEAT_R = 8.75
BOSS_R = 11.25
BOSS_BOT = 17.50
CSINK_TOP_R = 11.35
CSINK_DZ = 3.10

NECK_TILT = math.radians(36.0)
BEND_R = 42.0
NECK_RISE_TOP = 48.0

BLOOM_SOCKET_IN_R = 10.85                   # slips over the 10.60 mm neck spigot (0.25 radial)
BLOOM_SOCKET_LEN = 15.0
BLOOM_FLARE_LEN = 108.0
BLOOM_MOUTH_IN_R = 51.0                     # v4.1: 54 -> 51 mm (outer Ø ~114 mm, still 4/plate)
BLOOM_WALL = 1.35                           # v4.1: 1.5 -> 1.35 mm (wall p05 must stay >= 1.2 mm)
PANELS = 8
PANEL_AMP = 0.055
K_FLARE = math.log(BLOOM_MOUTH_IN_R / BLOOM_SOCKET_IN_R) / BLOOM_FLARE_LEN
L_BLOOM = BLOOM_SOCKET_LEN + BLOOM_FLARE_LEN
BLOOM_SOCKET_OUT_R = BLOOM_SOCKET_IN_R + BLOOM_WALL * math.sqrt(1.0 + (K_FLARE * BLOOM_SOCKET_IN_R) ** 2)
BEAD_WALL = 2.90                            # v4.2: square bottom seat bead, normal wall at the bed (Critic-03: >= 1.8)
BEAD_H = 1.80                               # vertical (90-deg) outer face height at the bed
BEAD_SHOULDER_H = 2.20                      # smoothstep shoulder blending the bead into the 1.35 mm flare wall
NECK_COLLAR_R = 12.20                       # v4.2: neck collar flush with the bloom socket (one seam, no double step)
RIB_DEPTH_LARGE = 0.30                      # v4.2: crush ribs in the bloom socket and the deck neck seat; the
                                            # 0.25 mm slip clearance becomes 0.05 mm of radial interference at
                                            # each crest, so lifting the gramophone by the horn keeps it together


def crush_rib(th):
    """Three narrow crush ribs (1 at each crest, ~1.8 mm wide at half height on a 10 mm bore)."""
    return max(0.0, math.cos(3.0 * th)) ** 20


# Ipomoea Edition (v4.3): a 5-star morning-glory corolla on the same socket, plus a clip-on heart leaf.
IPO_PANELS = 5                              # real Ipomoea corollas carry 5 midpetaline star bands
IPO_AMP = 0.075                             # star-rib amplitude at the mouth (fraction of radius)
IPO_LIMB = 0.04                             # extra opening of the limb over the last IPO_LIMB_LEN mm
IPO_LIMB_LEN = 30.0                         # keeps the steepest meridional slope under 45 deg (support-free)
LEAF_Z0 = 41.0                              # clip ring bottom on the vertical neck section (R 8.5, z 39.9-48.0)
LEAF_RING_H = 4.0
LEAF_RING_IN_R = 8.40                       # 0.10 mm radial grip on the 8.50 mm neck
LEAF_RING_WALL = 1.60
LEAF_OPEN_DEG = 120.0                       # 240-deg wrap: retains, and opens with ~1 % strain to snap on
LEAF_T = 1.80                               # leaf blade thickness (veins engraved 0.4 mm, 1.4 mm left under them)
LEAF_DIR_DEG = 15.0                         # leaf points outward (+x, 15 deg toward +y), away from record and arm
PETIOLE_LEN = 7.0
PETIOLE_W = 2.6
CW_DIST = 7.5                               # v4.3 counterweight stub: ball centre 7.5 mm behind the pivot axis
CW_BALL_R = 3.175                           # Ø6.35 mm (1/4 in) chrome-steel bearing ball, ~1.05 g
CW_POCKET_R = 3.25                          # 0.075 mm radial clearance between the ribs
CW_RIB_DEPTH = 0.13                         # rib crests at r 3.12 -> 0.055 mm interference on the ball equator
CW_BALL_DEPTH = 1.00                        # ball centre 1.0 mm below the arm top -> a 2.2 mm chrome dome shows
CW_BOSS_R = 4.65                            # 1.4 mm wall around the Ø6.5 pocket (>= 1.2 mm rule)
CW_BOSS_DEPTH = 7.10                        # pocket apex ~5.9 mm deep + 1.2 mm floor

PIVOT = (26.0, -14.0)
HEADSHELL = (-3.0, -20.0)
ARM_TOP = 47.00

PLA_EFFECTIVE_DENSITY = 1.24 * 0.80


# ==============================================================================
# Shared helpers
# ==============================================================================
def build_swept_tube(name, samples, n_seg=96):
    bm = bmesh.new()
    xh = Vector((1.0, 0.0, 0.0))
    outer, inner = [], []
    for (p, t, ri, ro) in samples:
        u = t.cross(xh)
        u.normalize()
        o_ring, i_ring = [], []
        for i in range(n_seg):
            ph = 2.0 * math.pi * i / n_seg
            d = xh * math.cos(ph) + u * math.sin(ph)
            o_ring.append(bm.verts.new(p + d * ro))
            i_ring.append(bm.verts.new(p + d * ri))
        outer.append(o_ring)
        inner.append(i_ring)
    for k in range(len(samples) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((outer[k][i], outer[k][j], outer[k + 1][j], outer[k + 1][i]))
            bm.faces.new((inner[k][j], inner[k][i], inner[k + 1][i], inner[k + 1][j]))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((inner[0][i], inner[0][j], outer[0][j], outer[0][i]))
        bm.faces.new((outer[-1][i], outer[-1][j], inner[-1][j], inner[-1][i]))
    return bg.new_mesh_obj(name, bm)


def cut(target, cutter):
    bg.bool_op(target, cutter, "DIFFERENCE")
    bpy.data.objects.remove(cutter, do_unlink=True)


def join(target, other):
    bg.bool_op(target, other, "UNION")
    bpy.data.objects.remove(other, do_unlink=True)


# ==============================================================================
# PART 1: FLUTED CABINET DRUM (sits on the exposed acacia plinth; prints flipped, deck on the bed)
# ==============================================================================
def build_cabinet():
    z_ch_bot = CAB_BOT + 0.80
    z_ch_top = DECK_TOP - 1.43

    def r_out(th, z):
        r = CAB_R
        if z < z_ch_bot:
            r -= (z_ch_bot - z) * 0.84          # 40-deg bottom chamfer
        if z > z_ch_top:
            r -= (z - z_ch_top) * 0.84          # 40-deg top chamfer (prints at the bed edge)
        return r

    cab = bg.make_prism("cabinet_drum", r_out, [CAB_BOT, z_ch_bot, z_ch_top, DECK_TOP], n_seg=192)

    # 48 vertical flutes, 0.6 mm deep, 42-deg tapered ends.
    z0, z1 = CAB_BOT + 1.60, DECK_TOP - 2.30
    depth = {round(z0, 2): -0.20, round(z0 + 1.0, 2): 0.60, round(z1 - 1.0, 2): 0.60, round(z1, 2): -0.20}

    def flute_r_in(th, z):
        d = depth[round(z, 2)]
        if d <= 0.0:
            return CAB_R + 0.20
        f = (0.5 * (1.0 + math.cos(48.0 * th))) ** 1.5
        return CAB_R + 0.15 - (d + 0.15) * f

    cut(cab, bg.make_annular_shell("flute_skin", flute_r_in, lambda th, z: CAB_R + 3.0,
                                   [z0, z0 + 1.0, z1 - 1.0, z1], n_seg=576))

    # Open-bottom cavity (the acacia top is the cavity floor), with a 3.2 mm deck.
    # v4.2: the bottom of the cavity steps in to a printed foot land (R 42.5 -> 46.1, ~1,000 mm2) that carries the
    # die-cut VHB 4910 ring: a 1.2 mm vertical band (90-deg land edge, no acute wedge) then a 43-deg internal cone
    # up to the 44.6 mm cavity wall. Printed deck-down, the cone is a 43-deg overhang (support-free).
    z_band = CAB_BOT + FOOT_BAND_H
    cav_r = {round(CAB_BOT - 1.0, 3): FOOT_IN_R, round(z_band, 3): FOOT_IN_R,
             round(z_band + FOOT_CONE_DZ, 3): CAB_CAV_R, round(DECK_BOT, 3): CAB_CAV_R}
    cut(cab, bg.make_prism("cab_cavity", lambda th, z: cav_r[round(z, 3)],
                           [CAB_BOT - 1.0, z_band, z_band + FOOT_CONE_DZ, DECK_BOT], n_seg=160))

    # Clamp pads sit line-on-line over the zinc flange ends (backup stop; both drum and movement are bonded).
    # v4.2: their inner faces sit 0.2 mm off the movement body (x registration), and two locating fins hang from the
    # deck to 0.2 mm off the bedplate's long edges (y registration), so the movement drops into the inverted drum
    # in exactly one position and the arbor lands centred in the Ø11.2 hub hole before the VHB is closed.
    join(cab, bg.make_box("pad_l", -30.9, MX - 21.0 - 0.2, -18.0, 6.0, PAD_BOT, DECK_BOT + 0.5, bevel_xy=1.0))
    join(cab, bg.make_box("pad_r", MX + 21.0 + 0.2, 18.9, -18.0, 6.0, PAD_BOT, DECK_BOT + 0.5, bevel_xy=1.0))
    join(cab, bg.make_box("fin_n", -20.0, -8.0, MY + 22.2 + 0.2, MY + 22.2 + 2.2, MOV_BASE + 2.0, DECK_BOT + 0.5,
                          bevel_xy=0.6))
    join(cab, bg.make_box("fin_s", -20.0, -8.0, MY - 22.2 - 2.2, MY - 22.2 - 0.2, MOV_BASE + 2.0, DECK_BOT + 0.5,
                          bevel_xy=0.6))
    join(cab, bg.make_prism("throat_boss", lambda th, z: BOSS_R, [BOSS_BOT, DECK_BOT + 0.8], 96, *THROAT))

    seat_table = {19.0: THROAT_IN_R - 0.10, 21.6: SEAT_R, round(DECK_TOP - CSINK_DZ, 1): SEAT_R,
                  DECK_TOP: CSINK_TOP_R, 38.0: CSINK_TOP_R}
    cut(cab, bg.make_prism("throat_bore", lambda th, z: THROAT_IN_R, [BOSS_BOT - 2.0, DECK_TOP + 3.0], 96, *THROAT))
    # v4.2: three crush ribs along the 8.75 mm seat (crest r 8.45 on the 8.50 mm neck foot) retain the neck.
    seat_rib_z = {21.6, round(DECK_TOP - CSINK_DZ, 1)}
    cut(cab, bg.make_prism("neck_seat", lambda th, z: seat_table[round(z, 1)]
                           - (RIB_DEPTH_LARGE * crush_rib(th) if round(z, 1) in seat_rib_z else 0.0),
                           [19.0, 21.6, round(DECK_TOP - CSINK_DZ, 1), DECK_TOP, 38.0], 192, *THROAT))
    cut(cab, bg.make_prism("hub_clear", lambda th, z: HUB_CLEAR_R, [DECK_BOT - 3.0, DECK_TOP + 3.0], 64, *ARBOR))
    cut(cab, bg.make_prism("pivot_hole", lambda th, z: 2.15, [DECK_BOT - 2.0, DECK_TOP + 3.0], 32, *PIVOT))
    cab.name = "cabinet_drum"
    return cab


# ==============================================================================
# PART 2: SLIM SWAN NECK (silk brass; prints upright as assembled; use auto-brim)
# ==============================================================================
def neck_samples():
    cx, cy = THROAT
    up = Vector((0.0, 0.0, 1.0))
    z_cs0 = DECK_TOP - CSINK_DZ
    vertical = [
        (21.80, 6.50, 8.50),
        (z_cs0, 6.50, 8.50),
        (DECK_TOP, 6.50, 11.10),
        (DECK_TOP + 1.80, 6.50, 11.10),
        (DECK_TOP + 1.80 + CSINK_DZ, 6.50, 8.50),
        (44.00, 6.50, 8.50),
        (NECK_RISE_TOP, 6.50, 8.50),
    ]
    s = [(Vector((cx, cy, z)), up.copy(), ri, ro) for (z, ri, ro) in vertical]
    n_arc = 40
    for k in range(1, n_arc + 1):
        phi = NECK_TILT * k / n_arc
        p = Vector((cx, cy - BEND_R * (1.0 - math.cos(phi)), NECK_RISE_TOP + BEND_R * math.sin(phi)))
        t = Vector((0.0, -math.sin(phi), math.cos(phi)))
        e = 0.5 - 0.5 * math.cos(math.pi * k / n_arc)
        ri = 6.50 + (8.60 - 6.50) * e
        # v4.2: the outer wall swells (3.5-deg taper) to finish flush with the bloom socket (NECK_COLLAR_R).
        s.append((p, t, ri, ri + 2.00 + (NECK_COLLAR_R - 8.60 - 2.00) * e))
    p_end = s[-1][0].copy()
    t_end = s[-1][1].copy()
    # v4.2: one flush collar (R 12.2 = bloom socket OD) then a steep shoulder onto the 10.6 mm spigot, so the joint
    # reads as a single 0.2 mm seam line instead of the v4.1 collar step + groove + socket step.
    for (d, ro) in [(1.5, NECK_COLLAR_R), (3.6, NECK_COLLAR_R), (3.83, 10.60), (11.43, 10.60), (19.03, 10.60)]:
        s.append((p_end + t_end * d, t_end.copy(), 8.60, ro))
    return s, p_end + t_end * 3.83, t_end


# ==============================================================================
# PART 3: 8-PANEL MORNING-GLORY BLOOM (local frame: throat z=0 -> mouth z=123; prints mouth-down)
# ==============================================================================
def panel_g(th):
    """v4.2: bounded-slope pleat profile (was a |cos|^0.7 cusp that thinned the crease walls to 0.14 mm)."""
    return math.tanh(2.5 * math.cos(PANELS * th)) / math.tanh(2.5)


def ipo_g(th):
    """5-fold star-band profile: narrow raised bands, broad gentle panels, zero mean (smooth, bounded slope)."""
    c = 0.5 * (1.0 + math.cos(IPO_PANELS * th))
    return c ** 3 - 0.3125


def ipo_ri(th, z):
    """Inner radius of the Ipomoea corolla: same exponential throat, star bands, slightly opened limb."""
    if z <= BLOOM_SOCKET_LEN:
        return BLOOM_SOCKET_IN_R
    s = z - BLOOM_SOCKET_LEN
    base = BLOOM_SOCKET_IN_R * math.exp(K_FLARE * s)
    w = max(0.0, (s - (BLOOM_FLARE_LEN - IPO_LIMB_LEN)) / IPO_LIMB_LEN)
    base *= 1.0 + IPO_LIMB * w * w
    return base * (1.0 + IPO_AMP * (s / BLOOM_FLARE_LEN) ** 1.6 * ipo_g(th))


def _bloom_core(th, z, style="classic"):
    """Inner radius and normal-compensated 1.35 mm outer radius of the flare (no rim bead)."""
    if z <= BLOOM_SOCKET_LEN:
        ri = BLOOM_SOCKET_IN_R
        # v4.2: three crush ribs in the socket (crest r 10.55 on the 10.60 spigot) so the horn cannot lift off.
        return (ri - RIB_DEPTH_LARGE * crush_rib(th), ri + BLOOM_WALL * math.sqrt(1.0 + (K_FLARE * ri) ** 2), 0.0)
    if style == "ipomoea":
        ri = ipo_ri(th, z)
        slope = (ipo_ri(th, z + 1e-3) - ipo_ri(th, z - 1e-3)) / 2e-3
        slope_t = (ipo_ri(th + 1e-4, z) - ipo_ri(th - 1e-4, z)) / 2e-4 / ri
        return ri, ri + BLOOM_WALL * math.sqrt(1.0 + slope * slope + slope_t * slope_t), slope_t
    s = z - BLOOM_SOCKET_LEN
    base = BLOOM_SOCKET_IN_R * math.exp(K_FLARE * s)
    slope = K_FLARE * base
    amp = PANEL_AMP * (s / BLOOM_FLARE_LEN) ** 2
    ri = base * (1.0 + amp * panel_g(th))
    dth = 1e-4
    slope_t = base * amp * (panel_g(th + dth) - panel_g(th - dth)) / (2.0 * dth) / ri
    # Offset along the true surface normal (axial + azimuthal slope) so the wall never thins at the pleats.
    ro = ri + BLOOM_WALL * math.sqrt(1.0 + slope * slope + slope_t * slope_t)
    return ri, ro, slope_t


def bead_outer_r(th, style="classic"):
    """v4.2 square seat bead: constant-radius (vertical) outer face, BEAD_WALL normal to the mouth's pleated inner face."""
    ri_m, _, st_m = _bloom_core(th, L_BLOOM, style)
    return ri_m + BEAD_WALL * math.sqrt(1.0 + st_m * st_m)


def bloom_radii(th, z, style="classic"):
    ri, ro, _ = _bloom_core(th, z, style)
    z_bead = L_BLOOM - BEAD_H
    z_sh = z_bead - BEAD_SHOULDER_H
    if z >= z_bead - 1e-9:
        # Vertical 90-deg outer face at the bed (no flared wedge on the PEI) with a >= 2.6 mm normal wall.
        ro = bead_outer_r(th, style)
    elif z > z_sh:
        w = (z - z_sh) / BEAD_SHOULDER_H
        w = w * w * (3.0 - 2.0 * w)
        ro = ro + (bead_outer_r(th, style) - ro) * w
    return ri, ro


def build_bloom_local(style="classic"):
    zs = [0.0, 5.0, 10.0, BLOOM_SOCKET_LEN]
    for i in range(1, 85):
        zs.append(BLOOM_SOCKET_LEN + BLOOM_FLARE_LEN * (1.0 - (1.0 - i / 84.0) ** 1.35))
    z_bead = L_BLOOM - BEAD_H
    z_sh = z_bead - BEAD_SHOULDER_H
    zs = [z for z in zs if z < z_sh - 0.05]
    zs += [z_sh + BEAD_SHOULDER_H * k / 6.0 for k in range(7)] + [z_bead + BEAD_H * 0.5, L_BLOOM]
    zs = sorted(set(round(z, 4) for z in zs))
    n_seg = 192
    bm = bmesh.new()
    outer, inner = [], []
    for z in zs:
        o_ring, i_ring = [], []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            ri, ro = bloom_radii(th, z, style)
            c, sn = math.cos(th), math.sin(th)
            o_ring.append(bm.verts.new((ro * c, ro * sn, z)))
            i_ring.append(bm.verts.new((ri * c, ri * sn, z)))
        outer.append(o_ring)
        inner.append(i_ring)
    for k in range(len(zs) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((outer[k][i], outer[k][j], outer[k + 1][j], outer[k + 1][i]))
            bm.faces.new((inner[k][j], inner[k][i], inner[k + 1][i], inner[k + 1][j]))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((inner[0][i], inner[0][j], outer[0][j], outer[0][i]))
        bm.faces.new((outer[-1][i], outer[-1][j], inner[-1][j], inner[-1][i]))
    return bg.new_mesh_obj("ipomoea_bloom_local" if style == "ipomoea" else "morning_glory_bloom_local", bm)


# ==============================================================================
# PART 4: RECORD PLATTER (matte black; 3-rib press-fit on the 3.0 mm rotating/winding shaft)
# ==============================================================================
def build_record_platter():
    px, py = ARBOR
    prof = [(0.0, HUB_BOT), (HUB_R - 0.6, HUB_BOT), (HUB_R, HUB_BOT + 0.6), (HUB_R, DISC_BOT),
            (DISC_R - 0.6, DISC_BOT), (DISC_R, DISC_BOT + 0.6), (DISC_R, DISC_TOP - 0.6),
            (DISC_R - 0.6, DISC_TOP)]
    r = DISC_R - 1.40
    while r > 12.6:
        prof += [(r + 0.28, DISC_TOP), (r, DISC_TOP - 0.32), (r - 0.28, DISC_TOP)]
        r -= 1.15
    prof += [(10.60, DISC_TOP), (0.0, DISC_TOP)]
    n_seg = 128
    bm = bmesh.new()
    v0 = bm.verts.new((px, py, prof[0][1]))
    v1 = bm.verts.new((px, py, prof[-1][1]))
    rings = [[bm.verts.new((px + rr * math.cos(2 * math.pi * i / n_seg), py + rr * math.sin(2 * math.pi * i / n_seg), zz))
              for i in range(n_seg)] for (rr, zz) in prof[1:-1]]
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((v0, rings[0][j], rings[0][i]))
        bm.faces.new((v1, rings[-1][i], rings[-1][j]))
    for k in range(len(rings) - 1):
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    platter = bg.new_mesh_obj("record_platter", bm)
    # v4.2 (Critic-01 fe041be7): three crush ribs crest at r = 1.44 mm on the Ø3.00 mm shaft (0.06 mm radial
    # interference each); between the ribs the bore is r = 1.62 mm so the hub does not split.
    cut(platter, bg.make_prism("ribbed_bore",
                               lambda th, z: BORE_R - (BORE_R - BORE_RIB_R) * max(0.0, math.cos(3.0 * th)) ** 6,
                               [HUB_BOT - 1.0, BORE_TOP], 96, px, py))
    platter.name = "record_platter"
    return platter


# ==============================================================================
# PART 5: GOLD MINIATURE TONEARM (one part, printed upside-down: flat arm top on the bed)
# ==============================================================================
def build_tonearm():
    p0, p1, p2, p3 = PIVOT, (16.0, -9.0), (6.0, -17.5), HEADSHELL
    n = 28
    path = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        path.append(Vector((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                            a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1], 0.0)))
    section = [(-2.2, 0.0), (2.2, 0.0), (2.2, -1.4), (0.8, -3.068), (-0.8, -3.068), (-2.2, -1.4)]
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(path):
        tdir = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
        nrm = Vector((-tdir.y, tdir.x, 0.0))
        rings.append([bm.verts.new((p.x + u * nrm.x, p.y + u * nrm.y, ARM_TOP + v)) for (u, v) in section])
    m = len(section)
    for k in range(n):
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    arm = bg.new_mesh_obj("tonearm", bm)
    join(arm, bg.make_prism("ta_post", lambda th, z: 3.80, [DECK_TOP + 0.20, ARM_TOP], 48, *PIVOT))
    join(arm, bg.make_prism("ta_peg", lambda th, z: 2.00, [DECK_BOT + 0.40, DECK_TOP + 0.70], 32, *PIVOT))

    # v4.2 sculpted cartridge (Critic-03 13:47Z): a tapered rounded-rectangle headshell aligned with the arm end.
    # It spans from the arm top (bed face when printed upside-down) down to z=41.6, narrowing downward, so the
    # print has zero overhang. It carries a finger-lift tab and a visible needle.
    t_end = (path[n] - path[n - 1]).normalized()
    n_end = Vector((-t_end.y, t_end.x, 0.0))
    ccx, ccy = HEADSHELL[0] + t_end.x * 1.5, HEADSHELL[1] + t_end.y * 1.5

    def rrect_ring(bmc, L, W, rc, z, seg=6):
        ring = []
        hx, hy = L / 2.0 - rc, W / 2.0 - rc
        for (ax, ay, a0) in ((hx, hy, 0.0), (-hx, hy, 90.0), (-hx, -hy, 180.0), (hx, -hy, 270.0)):
            for k in range(seg + 1):
                a = math.radians(a0 + 90.0 * k / seg)
                u, v = ax + rc * math.cos(a), ay + rc * math.sin(a)
                ring.append(bmc.verts.new((ccx + u * t_end.x + v * n_end.x, ccy + u * t_end.y + v * n_end.y, z)))
        return ring

    bmc = bmesh.new()
    # v4.2b: 1.3 mm vertical band at the bed face before the taper starts, so the bed edge is a 90-degree corner
    # (an opposite-normal raycast scan no longer reads the 82-degree frustum foot as a 0.08 mm "knife edge").
    crings = [rrect_ring(bmc, 10.0, 7.0, 1.4, ARM_TOP), rrect_ring(bmc, 10.0, 7.0, 1.4, ARM_TOP - 1.3),
              rrect_ring(bmc, 9.2, 6.2, 1.2, ARM_TOP - 3.0), rrect_ring(bmc, 6.6, 4.4, 0.9, ARM_TOP - 5.4)]
    mc = len(crings[0])
    for k in range(len(crings) - 1):
        for i in range(mc):
            j = (i + 1) % mc
            bmc.faces.new((crings[k][i], crings[k][j], crings[k + 1][j], crings[k + 1][i]))
    bmc.faces.new(list(reversed(crings[0])))
    bmc.faces.new(crings[-1])
    join(arm, bg.new_mesh_obj("ta_cartridge", bmc))

    # Finger-lift tab: one oriented rounded tab overlapping the cartridge (no axis-aligned box + web slivers).
    bmf = bmesh.new()
    lift_rings = []
    for z in (ARM_TOP - 1.6, ARM_TOP):
        ring = []
        for (u, v) in ((-1.0, -2.6), (1.0, -2.6), (1.0, -6.2), (-1.0, -6.2)):
            ring.append(bmf.verts.new((ccx + u * t_end.x + v * n_end.x, ccy + u * t_end.y + v * n_end.y, z)))
        lift_rings.append(ring)
    for i in range(4):
        j = (i + 1) % 4
        bmf.faces.new((lift_rings[0][i], lift_rings[0][j], lift_rings[1][j], lift_rings[1][i]))
    bmf.faces.new(list(reversed(lift_rings[0])))
    bmf.faces.new(lift_rings[1])
    join(arm, bg.new_mesh_obj("ta_finger_lift", bmf))
    nx, ny = ccx + t_end.x * 1.5, ccy + t_end.y * 1.5        # needle sits toward the cartridge nose
    join(arm, bg.make_prism("ta_stylus", lambda th, z: 0.70 if z > 41.3 else 0.30,
                            [ARM_TOP - 6.00, ARM_TOP - 5.40 + 0.30], 24, nx, ny))

    # v4.3 (Critic-03 RFC option c): counterweight stub behind the pivot carrying a real Ø6.35 mm chrome-steel
    # bearing ball. Three crush ribs grip the ball's equator (0.055 mm interference each, the same press-fit
    # method as the record bore); below the equator the pocket roof is a sphere then a tangent 42-deg cone, so the
    # upside-down print stays support-free. Zero glue, zero metalworking; the ball doubles as the counterweight.
    d0 = Vector((p0[0] - p1[0], p0[1] - p1[1], 0.0)).normalized()
    cwx, cwy = PIVOT[0] + d0.x * CW_DIST, PIVOT[1] + d0.y * CW_DIST
    nrm0 = Vector((-d0.y, d0.x, 0.0))
    bms = bmesh.new()
    rings_s = []
    for z in (ARM_TOP - 2.4, ARM_TOP):
        rings_s.append([bms.verts.new((PIVOT[0] + d0.x * s + nrm0.x * u, PIVOT[1] + d0.y * s + nrm0.y * u, z))
                        for (s, u) in ((0.0, -2.2), (CW_DIST, -2.2), (CW_DIST, 2.2), (0.0, 2.2))])
    for i in range(4):
        j = (i + 1) % 4
        bms.faces.new((rings_s[0][i], rings_s[0][j], rings_s[1][j], rings_s[1][i]))
    bms.faces.new(list(reversed(rings_s[0])))
    bms.faces.new(rings_s[1])
    join(arm, bg.new_mesh_obj("ta_cw_stub", bms))
    join(arm, bg.make_prism("ta_cw_boss", lambda th, z: CW_BOSS_R, [ARM_TOP - CW_BOSS_DEPTH, ARM_TOP], 64, cwx, cwy))
    t42 = math.tan(math.radians(42.0))
    d_sph = CW_BALL_DEPTH + CW_POCKET_R * math.sin(math.radians(42.0))     # sphere -> tangent cone depth
    r_sph = CW_POCKET_R * math.cos(math.radians(42.0))
    d_apex = d_sph + r_sph / t42

    def pocket_base(depth):
        if depth <= CW_BALL_DEPTH:
            return CW_POCKET_R                                            # cylinder from the top face to the equator
        if depth <= d_sph:
            return math.sqrt(max(0.0, CW_POCKET_R ** 2 - (depth - CW_BALL_DEPTH) ** 2))
        return max(0.02, r_sph - (depth - d_sph) * t42)

    depths = [-0.5, 0.0, 0.2, 0.6, CW_BALL_DEPTH, 1.3, 1.6, 2.0, 2.5, d_sph, 4.2, 5.0, d_apex]
    rib_band = {round(ARM_TOP - d, 4): (1.0 if 0.2 <= d <= 1.6 else 0.0) for d in depths}
    base_r = {round(ARM_TOP - d, 4): pocket_base(d) for d in depths}
    levels = sorted(ARM_TOP - d for d in depths)
    cut(arm, bg.make_prism("ta_cw_pocket", lambda th, z: base_r[round(z, 4)]
                           - CW_RIB_DEPTH * crush_rib(th) * rib_band[round(z, 4)], levels, 96, cwx, cwy))
    arm.name = "tonearm"
    return arm


def build_cw_ball():
    """Virtual Ø6.35 mm chrome-steel bearing ball seated in the tonearm counterweight pocket."""
    p0, p1 = PIVOT, (16.0, -9.0)
    d0 = Vector((p0[0] - p1[0], p0[1] - p1[1], 0.0)).normalized()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=CW_BALL_R)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(PIVOT[0] + d0.x * CW_DIST, PIVOT[1] + d0.y * CW_DIST,
                                                  ARM_TOP - CW_BALL_DEPTH))
    return bg.new_mesh_obj("chrome_ball", bm)


def _catmull_rom_closed(pts, n_per=8):
    out = []
    m = len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for k in range(n_per):
            t = k / n_per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2.0 * p1[d] + (-p0[d] + p2[d]) * t
                                    + (2.0 * p0[d] - 5.0 * p1[d] + 4.0 * p2[d] - p3[d]) * t2
                                    + (-p0[d] + 3.0 * p1[d] - 3.0 * p2[d] + p3[d]) * t3) for d in range(2)))
    return out


LEAF_HALF = [(30.6, 0.0), (29.6, 1.15), (26.5, 3.3), (21.5, 7.0), (15.5, 10.4), (9.5, 12.3), (4.0, 12.4),
             (-0.5, 10.9), (-3.8, 8.1), (-5.0, 4.9), (-4.0, 2.6), (-1.6, 1.6)]


def leaf_half_width(x):
    pts = sorted(p for p in LEAF_HALF if p[0] >= -0.5)
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return 0.0


def _prism_from_outline(bm, outline, z0, z1):
    bot = [bm.verts.new((x, y, z0)) for (x, y) in outline]
    top = [bm.verts.new((x, y, z1)) for (x, y) in outline]
    n = len(outline)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))


def _seg_dist(px, py, ax, ay, bx, by):
    """Distance from (px, py) to segment AB and the segment parameter of the closest point."""
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0.0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx - px, ay + t * dy - py
    return math.sqrt(qx * qx + qy * qy), t


def _vein_depth(x, y, veins):
    """Soft engraved veins: max over veins of depth * gaussian(distance) * fade-in/fade-out along the vein."""
    best = 0.0
    for path, depth, sigma, bbox in veins:
        if not (bbox[0] <= x <= bbox[2] and bbox[1] <= y <= bbox[3]):
            continue
        n = len(path) - 1
        dmin, smin = 1e9, 0.0
        for k in range(n):
            d, t = _seg_dist(x, y, *path[k], *path[k + 1])
            if d < dmin:
                dmin, smin = d, (k + t) / n
        fade = min(1.0, smin / 0.12) * min(1.0, (1.0 - smin) / 0.30)
        fade = fade * fade * (3.0 - 2.0 * fade)
        best = max(best, depth * fade * math.exp(-(dmin / sigma) ** 2))
    return best


def _quad_bezier(p0, p1, p2, n=10):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (k / n for k in range(n + 1))]


def build_heart_leaf_clip():
    """Ipomoea Edition: cordate leaf + petiole + 240-deg C-clip, printed flat, snapped onto the vertical neck.
    The veins are a smooth heightfield (gaussian valleys, <= 0.40 mm deep), not sharp grooves, so vein junctions
    never leave knife-edge wedges (opposite-wall scan stays >= 1.2 mm)."""
    cx_ring = -(LEAF_RING_IN_R + LEAF_RING_WALL + PETIOLE_LEN)       # ring centre in leaf-local coordinates
    half = LEAF_HALF
    outline = _catmull_rom_closed(half + [(0.0, 0.0)] + [(x, -y) for (x, y) in reversed(half[1:])], 8)
    bm = bmesh.new()
    _prism_from_outline(bm, outline, 0.0, LEAF_T + 1.0)
    blade = bg.new_mesh_obj("heart_leaf_clip", bm)
    # Vein network (leaf-local mm): midrib, three lateral pairs, one basal pair into the lobes.
    raw = [([(2.0, 0.0), (10.0, 0.0), (18.0, 0.0), (27.0, 0.0)], 0.40, 0.45)]
    for x0 in (5.0, 11.0, 17.0):
        for sgn in (1.0, -1.0):
            raw.append((_quad_bezier((x0, 0.0), (x0 + 3.5, sgn * 0.50 * leaf_half_width(x0 + 3.5)),
                                     (x0 + 8.5, sgn * 0.80 * leaf_half_width(x0 + 8.5))), 0.28, 0.36))
    for sgn in (1.0, -1.0):
        raw.append((_quad_bezier((1.5, 0.0), (-0.3, sgn * 3.6), (-2.6, sgn * 6.6)), 0.25, 0.34))
    veins = []
    for path, depth, sigma in raw:
        xs, ys = [p[0] for p in path], [p[1] for p in path]
        veins.append((path, depth, sigma, (min(xs) - 3 * sigma, min(ys) - 3 * sigma,
                                           max(xs) + 3 * sigma, max(ys) + 3 * sigma)))
    # Heightfield slab (top = LEAF_T - vein depth, bottom below the bed) intersected with the outline prism.
    x_lo, x_hi, y_lo, y_hi, step = -6.0, 31.5, -13.5, 13.5, 0.25
    nx, ny = int(round((x_hi - x_lo) / step)) + 1, int(round((y_hi - y_lo) / step)) + 1
    bms = bmesh.new()
    top = [[bms.verts.new((x_lo + i * step, y_lo + j * step,
                           LEAF_T - _vein_depth(x_lo + i * step, y_lo + j * step, veins)))
            for j in range(ny)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(ny - 1):
            bms.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
    c00, c10 = bms.verts.new((x_lo, y_lo, -1.0)), bms.verts.new((x_hi, y_lo, -1.0))
    c11, c01 = bms.verts.new((x_hi, y_hi, -1.0)), bms.verts.new((x_lo, y_hi, -1.0))
    bms.faces.new([top[i][0] for i in range(nx)][::-1] + [c00, c10][::-1][::-1] if False else
                  [c00, c10] + [top[i][0] for i in range(nx)][::-1])
    bms.faces.new([c10, c11] + [top[nx - 1][j] for j in range(ny)][::-1])
    bms.faces.new([c11, c01] + [top[i][ny - 1] for i in range(nx)])
    bms.faces.new([c01, c00] + [top[0][j] for j in range(ny)])
    bms.faces.new((c00, c01, c11, c10))
    slab = bg.new_mesh_obj("leaf_vein_slab", bms)
    bg.bool_op(blade, slab, "INTERSECT")
    bpy.data.objects.remove(slab, do_unlink=True)
    # Petiole: a raised stalk (2.2 mm, thicker than the blade like a real leaf stalk) with a rounded (stadium) tip
    # that ends inside the blade, so its 0.4 mm raised band has no acute corners (no knife-edge wedges).
    bmp = bmesh.new()
    x_a = cx_ring + LEAF_RING_IN_R + LEAF_RING_WALL - 0.8
    x_e, r_e = 1.5, PETIOLE_W / 2
    pet = [(x_a, -r_e)] + [(x_e + r_e * math.cos(a), r_e * math.sin(a))
                           for a in (math.radians(-90.0 + 180.0 * k / 12) for k in range(13))] + [(x_a, r_e)]
    _prism_from_outline(bmp, pet, 0.0, 2.2)
    join(blade, bg.new_mesh_obj("leaf_petiole", bmp))
    # C-clip ring: 240-deg annular sector centred on the neck axis, opening facing away from the leaf.
    bmr = bmesh.new()
    n_arc = 72
    half_open = math.radians(LEAF_OPEN_DEG / 2.0)
    a0, a1 = -math.pi + half_open, math.pi - half_open
    inner, outer = [], []
    for k in range(n_arc + 1):
        a = a0 + (a1 - a0) * k / n_arc
        inner.append((cx_ring + LEAF_RING_IN_R * math.cos(a), LEAF_RING_IN_R * math.sin(a)))
        outer.append((cx_ring + (LEAF_RING_IN_R + LEAF_RING_WALL) * math.cos(a),
                      (LEAF_RING_IN_R + LEAF_RING_WALL) * math.sin(a)))
    _prism_from_outline(bmr, outer + list(reversed(inner)), 0.0, LEAF_RING_H)
    join(blade, bg.new_mesh_obj("leaf_ring", bmr))
    leaf = blade
    # Place: rotate the leaf-local frame by LEAF_DIR_DEG and put the ring centre on the neck axis at LEAF_Z0.
    phi = math.radians(LEAF_DIR_DEG)
    leaf.data.transform(Matrix.Translation((THROAT[0], THROAT[1], LEAF_Z0)) @ Matrix.Rotation(phi, 4, "Z")
                        @ Matrix.Translation((-cx_ring, 0.0, 0.0)))
    leaf.name = "heart_leaf_clip"
    return leaf


def build_virtual_hardware():
    hw = {"virt_acacia_coaster": bg.make_prism("virt_acacia_coaster", lambda th, z: COASTER_R_MAX,
                                               [COASTER_BOT + 0.05, COASTER_TOP - 0.05], 96)}
    mov = bg.make_box("virt_movement_18n", MX - 25.2, MX + 25.2, MY - 22.2, MY + 22.2,
                      MOV_BASE + 0.05, MOV_BASE + 3.0, bevel_xy=1.0)
    join(mov, bg.make_box("virt_body", MX - 21.0, MX + 21.0, MY - 19.0, MY + 19.0,
                          MOV_BASE + 2.8, MOV_TOP, bevel_xy=1.0))
    mov.name = "virt_movement_18n"
    hw["virt_movement_18n"] = mov
    hw["virt_shaft_3mm"] = bg.make_prism("virt_shaft_3mm", lambda th, z: SHAFT_R, [MOV_TOP, SHAFT_TOP], 48, *ARBOR)
    # v4.2 bond lines (0.90 mm compressed 3M VHB 4910): die-cut ring under the drum foot land, and two 20 x 20 mm
    # squares under the movement bedplate. Modelled 0.05 mm shy of each face so the audit proves the gap is real.
    hw["virt_vhb_ring"] = bg.make_annular_shell("virt_vhb_ring", lambda th, z: 42.60, lambda th, z: 46.00,
                                                [COASTER_TOP + 0.05, MOV_BASE - 0.05], 160)
    vsq = bg.make_box("virt_vhb_squares", MX - 23.0, MX - 3.0, MY - 10.0, MY + 10.0,
                      COASTER_TOP + 0.05, MOV_BASE - 0.05, bevel_xy=0.5)
    join(vsq, bg.make_box("virt_vhb_sq2", MX + 3.0, MX + 23.0, MY - 10.0, MY + 10.0,
                          COASTER_TOP + 0.05, MOV_BASE - 0.05, bevel_xy=0.5))
    vsq.name = "virt_vhb_squares"
    hw["virt_vhb_squares"] = vsq
    return hw


def volume_and_centroid(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol, acc = 0.0, Vector((0.0, 0.0, 0.0))
    for f in bm.faces:
        a, b, c = (v.co for v in f.verts)
        v6 = a.dot(b.cross(c))
        vol += v6
        acc += (a + b + c) * v6
    bm.free()
    return abs(vol / 6.0), (acc / (4.0 * vol) if abs(vol) > 1e-9 else Vector((0.0, 0.0, 0.0)))


def main():
    bg.reset_scene()
    cab = build_cabinet()
    samples, shoulder_pt, t_end = neck_samples()
    neck = build_swept_tube("swan_neck", samples, n_seg=96)
    bloom_local = build_bloom_local()
    platter = build_record_platter()
    arm = build_tonearm()

    bloom = bloom_local.copy()
    bloom.data = bloom_local.data.copy()
    bloom.name = "morning_glory_bloom"
    bpy.context.collection.objects.link(bloom)
    bloom.data.transform(Matrix.Translation(shoulder_pt + t_end * 0.20) @ Matrix.Rotation(NECK_TILT, 4, "X"))

    hw = build_virtual_hardware()
    ball = build_cw_ball()                                    # kept in the scene: it shows in the renders
    pairs = [
        (cab, bloom), (cab, platter), (neck, platter), (bloom, platter),
        (cab, arm), (arm, platter), (arm, neck), (arm, bloom),
        (cab, hw["virt_acacia_coaster"]), (cab, hw["virt_movement_18n"]), (platter, hw["virt_movement_18n"]),
        (neck, hw["virt_movement_18n"]), (cab, hw["virt_shaft_3mm"]),
        (arm, hw["virt_shaft_3mm"]),
        (cab, hw["virt_vhb_ring"]), (hw["virt_movement_18n"], hw["virt_vhb_squares"]),
        (hw["virt_acacia_coaster"], hw["virt_vhb_ring"]), (hw["virt_acacia_coaster"], hw["virt_vhb_squares"]),
        (hw["virt_movement_18n"], hw["virt_vhb_ring"]),
        (cab, ball), (neck, ball), (bloom, ball), (platter, ball),
    ]
    print("=" * 78)
    print("EXACT 3D BOOLEAN INTERFERENCE AUDIT: MORNING-GLORY GRAMOPHONE v4.3 (VHB bond lines + crush-rib fits)")
    print("=" * 78)
    for a, b in pairs:
        iv = bg.intersection_volume(a, b)
        print(f"  {a.name:22s} x {b.name:22s} = {iv:10.6f} mm3  [{'PASS' if iv < 1e-3 else 'FAIL'}]")
        assert iv < 1e-3, f"Collision {a.name} vs {b.name}: {iv:.4f} mm3"
    # The intentional interferences are crush-rib press fits. Each must fall inside a bounded window: too
    # little means the ribs do not grip, too much means a rib or a body is mis-placed.
    press_fits = [
        (platter, hw["virt_shaft_3mm"], 0.05, 3.0,
         f"record: 3 crush ribs, crest r={BORE_RIB_R:.2f} on shaft r={SHAFT_R:.2f}"),
        (bloom, neck, 0.05, 8.0,
         f"horn socket: 3 crush ribs, crest r={BLOOM_SOCKET_IN_R - RIB_DEPTH_LARGE:.2f} on spigot r=10.60"),
        (cab, neck, 0.05, 8.0,
         f"deck seat: 3 crush ribs, crest r={SEAT_R - RIB_DEPTH_LARGE:.2f} on neck foot r=8.50"),
        (arm, ball, 0.01, 3.0,
         f"counterweight: 3 crush ribs, crest r={CW_POCKET_R - CW_RIB_DEPTH:.3f} on chrome ball r={CW_BALL_R:.3f}"),
    ]
    for a, b, lo, hi, what in press_fits:
        iv = bg.intersection_volume(a, b)
        ok = lo <= iv <= hi
        print(f"  {a.name:22s} x {b.name:22s} = {iv:10.6f} mm3  [{'PRESS-FIT OK' if ok else 'FAIL'}: {what}]")
        assert ok, f"Crush-rib interference out of range for {a.name} x {b.name}: {iv:.4f} mm3"
    print(f"  bond line: coaster top z={COASTER_TOP:.2f} -> drum foot / bedplate z={CAB_BOT:.2f} "
          f"(VHB 4910 1.00 mm nominal, {VHB_BOND:.2f} mm compressed); pad gap over flange = "
          f"{PAD_BOT - (MOV_BASE + 3.0):.2f} mm")

    masses = []
    for obj in (cab, neck, bloom, platter, arm):
        vol, cen = volume_and_centroid(obj)
        masses.append((obj.name, vol / 1000.0 * PLA_EFFECTIVE_DENSITY, cen))
    masses.append(("acacia_coaster", 51.0, Vector((0.0, 0.0, COASTER_TOP - 5.0))))
    masses.append(("movement_18n", 45.0, Vector((MX, MY, 0.5 * (MOV_BASE + MOV_TOP)))))
    masses.append(("chrome_ball_6.35", 1.05, volume_and_centroid(ball)[1]))
    m_tot = sum(m for _, m, _ in masses)
    cg = sum((c * m for _, m, c in masses), Vector((0.0, 0.0, 0.0))) / m_tot
    zs = [(bloom.matrix_world @ v.co).z for v in bloom.data.vertices]
    ys = [(bloom.matrix_world @ v.co).y for v in bloom.data.vertices]
    print("-" * 78)
    for name, m, c in masses:
        print(f"  mass {name:22s} {m:7.1f} g  centroid=({c.x:6.1f}, {c.y:6.1f}, {c.z:6.1f})")
    print(f"  ASSEMBLY: total={m_tot:.1f} g  CG=({cg.x:.1f}, {cg.y:.1f}, {cg.z - COASTER_BOT:.1f}) mm above table  "
          f"height={max(zs) - COASTER_BOT:.1f} mm  horn reach y_min={min(ys):.1f} mm  "
          f"plinth tipping margin={50.0 - math.hypot(cg.x, cg.y):.1f} mm")

    exports = [
        (bg.make_slice_ready_copy(cab, "slice_cab", flip_x_180=True), "cabinet_drum.stl"),
        (bg.make_slice_ready_copy(neck, "slice_neck", flip_x_180=False), "swan_neck.stl"),
        (bg.make_slice_ready_copy(bloom_local, "slice_bloom", flip_x_180=True), "morning_glory_bloom.stl"),
        (bg.make_slice_ready_copy(platter, "slice_platter", flip_x_180=True), "record_platter.stl"),
        (bg.make_slice_ready_copy(arm, "slice_arm", flip_x_180=True), "tonearm.stl"),
    ]
    for obj, fname in exports:
        bg.export_single_stl(obj, os.path.join(OUT, fname))
    for obj, _ in exports:
        bpy.data.objects.remove(obj, do_unlink=True)
    for obj in [bloom_local] + list(hw.values()):
        bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, "model.stl"), export_selected_objects=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "model.blend"))
    print("ALL MORNING-GLORY GRAMOPHONE v4 EXPORTS & BOOLEAN CHECKS PASSED.")

    # ==========================================================================
    # Ipomoea Edition (v4.3): 5-star violet corolla + clip-on heart leaf on the shared drum / neck / record / arm.
    # Audit tags are IPO-* so the classic 19 PASS / 3 PRESS-FIT counts stay comparable run to run.
    # ==========================================================================
    ipo_local = build_bloom_local("ipomoea")
    ipo = ipo_local.copy()
    ipo.data = ipo_local.data.copy()
    ipo.name = "ipomoea_bloom"
    bpy.context.collection.objects.link(ipo)
    ipo.data.transform(Matrix.Translation(shoulder_pt + t_end * 0.20) @ Matrix.Rotation(NECK_TILT, 4, "X"))
    leaf = build_heart_leaf_clip()
    print("=" * 78)
    print("IPOMOEA EDITION AUDIT (5-star corolla + heart-leaf clip on the shared drum / neck / record / tonearm)")
    print("=" * 78)
    for a, b in [(cab, ipo), (platter, ipo), (arm, ipo), (cab, leaf), (platter, leaf), (arm, leaf), (ipo, leaf),
                 (ball, ipo), (ball, leaf)]:
        iv = bg.intersection_volume(a, b)
        print(f"  {a.name:22s} x {b.name:22s} = {iv:10.6f} mm3  [{'IPO-PASS' if iv < 1e-3 else 'FAIL'}]")
        assert iv < 1e-3, f"Collision {a.name} vs {b.name}: {iv:.4f} mm3"
    for a, b, lo, hi, what in [
            (ipo, neck, 0.05, 8.0, f"horn socket: 3 crush ribs, crest r={BLOOM_SOCKET_IN_R - RIB_DEPTH_LARGE:.2f} "
                                   f"on spigot r=10.60"),
            (leaf, neck, 3.0, 30.0, f"leaf C-clip: {360.0 - LEAF_OPEN_DEG:.0f}-deg wrap, ring r={LEAF_RING_IN_R:.2f} "
                                    f"on neck r=8.50")]:
        iv = bg.intersection_volume(a, b)
        ok = lo <= iv <= hi
        print(f"  {a.name:22s} x {b.name:22s} = {iv:10.6f} mm3  [{'IPO-FIT OK' if ok else 'FAIL'}: {what}]")
        assert ok, f"Fit out of range for {a.name} x {b.name}: {iv:.4f} mm3"
    # Steepest inner-surface meridional slope = the overhang a mouth-down print sees (must stay <= 45 deg).
    worst = 0.0
    for i in range(240):
        th = 2.0 * math.pi * i / 240
        for kz in range(1, 220):
            z = BLOOM_SOCKET_LEN + BLOOM_FLARE_LEN * kz / 220.0
            worst = max(worst, abs(ipo_ri(th, z + 0.05) - ipo_ri(th, z - 0.05)) / 0.1)
    print(f"  ipomoea inner-surface max meridional slope = {worst:.3f} "
          f"({math.degrees(math.atan(worst)):.1f} deg; support-free limit 45 deg)")
    assert worst <= 1.0, "Ipomoea limb too open for a support-free mouth-down print"
    for obj in (ipo, leaf):
        vol, _ = volume_and_centroid(obj)
        print(f"  mass {obj.name:22s} {vol / 1000.0 * PLA_EFFECTIVE_DENSITY:7.1f} g")
    ipo_exports = [(bg.make_slice_ready_copy(ipo_local, "slice_ipo", flip_x_180=True), "ipomoea_bloom.stl"),
                   (bg.make_slice_ready_copy(leaf, "slice_leaf", flip_x_180=False), "heart_leaf_clip.stl")]
    for obj, fname in ipo_exports:
        bg.export_single_stl(obj, os.path.join(OUT, fname))
    for obj, _ in ipo_exports:
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.objects.remove(ipo_local, do_unlink=True)
    bpy.data.objects.remove(bloom, do_unlink=True)        # the classic horn is already saved in model.blend
    for obj, nm in ((cab, "ipo_cabinet_drum"), (neck, "ipo_swan_neck"), (platter, "ipo_record_platter"),
                    (arm, "ipo_tonearm"), (ball, "ipo_chrome_ball")):
        obj.name = nm
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, "model_ipomoea.stl"), export_selected_objects=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "model_ipomoea.blend"))
    print("IPOMOEA EDITION EXPORTS & CHECKS PASSED.")


if __name__ == "__main__":
    main()
