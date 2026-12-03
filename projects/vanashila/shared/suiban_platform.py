#!/usr/bin/env python3
"""Shared VanaShila Compact Shelf (154 x 144 mm) Suiban Tray & Capillary Moss Basket Library.

Used by all VanaShila Compact Shelf SKUs (SKU 01 Pushkarini Gate, future SKU 02 Classical Arch, etc.):
  - `build_suiban_slate_tray()`: Watertight hand-cleft fractured-slate reflecting water basin
    with internal MAX water-step mark, keyed lift-out ruin locator lugs, and 4x Ø10 mm silicone
    foot recesses (ready for `tools/maker_mark.py` bottom subtractive deboss).
  - `build_capillary_moss_basket()`: Parametric snap-in perforated honeycomb capillary basket
    with bottom cotton-wick pass-through ports and 45°-chamfered zero-support aeration slots.
"""

import math
from typing import List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Vector, noise

# =============================================================================
# SHARED VANASHILA COMPACT SHELF PLATFORM CONSTANTS (mm)
# =============================================================================
TRAY_W = 159.0          # Outer nominal X width (includes deep 3-4 mm chiseled basalt rock facets!)
TRAY_D = 149.0          # Outer nominal Y depth
TRAY_H = 21.5           # Nominal outer rim height (jagged rock lip undulates 19.2..22.8 mm)
TRAY_FLOOR_Z = 2.60     # Solid watertight floor (13 layers @ 0.20 mm)
TRAY_WALL_T = 8.10      # Nominal chiseled basalt wall (min >= 3.9 mm watertight even in deepest cleft!)
TRAY_INNER_HX = 0.5 * TRAY_W - TRAY_WALL_T   # 71.4 mm -> 142.8 mm inner water width (UNCHANGED!)
TRAY_INNER_HY = 0.5 * TRAY_D - TRAY_WALL_T   # 66.4 mm -> 132.8 mm inner water depth (UNCHANGED!)
MAX_WATER_Z = 14.60     # Carved inner MAX water line (12.0 mm water depth, ~130 mL)

# Keyed floor alignment lugs registering any Compact Shelf ruin plinth cleanly on Z = TRAY_FLOOR_Z
TRAY_LUG_CENTERS = ((-30.0, 12.0), (+30.0, 12.0))
TRAY_LUG_BASE_X = 12.0
TRAY_LUG_BASE_Y = 8.4
TRAY_LUG_TOP_X = 8.4
TRAY_LUG_TOP_Y = 4.8
TRAY_LUG_H = 3.4        # Rises from Z=2.60 to Z=6.00 (slope ~28 deg -> 0 overhangs!)

# Underside Ø10 mm silicone bumper foot recesses (0.40 mm = 2 crisp layers; leaves 2.20 mm watertight floor!)
FOOT_CENTERS = ((-60.0, -55.0), (+60.0, -55.0), (-60.0, +55.0), (+60.0, +55.0))
FOOT_RECESS_R = 5.20    # Ø10.40 mm drop-in for Ø10.0 x 2.0 mm silicone pads
FOOT_RECESS_DEPTH = 0.40


def finalize_bmesh_to_obj(bm: bmesh.types.BMesh, name: str) -> bpy.types.Object:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def clean_mesh_obj(obj: bpy.types.Object, merge_dist: float = 1e-5) -> None:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if merge_dist > 0.0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_bool(target_obj: bpy.types.Object, cutter_obj: bpy.types.Object, operation: str = "DIFFERENCE") -> None:
    bpy.context.view_layer.update()
    mod = target_obj.modifiers.new(name=f"Bool_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def seat_z_zero(obj: bpy.types.Object) -> float:
    bpy.context.view_layer.update()
    zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    zmin = min(zs)
    if abs(zmin) > 1e-6:
        for v in obj.data.vertices:
            v.co.z -= zmin
        obj.data.update()
    return zmin


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, name: str) -> bpy.types.Object:
    bm = bmesh.new()
    v000 = bm.verts.new((x0, y0, z0))
    v100 = bm.verts.new((x1, y0, z0))
    v110 = bm.verts.new((x1, y1, z0))
    v010 = bm.verts.new((x0, y1, z0))
    v001 = bm.verts.new((x0, y0, z1))
    v101 = bm.verts.new((x1, y0, z1))
    v111 = bm.verts.new((x1, y1, z1))
    v011 = bm.verts.new((x0, y1, z1))
    bm.faces.new((v000, v010, v110, v100))
    bm.faces.new((v001, v101, v111, v011))
    bm.faces.new((v000, v100, v101, v001))
    bm.faces.new((v100, v110, v111, v101))
    bm.faces.new((v110, v010, v011, v111))
    bm.faces.new((v010, v000, v001, v011))
    return finalize_bmesh_to_obj(bm, name)


