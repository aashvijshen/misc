import bpy
import bmesh
import json
import math
import os
from mathutils import Euler, Matrix, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(BASE_DIR, "previews")
OUT_PNG = os.path.join(PREVIEWS_DIR, "baya_carton_pack.png")
AUDIT_JSON = os.path.join(BASE_DIR, "carton_audit.json")

# 3-ply B-flute corrugated carton dimensions (mm) — exact AND laser-scanner ceil_cm = 0.900 kg <= 1.000 kg slab!
CARTON_OUTER_MM = (250.0, 150.0, 120.0)
WALL_MM = 3.0
INNER_MM = (
    CARTON_OUTER_MM[0] - 2.0 * WALL_MM,  # 244.0 mm
    CARTON_OUTER_MM[1] - 2.0 * WALL_MM,  # 144.0 mm
    CARTON_OUTER_MM[2] - 2.0 * WALL_MM,  # 114.0 mm
)
INNER_HALF_X = 0.5 * INNER_MM[0]  # 122.0
INNER_HALF_Y = 0.5 * INNER_MM[1]  # 72.0
TIER1_TOP_Z = 74.0
TIER2_TOP_Z = 106.0
TOP_LID_Z = 114.0
VOLUMETRIC_KG = round((CARTON_OUTER_MM[0] * CARTON_OUTER_MM[1] * CARTON_OUTER_MM[2]) / 1000.0 / 5000.0, 4)
CEIL_CM = [int(math.ceil(d / 10.0)) for d in CARTON_OUTER_MM]
CEIL_CM_VOL_KG = round((CEIL_CM[0] * CEIL_CM[1] * CEIL_CM[2]) / 5000.0, 4)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "NONE"