def make_frustum_box(
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    bx: float,
    by: float,
    tx: float,
    ty: float,
    name: str,
) -> bpy.types.Object:
    """Truncated rectangular pyramid (zero-support tapered key / socket)."""
    bm = bmesh.new()
    hbx, hby = 0.5 * bx, 0.5 * by
    htx, hty = 0.5 * tx, 0.5 * ty
    b = [
        bm.verts.new((cx - hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy + hby, z0)),
        bm.verts.new((cx - hbx, cy + hby, z0)),
    ]
    t = [
        bm.verts.new((cx - htx, cy - hty, z1)),
        bm.verts.new((cx + htx, cy - hty, z1)),
        bm.verts.new((cx + htx, cy + hty, z1)),
        bm.verts.new((cx - htx, cy + hty, z1)),
    ]
    bm.faces.new((b[0], b[3], b[2], b[1]))
    bm.faces.new((t[0], t[1], t[2], t[3]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], t[j], t[i]))
    return finalize_bmesh_to_obj(bm, name)


def make_cyl(loc: Tuple[float, float, float], r: float, depth: float, segs: int = 32, name: str = "TmpCyl") -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=depth)
    obj = finalize_bmesh_to_obj(bm, name)
    obj.location = loc
    bpy.context.view_layer.update()
    # Bake location into mesh vertices for deterministic Exact Booleans
    for v in obj.data.vertices:
        v.co += Vector(loc)
    obj.location = (0.0, 0.0, 0.0)
    obj.data.update()
    return obj


def _rect_perimeter_pts(hx: float, hy: float, corner_ch: float, nx: int, ny: int) -> List[Tuple[float, float, float, float]]:
    """Return CCW perimeter points `(x, y, nx_out, ny_out)` around a chamfered rectangle."""
    pts: List[Tuple[float, float, float, float]] = []
    # Bottom edge (-Y)
    for i in range(nx):
        t = i / float(nx)
        x = (-hx + corner_ch) + t * (2.0 * (hx - corner_ch))
        pts.append((x, -hy, 0.0, -1.0))
    # BR chamfer
    pts.append((hx - corner_ch, -hy, 0.7071, -0.7071))
    # Right edge (+X)
    for i in range(ny):
        t = i / float(ny)
        y = (-hy + corner_ch) + t * (2.0 * (hy - corner_ch))
        pts.append((hx, y, 1.0, 0.0))
    # TR chamfer
    pts.append((hx, hy - corner_ch, 0.7071, 0.7071))
    # Top edge (+Y)
    for i in range(nx):
        t = i / float(nx)
        x = (hx - corner_ch) - t * (2.0 * (hx - corner_ch))
        pts.append((x, hy, 0.0, 1.0))
    # TL chamfer
    pts.append((-hx + corner_ch, hy, -0.7071, 0.7071))
    # Left edge (-X)
    for i in range(ny):
        t = i / float(ny)
        y = (hy - corner_ch) - t * (2.0 * (hy - corner_ch))
        pts.append((-hx, y, -1.0, 0.0))
    # BL chamfer
    pts.append((-hx, -hy + corner_ch, -0.7071, -0.7071))
    return pts