def import_stl_centered_xy_z0(stl_rel_path, name):
    path = os.path.join(BASE_DIR, stl_rel_path)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    mz = min(zs)
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= mz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def rotate_and_recenter_xy_z0(obj, euler_deg):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    rot = Euler([math.radians(a) for a in euler_deg], "XYZ").to_matrix()
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    mz = min(zs)
    for v in bm.verts:
        v.co.x -= cx
        v.co.y -= cy
        v.co.z -= mz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def world_bbox(obj):
    xs = [v.co.x + obj.location.x for v in obj.data.vertices]
    ys = [v.co.y + obj.location.y for v in obj.data.vertices]
    zs = [v.co.z + obj.location.z for v in obj.data.vertices]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def make_box(name, cx, cy, z0, sx, sy, sz, bevel_w=0.0, grid_subdiv=0):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if grid_subdiv > 0:
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=grid_subdiv, use_grid_fill=True)
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = (v.co.z + 0.5) * sz + z0
    if bevel_w > 0.0:
        outer_e = [
            e for e in bm.edges
            if all(abs(abs(v.co.x - cx) - 0.5 * sx) < 1e-3 or abs(abs(v.co.y - cy) - 0.5 * sy) < 1e-3 for v in e.verts)
            and any(abs(v.co.z - z0) < 1e-3 or abs(v.co.z - (z0 + sz)) < 1e-3 for v in e.verts)
        ]
        if outer_e:
            bmesh.ops.bevel(bm, geom=outer_e, offset=bevel_w, segments=2, affect="EDGES")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def make_cyl(name, cx, cy, z0, radius, height, segs=64):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=height
    )
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
        v.co.z += z0 + 0.5 * height
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def make_sphere(name, cx, cy, cz, radius, segs=32, rings=16):
    mesh = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    for v in bm.verts:
        v.co.x += cx
        v.co.y += cy
        v.co.z += cz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def apply_boolean(target, cutter, operation="DIFFERENCE"):
    mod = target.modifiers.new("Bool_" + cutter.name, "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)


def boolean_clash_mm3(oa, ob):
    dup = oa.copy()
    dup.data = oa.data.copy()
    bpy.context.collection.objects.link(dup)
    mod = dup.modifiers.new("ClashCheck", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = ob
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) > 0 else 0.0
    bm.free()
    bpy.data.objects.remove(dup, do_unlink=True)
    return round(vol, 6)


def make_vertical_draft_dilated_cutter(src_obj, name, xy_margin_mm, z_pad_mm, z_top_mm, voxel_mm=1.0):
    """Create a guaranteed manifold, undercut-free dilated vertical-draft cutter wrapping src_obj."""
    _, _, _, _, zmin, zmax = world_bbox(src_obj)
    span_z = max((z_top_mm + 4.0) - (zmin - z_pad_mm), 2.0)
    steps = max(4, int(math.ceil(span_z / 5.0)) + 2)
    # Punch EVEN zmin cleanly above z_top_mm so interior recessed bowls (like Plinth saucer) leave ZERO overhanging foam plug!
    z_top_lift = max((z_top_mm + 4.0) - zmin, 4.0)

    # 1) Finer voxel envelope (~0.2s) before vertical stamping so thin arch rims aren't clipped
    seed = src_obj.copy()
    seed.data = src_obj.data.copy()
    bpy.context.collection.objects.link(seed)
    rem0 = seed.modifiers.new("PreVoxel", "REMESH")
    rem0.mode = "VOXEL"
    rem0.voxel_size = max(0.75, voxel_mm * 0.85)
    bpy.context.view_layer.objects.active = seed
    bpy.ops.object.modifier_apply(modifier=rem0.name)

    bm = bmesh.new()
    src_bm = bmesh.new()
    src_bm.from_mesh(seed.data)
    loc = Vector(seed.location)
    base_verts = [v.co + loc for v in src_bm.verts]
    base_faces = [[v.index for v in f.verts] for f in src_bm.faces]
    src_bm.free()
    bpy.data.objects.remove(seed, do_unlink=True)

    # 2) Stamp cleanly upward from -z_pad_mm to z_top_mm + 2.5 (never clamp vertex Z flat!)
    for s in range(steps):
        frac = s / max(1, steps - 1)
        dz = -z_pad_mm + frac * (z_top_lift + z_pad_mm)
        idx_map = {}
        for i, co in enumerate(base_verts):
            idx_map[i] = bm.verts.new((co.x, co.y, co.z + dz))
        for f_inds in base_faces:
            try:
                bm.faces.new([idx_map[i] for i in f_inds])
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_mesh")
    cutter = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(cutter)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    # 3) Union via Voxel Remesh, inflate radially, then clean via second Voxel Remesh -> zero creases / zero clamped pancakes!
    rem1 = cutter.modifiers.new("Remesh1", "REMESH")
    rem1.mode = "VOXEL"
    rem1.voxel_size = voxel_mm
    bpy.context.view_layer.objects.active = cutter
    bpy.ops.object.modifier_apply(modifier=rem1.name)

    bm2 = bmesh.new()
    bm2.from_mesh(cutter.data)
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    for v in bm2.verts:
        n = v.normal
        # Smooth 3D inflation in XY + downward floor cushion so zero voxel pinch hits the real STL
        v.co.x += n.x * (xy_margin_mm + 0.25)
        v.co.y += n.y * (xy_margin_mm + 0.25)
        if n.z < -0.15:
            v.co.z += n.z * 0.85
    bm2.to_mesh(cutter.data)
    bm2.free()
    cutter.data.update()

    rem2 = cutter.modifiers.new("RemeshClean", "REMESH")
    rem2.mode = "VOXEL"
    rem2.voxel_size = max(0.75, voxel_mm * 0.85)
    bpy.context.view_layer.objects.active = cutter
    bpy.ops.object.modifier_apply(modifier=rem2.name)
    return cutter


def make_filled_nest_cutter(nest_obj, xy_margin_mm, z_top_mm):
    """Build a solid outer-silhouette cutter for the hollow woven nest (zero internal foam island)."""
    xs = [v.co.x + nest_obj.location.x for v in nest_obj.data.vertices]
    x_min, x_max = min(xs), max(xs)
    cy = nest_obj.location.y
    zs = [v.co.z + nest_obj.location.z for v in nest_obj.data.vertices]
    cz = 0.5 * (min(zs) + max(zs))

    n_bins = 28
    bins = [[] for _ in range(n_bins)]
    dx = (x_max - x_min) / n_bins
    for v in nest_obj.data.vertices:
        wx = v.co.x + nest_obj.location.x
        wy = v.co.y + nest_obj.location.y - cy
        wz = v.co.z + nest_obj.location.z - cz
        bi = min(n_bins - 1, max(0, int((wx - x_min) / dx)))
        bins[bi].append(math.hypot(wy, wz))

    bm = bmesh.new()
    segs = 48
    rings = []
    # Left end cap slightly expanded by xy_margin_mm
    for bi in range(n_bins):
        xc = x_min + (bi + 0.5) * dx
        if bi == 0:
            xc -= 0.5 * dx + xy_margin_mm
        elif bi == n_bins - 1:
            xc += 0.5 * dx + xy_margin_mm
        rmax = (max(bins[bi]) if bins[bi] else 20.0) + xy_margin_mm
        ring_v = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ring_v.append(bm.verts.new((xc, cy + rmax * math.cos(ang), cz + rmax * math.sin(ang))))
        rings.append(ring_v)

    for bi in range(n_bins - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[bi][s], rings[bi + 1][s], rings[bi + 1][sn], rings[bi][sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Vertical pull-out extension from equator Z=cz up to z_top_mm + 0.5
    solid_hull = bpy.data.objects.new("NestHullTemp", bpy.data.meshes.new("NestHullTemp_m"))
    bpy.context.collection.objects.link(solid_hull)
    bm.to_mesh(solid_hull.data)
    bm.free()
    solid_hull.data.update()

    cutter = make_vertical_draft_dilated_cutter(solid_hull, "Cut_Nest", xy_margin_mm=0.2, z_pad_mm=0.6, z_top_mm=z_top_mm, voxel_mm=1.0)
    bpy.data.objects.remove(solid_hull, do_unlink=True)
    return cutter


def make_bough_oriented():
    bough = import_stl_centered_xy_z0("baya_arch_bough.stl", "Packed_Bough")
    # Search angle giving ~204 x 69 footprint with U-spine on +Y
    best = None
    for deg in (110.0, 290.0):
        dup = bough.copy()
        dup.data = bough.data.copy()
        bpy.context.collection.objects.link(dup)
        rotate_and_recenter_xy_z0(dup, (0.0, 0.0, deg))
        x0, x1, y0, y1, _, _ = world_bbox(dup)
        mid_ys = [v.co.y for v in dup.data.vertices if abs(v.co.x) < 18.0]
        mean_mid_y = sum(mid_ys) / max(1, len(mid_ys))
        bpy.data.objects.remove(dup, do_unlink=True)
        if (x1 - x0) > 190.0 and mean_mid_y > 0.0:
            best = deg
            break
    if best is None:
        best = 290.0
    rotate_and_recenter_xy_z0(bough, (0.0, 0.0, best))
    return bough


def make_bird_flat():
    bird = import_stl_centered_xy_z0("baya_bird_body.stl", "Packed_BirdBody")
    # Find flat orientation (min_z <= 22.0 mm, lying cleanly sideways)
    best_rot = None
    best_h = 999.0
    for rz in range(0, 180, 7):
        for rx in (90.0, -90.0):
            bm = bmesh.new()
            bm.from_mesh(bird.data)
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((0, 0, math.radians(rz)), "XYZ").to_matrix())
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((math.radians(rx), 0, 0), "XYZ").to_matrix())
            zs = [v.co.z for v in bm.verts]
            h = max(zs) - min(zs)
            bm.free()
            if h < best_h:
                best_h = h
                best_rot = (rz, rx)
    rz, rx = best_rot
    rotate_and_recenter_xy_z0(bird, (0.0, 0.0, rz))
    rotate_and_recenter_xy_z0(bird, (rx, 0.0, 0.0))
    return bird


def make_bsdf_mat(name, color_rgba, roughness=0.5, metallic=0.0, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


def make_corrugated_carton_visual(hover_cutaway=True):
    """Build 3-ply B-flute corrugated box with open top flaps and low stepped front cutaway window."""
    objs = []
    # Bottom floor (Z = -3.0 .. 0.0)
    objs.append(make_box("CartonFloor", 0.0, 0.0, -WALL_MM, CARTON_OUTER_MM[0], CARTON_OUTER_MM[1], WALL_MM))
    # Rear wall (+Y = +74.5 .. +77.5, Z = 0 .. 120)
    objs.append(make_box("CartonWallBack", 0.0, INNER_HALF_Y + 0.5 * WALL_MM, 0.0, CARTON_OUTER_MM[0], WALL_MM, INNER_MM[2]))
    # Left & Right walls (step down gently on -Y half so Tier 1 stays visible inside)
    objs.append(make_box("CartonWallLeftBack", -(INNER_HALF_X + 0.5 * WALL_MM), 20.0, 0.0, WALL_MM, INNER_MM[1] - 40.0, INNER_MM[2]))
    objs.append(make_box("CartonWallLeftFront", -(INNER_HALF_X + 0.5 * WALL_MM), -52.0, 0.0, WALL_MM, 40.0, 42.0))
    objs.append(make_box("CartonWallRightBack", +(INNER_HALF_X + 0.5 * WALL_MM), 20.0, 0.0, WALL_MM, INNER_MM[1] - 40.0, INNER_MM[2]))
    objs.append(make_box("CartonWallRightFront", +(INNER_HALF_X + 0.5 * WALL_MM), -52.0, 0.0, WALL_MM, 40.0, 42.0))
    # Front cutaway sill (-Y = -77.5 .. -74.5, Z = 0 .. 42 so EPE bottom tray face clearly shows!)
    front_h = 42.0 if hover_cutaway else INNER_MM[2]
    objs.append(make_box("CartonWallFront", 0.0, -(INNER_HALF_Y + 0.5 * WALL_MM), 0.0, CARTON_OUTER_MM[0], WALL_MM, front_h))

    # 3 open hinged top flaps on back / left / right (+Y, -X, +X)
    flap_defs = [
        ("CartonFlapBack", (0.0, INNER_HALF_Y + 0.5 * WALL_MM, INNER_MM[2]), (CARTON_OUTER_MM[0], 72.0, WALL_MM), (-55.0, 0.0, 0.0), (0.0, 36.0, 0.0)),
        ("CartonFlapLeft", (-(INNER_HALF_X + 0.5 * WALL_MM), 0.0, INNER_MM[2]), (72.0, CARTON_OUTER_MM[1], WALL_MM), (0.0, -58.0, 0.0), (-36.0, 0.0, 0.0)),
        ("CartonFlapRight", (+(INNER_HALF_X + 0.5 * WALL_MM), 0.0, INNER_MM[2]), (72.0, CARTON_OUTER_MM[1], WALL_MM), (0.0, +58.0, 0.0), (+36.0, 0.0, 0.0)),
    ]
    for name, hinge, size, rot_deg, offset in flap_defs:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x = v.co.x * size[0] + offset[0]
            v.co.y = v.co.y * size[1] + offset[1]
            v.co.z = v.co.z * size[2] + 0.5 * WALL_MM
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix())
        for v in bm.verts:
            v.co += Vector(hinge)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(name + "_mesh")
        flap = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(flap)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        objs.append(flap)

    return objs


def setup_studio_render(objs_all):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1050
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = OUT_PNG

    # Warm cream studio cyclorama
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.86, 0.84, 0.80, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    # Seamless studio floor
    floor = make_box("StudioFloor", 0.0, 0.0, -5.0, 1400.0, 1400.0, 2.0)
    floor.data.materials.append(make_bsdf_mat("CycloramaMat", (0.88, 0.85, 0.80, 1.0), roughness=0.92))

    # Crisp 3-point studio lighting
    def add_area(name, loc, rot_deg, energy, size, color=(1.0, 0.98, 0.95)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        bpy.context.collection.objects.link(lo)

    add_area("KeyLight", (-220.0, -300.0, 480.0), (35.0, -10.0, -30.0), 22000.0, 280.0, (1.0, 0.97, 0.92))
    add_area("FillLight", (280.0, -240.0, 380.0), (45.0, 10.0, 40.0), 12000.0, 340.0, (0.92, 0.96, 1.0))
    add_area("TopPocketLight", (10.0, -80.0, 560.0), (12.0, 0.0, 0.0), 32000.0, 420.0, (1.0, 0.98, 0.95))
    add_area("RimLight", (40.0, 340.0, 440.0), (-45.0, 0.0, 180.0), 12000.0, 240.0, (1.0, 0.97, 0.92))

    # Steeper overhead 3/4 view with generous top breathing room so ALL 4 corners of EPE_Top_Lid_Pad & open flaps frame unclipped
    cam_data = bpy.data.cameras.new("PackCam")
    cam_data.lens = 39.0
    cam = bpy.data.objects.new("PackCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector((192.0, -482.0, 558.0))
    target = Vector((0.0, 6.0, 140.0))
    direction = (target - cam.location).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


def main():
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    reset_scene()

    # --------------------------------------------------------------------------
    # 1. POSE ALL SKU PARTS IN CLOSED SHIPPING COORDINATES (0 .. 114 mm)
    # --------------------------------------------------------------------------
    # Tier 1: Coaster (below Plinth), Plinth, Woven Nest, Small-parts quartet, Hardware kit
    coaster = make_cyl("Packed_AcaciaCoaster", -49.5, 0.0, 8.0, 50.0, 10.0, segs=72)
    plinth = import_stl_centered_xy_z0("acacia_pebble_plinth.stl", "Packed_Plinth")
    plinth.location = Vector((-49.5, 0.0, 20.0))

    nest = import_stl_centered_xy_z0("baya_woven_nest.stl", "Packed_Nest")
    rotate_and_recenter_xy_z0(nest, (0.0, 90.0, 0.0))  # 85.49 mm along X, 64.55 mm along Y/Z
    nest.location = Vector((+68.5, 0.0, 8.5))

    plaque = import_stl_centered_xy_z0("baya_custom_plaque.stl", "Packed_Plaque")
    plaque.location = Vector((+49.5, -53.5, 66.5))

    belly = import_stl_centered_xy_z0("baya_bird_belly.stl", "Packed_Belly")
    belly.location = Vector((+68.0, -53.5, 66.5))

    beak = import_stl_centered_xy_z0("baya_bird_beak.stl", "Packed_Beak")
    rotate_and_recenter_xy_z0(beak, (0.0, 90.0, 0.0))  # lie 9.35 mm along X -> Z height = 5.85 mm
    beak.location = Vector((+82.5, -53.5, 66.5))

    import sys
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    from build_baya_nest_lamp import build_baya_eye_pin_local
    eye_l = build_baya_eye_pin_local("Packed_EyePin_L")
    eye_r = build_baya_eye_pin_local("Packed_EyePin_R")
    eye_l.location = Vector((+93.0, -53.5, 66.5))
    eye_r.location = Vector((+99.5, -53.5, 66.5))

    # Rear hardware baggie (3x Ø16 steel balls + Brass M4 hardware stem)
    ball0 = make_sphere("Packed_SteelBall_0", +50.0, +53.5, 64.5, 8.0)
    ball1 = make_sphere("Packed_SteelBall_1", +67.0, +53.5, 64.5, 8.0)
    ball2 = make_sphere("Packed_SteelBall_2", +84.0, +53.5, 64.5, 8.0)
    brass_rod = make_cyl("Packed_BrassRod", 0.0, 0.0, 0.0, 2.2, 16.0, segs=24)
    rotate_and_recenter_xy_z0(brass_rod, (90.0, 0.0, 0.0))
    brass_rod.location = Vector((+97.5, +53.5, 60.5))

    # Tier 2: Arch Bough, Nest Cap, Bird Body, USB-C LED Puck
    bough = make_bough_oriented()
    bough.location = Vector((0.0, +27.0, 87.5))  # Z = 87.5 .. 101.39

    cap = import_stl_centered_xy_z0("baya_nest_cap.stl", "Packed_Cap")
    cap.location = Vector((+8.0, -34.5, 75.5))  # Z = 75.5 .. 105.5 (8.5 mm clear under EPE_TopLid)

    puck = make_cyl("Packed_USBC_Puck", -56.0, -42.5, 77.5, 18.5, 28.0, segs=64)  # Z = 77.5 .. 105.5

    bird = make_bird_flat()
    bird.location = Vector((+62.3, -43.2, 83.8))  # Z = 83.8 .. ~105.3

    tier1_items = [coaster, plinth, nest, plaque, belly, beak, eye_l, eye_r, ball0, ball1, ball2, brass_rod]
    tier2_items = [bough, cap, puck, bird]
    all_items = tier1_items + tier2_items

    # --------------------------------------------------------------------------
    # 2. CARVE DIE-CUT EPE FOAM TRAYS + TOP PAD (CLOSED STATE 0 .. 114 mm)
    # --------------------------------------------------------------------------
    epe_t1 = make_box("EPE_Tier1_Lower", 0.0, 0.0, 0.0, INNER_MM[0], INNER_MM[1], TIER1_TOP_Z, bevel_w=0.0, grid_subdiv=8)
    epe_t2 = make_box("EPE_Tier2_Upper", 0.0, 0.0, TIER1_TOP_Z, INNER_MM[0], INNER_MM[1], TIER2_TOP_Z - TIER1_TOP_Z, bevel_w=0.0, grid_subdiv=12)
    epe_lid = make_box("EPE_Top_Lid_Pad", 0.0, 0.0, TIER2_TOP_Z, INNER_MM[0], INNER_MM[1], TOP_LID_Z - TIER2_TOP_Z, bevel_w=0.8)

    # Stepped Tier-1 cavities
    t1_cutters = [
        # Stepped Coaster well + upper Plinth pebble pocket + finger notches
        make_cyl("Cut_Coaster", -49.5, 0.0, 6.8, 51.2, 13.0, segs=64),
        make_vertical_draft_dilated_cutter(plinth, "Cut_Plinth", xy_margin_mm=1.2, z_pad_mm=1.2, z_top_mm=TIER1_TOP_Z, voxel_mm=0.9),
        make_cyl("Cut_PlinthNotchL", -109.5, 0.0, 25.0, 7.8, 54.0, segs=24),
        make_cyl("Cut_PlinthNotchR", +11.0, 0.0, 25.0, 7.8, 54.0, segs=24),
        # Woven Nest solid contoured cradle + Y thumb notches (cleanly inside outer EPE walls)
        make_filled_nest_cutter(nest, xy_margin_mm=1.2, z_top_mm=TIER1_TOP_Z),
        make_cyl("Cut_NestNotchF", +68.5, -32.0, 41.0, 8.5, 38.0, segs=24),
        make_cyl("Cut_NestNotchB", +68.5, +32.0, 41.0, 8.5, 38.0, segs=24),
        # Tier-1 Front Small-Parts pocket (Plaque + Belly + Beak + Eye pins)
        make_box("Cut_SmallParts", +71.0, -53.5, 65.2, 72.0, 15.0, TIER1_TOP_Z - 63.0, bevel_w=1.8),
        # Tier-1 Rear Hardware pocket (3x Ø16 balls + M4 Brass Rod)
        make_box("Cut_Hardware", +73.5, +53.5, 55.2, 63.0, 19.0, TIER1_TOP_Z - 53.0, bevel_w=1.8),
    ]
    for c in t1_cutters:
        apply_boolean(epe_t1, c, "DIFFERENCE")
        bpy.data.objects.remove(c, do_unlink=True)

    # Stepped Tier-2 cavities (include thumb notch BEFORE Voxel clean of Cut_Bough -> guaranteed nm=0, bd=0!)
    cut_bough = make_vertical_draft_dilated_cutter(bough, "Cut_Bough", xy_margin_mm=1.35, z_pad_mm=1.2, z_top_mm=TIER2_TOP_Z, voxel_mm=0.9)
    scoop_b = make_cyl("Cut_BoughNotchTemp", 0.0, +58.5, 95.0, 7.5, 18.0, segs=24)
    apply_boolean(cut_bough, scoop_b, "UNION")
    bpy.data.objects.remove(scoop_b, do_unlink=True)
    rem_cb = cut_bough.modifiers.new("RemeshScoop", "REMESH")
    rem_cb.mode = "VOXEL"
    rem_cb.voxel_size = 0.80
    bpy.context.view_layer.objects.active = cut_bough
    bpy.ops.object.modifier_apply(modifier=rem_cb.name)

    t2_cutters = [
        make_vertical_draft_dilated_cutter(bird, "Cut_Bird", xy_margin_mm=1.25, z_pad_mm=1.1, z_top_mm=TIER2_TOP_Z, voxel_mm=0.85),
        make_cyl("Cut_Cap", +8.0, -34.5, 74.8, 27.8, TIER2_TOP_Z - 72.0, segs=61),
        make_cyl("Cut_CapNotchF", +8.0, -59.0, 88.0, 7.5, 22.0, segs=29),
        make_cyl("Cut_Puck", -56.0, -42.5, 76.7, 19.7, TIER2_TOP_Z - 74.0, segs=53),
        make_cyl("Cut_PuckNotchF", -56.0, -59.0, 88.0, 7.5, 22.0, segs=29),
        cut_bough,
    ]
    for c in t2_cutters:
        bm_chk_c = bmesh.new()
        bm_chk_c.from_mesh(c.data)
        cnm = sum(1 for e in bm_chk_c.edges if not e.is_manifold)
        cbd = sum(1 for e in bm_chk_c.edges if e.is_boundary)
        bm_chk_c.free()
        apply_boolean(epe_t2, c, "DIFFERENCE")
        bm_chk_t = bmesh.new()
        bm_chk_t.from_mesh(epe_t2.data)
        tnm = sum(1 for e in bm_chk_t.edges if not e.is_manifold)
        tbd = sum(1 for e in bm_chk_t.edges if e.is_boundary)
        bm_chk_t.free()
        print(f"T2_STEP {c.name}: cutter=({cnm},{cbd}) -> tray=({tnm},{tbd})")
        bpy.data.objects.remove(c, do_unlink=True)

    # Closed shipping carton shell purely for outer clash check
    closed_box_outer = make_box("BoxOuterTemp", 0.0, 0.0, -WALL_MM, CARTON_OUTER_MM[0], CARTON_OUTER_MM[1], CARTON_OUTER_MM[2])
    closed_box_inner = make_box("BoxInnerTemp", 0.0, 0.0, 0.0, INNER_MM[0], INNER_MM[1], INNER_MM[2])
    apply_boolean(closed_box_outer, closed_box_inner, "DIFFERENCE")
    bpy.data.objects.remove(closed_box_inner, do_unlink=True)

    # --------------------------------------------------------------------------
    # 3. EXACT CLOSED-STATE BOOLEAN CLASH VERIFICATION & PACK METRICS
    # --------------------------------------------------------------------------
    clashes = {}
    epe_shells = [("EPE_Tier1", epe_t1), ("EPE_Tier2", epe_t2), ("EPE_TopLid", epe_lid), ("CartonShell", closed_box_outer)]
    for item in all_items:
        for s_name, s_obj in epe_shells:
            clashes[f"{item.name} ∩ {s_name}"] = boolean_clash_mm3(item, s_obj)

    pairwise_checks = [
        (coaster, plinth), (plinth, nest), (nest, plaque), (nest, belly), (nest, beak),
        (nest, eye_l), (nest, eye_r), (eye_l, eye_r), (eye_l, beak), (eye_r, beak),
        (nest, ball0), (nest, ball1), (nest, ball2), (nest, brass_rod),
        (plaque, belly), (belly, beak), (ball0, ball1), (ball1, ball2),
        (bough, cap), (bough, puck), (bough, bird), (cap, puck), (cap, bird), (puck, bird),
        (nest, bough), (nest, bird), (plinth, puck), (plinth, cap),
    ]
    for a, b in pairwise_checks:
        clashes[f"{a.name} ∩ {b.name}"] = boolean_clash_mm3(a, b)

    bpy.data.objects.remove(closed_box_outer, do_unlink=True)

    # Compute exact part world bounds and EPE manifold status
    item_bounds = {}
    max_x_abs = 0.0
    max_y_abs = 0.0
    min_z_all = 999.0
    max_z_all = -999.0
    for it in all_items:
        x0, x1, y0, y1, z0, z1 = world_bbox(it)
        item_bounds[it.name] = [round(x0, 2), round(x1, 2), round(y0, 2), round(y1, 2), round(z0, 2), round(z1, 2)]
        max_x_abs = max(max_x_abs, abs(x0), abs(x1))
        max_y_abs = max(max_y_abs, abs(y0), abs(y1))
        min_z_all = min(min_z_all, z0)
        max_z_all = max(max_z_all, z1)

    epe_mesh_health = {}
    for e_name, e_obj in [("EPE_Tier1_Lower", epe_t1), ("EPE_Tier2_Upper", epe_t2), ("EPE_Top_Lid_Pad", epe_lid)]:
        bm_e = bmesh.new()
        bm_e.from_mesh(e_obj.data)
        nm_e = sum(1 for e in bm_e.edges if not e.is_manifold)
        bd_e = sum(1 for e in bm_e.edges if e.is_boundary)
        bm_e.free()
        epe_mesh_health[e_name] = {"nm": nm_e, "bd": bd_e}

    nonzero_clashes = {k: v for k, v in clashes.items() if v > 0.0}
    audit_payload = {
        "carton_outer_mm": list(CARTON_OUTER_MM),
        "carton_inner_mm": list(INNER_MM),
        "volumetric_weight_kg": VOLUMETRIC_KG,
        "ceil_cm": CEIL_CM,
        "ceil_cm_volumetric_kg": CEIL_CM_VOL_KG,
        "within_1kg_tier": CEIL_CM_VOL_KG <= 1.0,
        "min_outer_epe_wall_x_mm": round(INNER_HALF_X - max_x_abs, 2),
        "min_outer_epe_wall_y_mm": round(INNER_HALF_Y - max_y_abs, 2),
        "min_bottom_epe_mm": round(min_z_all, 2),
        "top_epe_pad_mm": round(TOP_LID_Z - max_z_all, 2),
        "total_clash_pairs_checked": len(clashes),
        "nonzero_clash_pairs": nonzero_clashes,
        "all_clashes_zero": len(nonzero_clashes) == 0,
        "epe_mesh_health": epe_mesh_health,
        "packed_bounds_mm": item_bounds,
        "clashes_mm3": clashes,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_payload, f, indent=2)
    print("BAYA_CARTON_AUDIT:" + json.dumps({
        "carton_outer_mm": list(CARTON_OUTER_MM),
        "volumetric_weight_kg": VOLUMETRIC_KG,
        "ceil_cm_volumetric_kg": CEIL_CM_VOL_KG,
        "min_outer_wall_x_mm": audit_payload["min_outer_epe_wall_x_mm"],
        "min_outer_wall_y_mm": audit_payload["min_outer_epe_wall_y_mm"],
        "min_bottom_epe_mm": audit_payload["min_bottom_epe_mm"],
        "top_epe_pad_mm": audit_payload["top_epe_pad_mm"],
        "checked_pairs": len(clashes),
        "nonzero_clashes": nonzero_clashes,
        "epe_mesh_health": epe_mesh_health,
    }))
    assert len(nonzero_clashes) == 0, f"Non-zero carton EPE clashes detected: {nonzero_clashes}"
    assert all(v["nm"] == 0 and v["bd"] == 0 for v in epe_mesh_health.values()), f"EPE mesh manifold defect: {epe_mesh_health}"

    # --------------------------------------------------------------------------
    # 4. HERO STUDIO CUTAWAY ELEVATION FOR VISUAL UNBOXING RENDER
    # --------------------------------------------------------------------------
    tier2_lift = 104.0
    lid_lift = 186.0
    epe_t2.location.z += tier2_lift
    for obj in tier2_items:
        obj.location.z += tier2_lift
    epe_lid.location.z += lid_lift
    epe_lid.location.y += 22.0

    carton_objs = make_corrugated_carton_visual(hover_cutaway=True)

    # Materials (studio EPE graphite + SKU-accurate contrasting filaments)
    m_epe = make_bsdf_mat("Charcoal_EPE", (0.16, 0.17, 0.19, 1.0), roughness=0.76)
    m_kraft = make_bsdf_mat("Kraft_3Ply", (0.50, 0.36, 0.22, 1.0), roughness=0.84)
    m_terracotta = make_bsdf_mat("Plinth_Sienna", (0.52, 0.35, 0.22, 1.0), roughness=0.48)
    m_wood = make_bsdf_mat("Acacia_Coaster", (0.42, 0.25, 0.13, 1.0), roughness=0.52)
    m_walnut = make_bsdf_mat("Bough_Walnut", (0.34, 0.22, 0.14, 1.0), roughness=0.45)
    m_oat = make_bsdf_mat("Nest_Oatmeal", (0.78, 0.70, 0.56, 1.0), roughness=0.50)
    m_mint = make_bsdf_mat("Bird_Mint", (0.45, 0.76, 0.62, 1.0), roughness=0.42)
    m_ochre = make_bsdf_mat("Beak_Coral", (0.761, 0.153, 0.102, 1.0), roughness=0.40)
    m_cream = make_bsdf_mat("Cream_Detail", (0.90, 0.87, 0.79, 1.0), roughness=0.40)
    m_puck = make_bsdf_mat("USBC_Puck", (0.88, 0.86, 0.82, 1.0), roughness=0.35)
    m_steel = make_bsdf_mat("BearingSteel", (0.78, 0.80, 0.84, 1.0), roughness=0.16, metallic=0.95)
    m_brass = make_bsdf_mat("BrushedBrass", (0.82, 0.62, 0.24, 1.0), roughness=0.20, metallic=0.92)
    m_slate_eye = make_bsdf_mat("CharcoalEyePin", (0.045, 0.050, 0.060, 1.0), roughness=0.18, coat=0.45)

    for e in (epe_t1, epe_t2, epe_lid):
        e.data.materials.append(m_epe)
    for co in carton_objs:
        co.data.materials.append(m_kraft)
    plinth.data.materials.append(m_terracotta)
    coaster.data.materials.append(m_wood)
    nest.data.materials.append(m_oat)
    cap.data.materials.append(m_oat)
    plaque.data.materials.append(m_cream)
    belly.data.materials.append(m_cream)
    beak.data.materials.append(m_ochre)
    eye_l.data.materials.append(m_slate_eye)
    eye_r.data.materials.append(m_slate_eye)
    bough.data.materials.append(m_walnut)
    bird.data.materials.append(m_mint)
    puck.data.materials.append(m_puck)
    for ball in (ball0, ball1, ball2):
        ball.data.materials.append(m_steel)
    brass_rod.data.materials.append(m_brass)

    setup_studio_render(all_items + [epe_t1, epe_t2, epe_lid] + carton_objs)
    bpy.ops.render.render(write_still=True)
    print(f"SAVED_CARTON_PNG: {OUT_PNG}")


if __name__ == "__main__":
    main()