def _jagged_basalt_raw(x: float, y: float, z: float, hx_out: float, hy_out: float) -> float:
    """Bold hand-quarried split-basalt rock facet displacement (deep angular strata, Voronoi clefts & chipped corners!).

    Returns raw outward/inward offset in mm (strictly bottom-up slope-clamped <= 38° during ring construction!).
    """
    # 1. Macro irregular quarried-slab edge undulation (breaks ruler-straight silhouette even near bottom!)
    slab_wave = (
        1.15 * noise.noise(Vector((x * 0.028 + 2.1, y * 0.028 - 4.7, 1.3)))
        + 0.65 * noise.noise(Vector((x * 0.075 - 8.3, y * 0.075 + 3.2, 5.7)))
    )

    # 2. Bold angular Voronoi cleaved basalt rock facets (stretched horizontally like split slate/basalt!)
    v_dists, v_pts = noise.voronoi(Vector((x * 0.068 + 1.9, y * 0.068 - 2.4, z * 0.14 + 0.7)))
    # Cell-constant flat facet height from hashed Voronoi cell center -> crisp angular rock planes!
    c0 = v_pts[0]
    cell_step = math.sin(c0.x * 12.9898 + c0.y * 78.233 + c0.z * 37.719)
    cell_step = (cell_step * 43758.5453) % 1.0  # [0..1]
    facet_plane = (cell_step - 0.52) * 3.1      # [-1.6..+1.5 mm] bold stepped rock facets!
    # Crisp angular crack crease where two Voronoi rock faces meet (d1 - d0 near 0)
    edge_gap = max(0.0, v_dists[1] - v_dists[0])
    fracture_notch = -1.25 * max(0.0, 1.0 - edge_gap / 0.24)

    # 3. Secondary fine slate cleavage shelves (anisotropic horizontal shale layers)
    strata_raw = noise.noise(Vector((x * 0.045 - 5.1, y * 0.045 + 7.3, z * 0.34 + 2.8)))
    # Quantize slightly to produce sharp chiseled cleavage ledges rather than soft ripples
    strata_ledge = 1.05 * math.tanh(2.4 * strata_raw)

    # 4. Natural slight inward batter & chipped upper corners (retreating rock ledges -> 0° overhang!)
    t_h = max(0.0, min(1.0, z / TRAY_H))
    batter = -1.15 * (t_h ** 1.35)
    # Corner proximity chipping (breaks sharp 90° CAD box corners into rugged quarried basalt!)
    dx_c = hx_out - abs(x)
    dy_c = hy_out - abs(y)
    d_corner = math.hypot(max(0.0, dx_c), max(0.0, dy_c))
    corner_chip = 0.0
    if d_corner < 14.0 and z > 3.5:
        cf = (1.0 - d_corner / 14.0) * min(1.0, (z - 3.5) / 14.0)
        c_noise = 0.55 + 0.45 * noise.noise(Vector((x * 0.18, y * 0.18, z * 0.22)))
        corner_chip = -2.2 * cf * c_noise

    # Micro rough-hewn basalt grain
    micro = 0.32 * noise.noise(Vector((x * 0.26 + 3.4, y * 0.26 - 6.1, z * 0.30)))

    # Keep Z <= 0.8 flat-edged except gentle macro slab wave so bed adhesion stays rock-solid
    if z <= 0.70:
        return max(-1.2, min(1.2, 0.55 * slab_wave))

    fade = min(1.0, (z - 0.70) / 2.2)
    raw = 0.55 * slab_wave + fade * (0.45 * slab_wave + facet_plane + fracture_notch + strata_ledge + batter + corner_chip + micro)
    # Clamp strictly so watertight basin wall NEVER drops below 3.8 mm AND corners never fold over the top rim!
    min_d = -2.20 if d_corner < 7.5 else -3.95
    return max(min_d, min(2.25, raw))


def build_suiban_slate_tray(name: str = "suiban_slate_tray") -> bpy.types.Object:
    """Build watertight hand-quarried jagged split-basalt Suiban reflecting tray (Option A Chiseled Slab).

    - Exterior features bold 3-4 mm angular split-basalt rock facets, Voronoi fracture seams,
      chipped corners, and an irregular jagged stone lip (bottom-up slope-clamped <= 38° -> 0 supports!).
    - Inner basin walls & floor stay smooth & watertight (>= 3.9 mm min wall, MAX step at Z=14.6 mm).
    - Floor carries twin tapered locator lugs; underside carries 4x Ø10.4x0.4 mm silicone foot recesses
      and flat central quad for `tools/maker_mark.py`.
    """
    hx_out, hy_out = 0.5 * TRAY_W, 0.5 * TRAY_D
    hx_in, hy_in = TRAY_INNER_HX, TRAY_INNER_HY
    nx, ny = 96, 88

    outer_base = _rect_perimeter_pts(hx_out, hy_out, corner_ch=2.6, nx=nx, ny=ny)
    inner_base = _rect_perimeter_pts(hx_in, hy_in, corner_ch=1.2, nx=nx, ny=ny)
    n_p = len(outer_base)
    assert len(inner_base) == n_p

    # High-res vertical levels (~0.88 mm spacing) for sharp angular split-stone facets
    z_out_levels = [0.0, 0.65] + [1.5 + (TRAY_H - 1.5) * k / 22.0 for k in range(23)]
    n_z = len(z_out_levels)

    # Compute jagged hand-split stone top lip height per perimeter station (19.3..22.6 mm) FIRST so actual ring dz is exact!
    top_z_out: List[float] = []
    top_z_in: List[float] = []
    for i, (x, y, nxo, nyo) in enumerate(outer_base):
        vd, vp = noise.voronoi(Vector((x * 0.055 + 4.2, y * 0.055 - 1.7, 3.3)))
        c0 = vp[0]
        h_cell = ((math.sin(c0.x * 19.3 + c0.y * 41.7) * 43758.5) % 1.0) - 0.5
        notch = -0.95 * max(0.0, 1.0 - max(0.0, vd[1] - vd[0]) / 0.22)
        wave = 0.75 * noise.noise(Vector((x * 0.04 + 1.1, y * 0.04 + 6.4, 2.2)))
        z_lip = max(19.2, min(22.6, TRAY_H + 1.35 * h_cell + notch + wave))
        top_z_out.append(z_lip)
        top_z_in.append(max(19.2, min(21.4, TRAY_H - 0.35 + 0.45 * wave + 0.35 * h_cell)))

    # Precompute exact per-vertex Z and raw displacement, then enforce 3-neighbor bottom-up <= 36° support cone clamp!
    z_grid = [[0.0] * n_p for _ in range(n_z)]
    disp_grid = [[0.0] * n_p for _ in range(n_z)]
    for zi, z in enumerate(z_out_levels):
        t_top = max(0.0, (zi - (n_z - 5)) / 4.0) if zi >= n_z - 5 else 0.0
        for i, (x, y, nxo, nyo) in enumerate(outer_base):
            pz = z + t_top * (top_z_out[i] - TRAY_H)
            z_grid[zi][i] = pz
            d_val = _jagged_basalt_raw(x, y, pz, hx_out, hy_out)
            if zi == 0:
                d_val -= 0.65  # Crisp 0.65 mm x 45° bed chamfer
            disp_grid[zi][i] = d_val

    tan_max = math.tan(math.radians(35.0))
    for zi in range(1, n_z):
        for i in range(n_p):
            il, ir = (i - 1) % n_p, (i + 1) % n_p
            dz_min = max(0.25, min(
                z_grid[zi][i] - z_grid[zi - 1][i],
                z_grid[zi][i] - z_grid[zi - 1][il],
                z_grid[zi][i] - z_grid[zi - 1][ir],
            ))
            # 3-neighbor support cone guarantees EVERY triangulated quad diagonal stays <= 42° overhang!
            sup = disp_grid[zi - 1][i] if zi == 1 else min(disp_grid[zi - 1][il], disp_grid[zi - 1][i], disp_grid[zi - 1][ir])
            max_out = (z_grid[1][i] - z_grid[0][i]) * 0.98 if zi == 1 else dz_min * tan_max
            if disp_grid[zi][i] > sup + max_out:
                disp_grid[zi][i] = sup + max_out

    bm = bmesh.new()
    out_rings: List[List[bmesh.types.BMVert]] = []
    for zi in range(n_z):
        ring = []
        for i, (x, y, nxo, nyo) in enumerate(outer_base):
            disp = disp_grid[zi][i]
            px = x + nxo * disp
            py = y + nyo * disp
            ring.append(bm.verts.new((px, py, z_grid[zi][i])))
        out_rings.append(ring)

    # Vertical z-levels for inner smooth watertight wall (includes crisp 0.70 mm MAX waterline step at Z=14.6)
    inner_profile = [
        (TRAY_H, 0.0),
        (TRAY_H - 1.2, 0.0),
        (MAX_WATER_Z + 0.7, 0.0),
        (MAX_WATER_Z, -0.70),       # Crisp 45° inner MAX waterline indicator step!
        (TRAY_FLOOR_Z + 1.0, -0.70),
        (TRAY_FLOOR_Z, -1.70),      # 1.0 mm 45° inner fillet-chamfer at floor corner (watertight!)
    ]
    in_rings: List[List[bmesh.types.BMVert]] = []
    for r_idx, (iz, inset) in enumerate(inner_profile):
        ring = []
        for i, (x, y, nxi, nyi) in enumerate(inner_base):
            px = x + nxi * inset
            py = y + nyi * inset
            pz = top_z_in[i] if r_idx == 0 else iz
            ring.append(bm.verts.new((px, py, pz)))
        in_rings.append(ring)

    def _cap_planar_ring(
        ring: List[bmesh.types.BMVert],
        z_val: float,
        hx_c: float,
        hy_c: float,
        downward: bool,
    ) -> None:
        """Cap a chamfered-rect perimeter ring with a clean central quad (ZERO spoke pole at origin!)."""
        q0 = bm.verts.new((-hx_c, -hy_c, z_val))
        q1 = bm.verts.new((+hx_c, -hy_c, z_val))
        q2 = bm.verts.new((+hx_c, +hy_c, z_val))
        q3 = bm.verts.new((-hx_c, +hy_c, z_val))

        i_br = nx
        i_tr = nx + 1 + ny
        i_tl = 2 * nx + 2 + ny
        i_bl = len(ring) - 1

        def _add_face(verts: List[bmesh.types.BMVert]) -> None:
            bm.faces.new(verts if downward else list(reversed(verts)))

        _add_face([q0, q3, q2, q1])
        _add_face([q0, q1] + [ring[k] for k in range(i_br, -1, -1)])
        _add_face([q1, ring[i_br + 1], ring[i_br]])
        _add_face([q1, q2] + [ring[k] for k in range(i_tr, i_br, -1)])
        _add_face([q2, ring[i_tr + 1], ring[i_tr]])
        _add_face([q2, q3] + [ring[k] for k in range(i_tl, i_tr, -1)])
        _add_face([q3, ring[i_tl + 1], ring[i_tl]])
        _add_face([q3, q0] + [ring[k] for k in range(i_bl, i_tl, -1)])
        _add_face([q0, ring[0], ring[i_bl]])

    # Cap underside flat floor (Z = 0) with clean central quad containing all 4 feet & Maker's Mark!
    _cap_planar_ring(out_rings[0], 0.0, hx_c=68.0, hy_c=63.0, downward=True)

    # Stitch outer chiseled basalt wall quads
    for r in range(len(out_rings) - 1):
        ra, rb = out_rings[r], out_rings[r + 1]
        for i in range(n_p):
            j = (i + 1) % n_p
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))

    # Stitch jagged split-stone top rim with TWO sculpted mid-rim rock ridge loops (authentic hand-hewed ledge!)
    rim_a, rim_b = [], []
    for i in range(n_p):
        vo = out_rings[-1][i].co
        vi = in_rings[0][i].co
        # Outer split-rock bevel crest (35% from outer edge)
        ax, ay = 0.68 * vo.x + 0.32 * vi.x, 0.68 * vo.y + 0.32 * vi.y
        az = 0.65 * vo.z + 0.35 * vi.z + 0.45 * noise.noise(Vector((ax * 0.14, ay * 0.14, 2.3)))
        rim_a.append(bm.verts.new((ax, ay, az)))
        # Inner weathered rim step (72% toward inner wall)
        bx, by = 0.28 * vo.x + 0.72 * vi.x, 0.28 * vo.y + 0.72 * vi.y
        bz = 0.25 * vo.z + 0.75 * vi.z + 0.22 * noise.noise(Vector((bx * 0.18 + 5.0, by * 0.18, 4.1)))
        rim_b.append(bm.verts.new((bx, by, bz)))
    for i in range(n_p):
        j = (i + 1) % n_p
        bm.faces.new((out_rings[-1][i], out_rings[-1][j], rim_a[j], rim_a[i]))
        bm.faces.new((rim_a[i], rim_a[j], rim_b[j], rim_b[i]))
        bm.faces.new((rim_b[i], rim_b[j], in_rings[0][j], in_rings[0][i]))

    # Stitch inner basin walls descending to floor
    for r in range(len(in_rings) - 1):
        ra, rb = in_rings[r], in_rings[r + 1]
        for i in range(n_p):
            j = (i + 1) % n_p
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))

    # Cap inner watertight floor (Z = TRAY_FLOOR_Z) with clean central quad for floor lugs
    _cap_planar_ring(in_rings[-1], TRAY_FLOOR_Z, hx_c=46.0, hy_c=36.0, downward=False)

    tray = finalize_bmesh_to_obj(bm, name)

    # Union twin tapered floor locator lugs registering the ruin plinth
    for idx, (lx, ly) in enumerate(TRAY_LUG_CENTERS):
        lug = make_frustum_box(
            lx,
            ly,
            TRAY_FLOOR_Z - 0.6,
            TRAY_FLOOR_Z + TRAY_LUG_H,
            TRAY_LUG_BASE_X,
            TRAY_LUG_BASE_Y,
            TRAY_LUG_TOP_X,
            TRAY_LUG_TOP_Y,
            f"TmpTrayLug_{idx}",
        )
        apply_bool(tray, lug, "UNION")

    # Subtract 4x underside Ø10.4 x 0.8 mm silicone foot recesses
    for idx, (fx, fy) in enumerate(FOOT_CENTERS):
        foot_cut = make_cyl((fx, fy, 0.5 * FOOT_RECESS_DEPTH - 0.3), FOOT_RECESS_R, FOOT_RECESS_DEPTH + 0.6, segs=32, name=f"TmpFoot_{idx}")
        apply_bool(tray, foot_cut, "DIFFERENCE")

    clean_mesh_obj(tray)
    seat_z_zero(tray)
    return tray


def build_capillary_moss_basket(
    name: str,
    width_x: float,
    depth_y: float,
    height_z: float,
    wick_local_xy: Sequence[Tuple[float, float]],
    wall_t: float = 1.68,
    floor_t: float = 1.80,
    wick_hole_r: float = 3.10,
) -> bpy.types.Object:
    """Build a removable snap-in perforated capillary moss & plant basket.

    - Prints flat on Z=0 with zero supports (every side aeration slot has 45° diamond apex!).
    - Bottom has Ø6.2 mm wick pass-through ports + cross drainage ribs so roots stay aerated
      and loose substrate never falls into the reflecting water tray.
    """
    hx, hy = 0.5 * width_x, 0.5 * depth_y
    outer = make_box(-hx, hx, -hy, hy, 0.0, height_z, name)

    # Hollow interior cavity
    cav = make_box(-hx + wall_t, hx - wall_t, -hy + wall_t, hy - wall_t, floor_t, height_z + 1.0, "TmpBasketCav")
    apply_bool(outer, cav, "DIFFERENCE")

    # Bottom cotton-wick pass-through holes
    for idx, (wx, wy) in enumerate(wick_local_xy):
        wc = make_cyl((wx, wy, 0.5 * floor_t), wick_hole_r, floor_t + 2.0, segs=24, name=f"TmpWickPort_{idx}")
        apply_bool(outer, wc, "DIFFERENCE")

    # Side 45°-diamond aeration vents (strictly self-supporting <= 45°, zero supports!)
    slot_z_mid = floor_t + 0.52 * (height_z - floor_t)
    slot_half = min(2.2, 0.32 * (height_z - floor_t))

    def _diamond_prism_y(xc: float, zc: float, r: float, y_span: float, tag: str) -> bpy.types.Object:
        bm = bmesh.new()
        pts = [(xc, zc - r), (xc + r, zc), (xc, zc + r), (xc - r, zc)]
        vf = [bm.verts.new((px, -y_span, pz)) for px, pz in pts]
        vb = [bm.verts.new((px, +y_span, pz)) for px, pz in pts]
        bm.faces.new(list(reversed(vf)))
        bm.faces.new(vb)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
        return finalize_bmesh_to_obj(bm, tag)

    def _diamond_prism_x(yc: float, zc: float, r: float, x_span: float, tag: str) -> bpy.types.Object:
        bm = bmesh.new()
        pts = [(yc, zc - r), (yc + r, zc), (yc, zc + r), (yc - r, zc)]
        vl = [bm.verts.new((-x_span, py, pz)) for py, pz in pts]
        vr = [bm.verts.new((+x_span, py, pz)) for py, pz in pts]
        bm.faces.new(list(reversed(vl)))
        bm.faces.new(vr)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((vl[i], vl[j], vr[j], vr[i]))
        return finalize_bmesh_to_obj(bm, tag)

    # Cut evenly spaced diamond vents along X walls (front/back) and Y walls (left/right)
    nx_vents = max(1, int((width_x - 2 * wall_t - 4.0) // 9.0))
    for k in range(nx_vents):
        frac = (k + 0.5) / nx_vents - 0.5
        vx = frac * (width_x - 2 * wall_t - 6.0)
        apply_bool(outer, _diamond_prism_y(vx, slot_z_mid, slot_half, hy + 2.0, f"TmpVentY_{k}"), "DIFFERENCE")

    ny_vents = max(1, int((depth_y - 2 * wall_t - 4.0) // 9.0))
    for k in range(ny_vents):
        frac = (k + 0.5) / ny_vents - 0.5
        vy = frac * (depth_y - 2 * wall_t - 6.0)
        apply_bool(outer, _diamond_prism_x(vy, slot_z_mid, slot_half, hx + 2.0, f"TmpVentX_{k}"), "DIFFERENCE")

    clean_mesh_obj(outer)
    seat_z_zero(outer)
    return outer
