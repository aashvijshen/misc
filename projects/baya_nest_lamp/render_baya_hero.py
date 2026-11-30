#!/usr/bin/env python3
"""Headless Blender 5.0.1 OpenImageDenoise Cycles Studio Hero Renderer v4 (`baya_nest_lamp`).

Honest multi-part filament rendering (zero fake paint on single-color STLs!):
  - Root Cradle + Bough: Walnut Wood-PLA (`acacia_pebble_plinth`, `baya_arch_bough`)
  - Pierced Rattan Nest + Matching Woven Crown Cap: Natural Hemp-Ivory PLA (`baya_woven_nest`, `baya_nest_cap`)
  - Perched Songbird (`baya_bird_body` Pastel Mint, `baya_bird_belly` Matte Cream, `baya_bird_beak` Coral `#E26D5A`)
  - Real Mixed Hardware: Chamfered Honey Acacia Coaster (`Ø100x10 mm`) + Solid Brushed Brass `M4` Rod/Finial
  - Uncropped full-arch hero framing (`>=10%` margin on all 4 sides) + real pierced-lattice shadow projection!
"""

import math
import os

import bmesh
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.abspath(
    os.environ.get(
        "BAYA_OUT_DIR",
        "/usr/local/google/home/aashvij/playground/3d/projects/baya_nest_lamp",
    )
)
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")

COASTER_CX = 6.0
PLINTH_FLOOR_Z = 18.0
COASTER_H = 10.0


def set_bsdf_input(bsdf, names, val):
    for nm in names:
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = val
            return True
    return False


def make_pla_mat(name, rgba, roughness=0.45, subsurf=0.0, coat=0.0, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    set_bsdf_input(bsdf, ["Subsurface Weight", "Subsurface"], subsurf)
    set_bsdf_input(bsdf, ["Subsurface Scale"], 3.5)
    set_bsdf_input(bsdf, ["Subsurface Radius"], (1.0, 0.55, 0.18))
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return mat


def make_acacia_wood_mat():
    """Soft, natural flat-sawn Acacia wood shader (stretched Noise grain, ZERO zebra edge striping!)."""
    mat = make_pla_mat("SolidAcaciaWood", (0.38, 0.21, 0.10, 1.0), roughness=0.34, coat=0.22)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (4.0, -7.0, 2.0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(28.0))
    mp.inputs["Scale"].default_value = (0.015, 0.16, 0.16)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.58
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = (0.27, 0.145, 0.068, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.46, 0.27, 0.125, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_walnut_wood_pla_mat():
    """Stocked Matte Earth-Brown (`#6E5A44`) with crevice AO & subtle organic bark/stone micro-grain bump."""
    mat = make_pla_mat("EarthBrownMattePLA", (0.16, 0.105, 0.06, 1.0), roughness=0.58)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 4.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.085, 0.050, 0.028, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.210, 0.135, 0.075, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.55
    nz.inputs["Detail"].default_value = 5.0
    nz.inputs["Roughness"].default_value = 0.65
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.14
    bmp.inputs["Distance"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_woven_nest_mat(glow_on=False):
    mat = bpy.data.materials.new("WovenRattanPLA")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    out_node = nt.nodes.get("Material Output")
    bsdf.inputs["Roughness"].default_value = 0.48
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 3.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.50, 0.34, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.90, 0.74, 0.45, 1.0) if not glow_on else (0.95, 0.82, 0.52, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    set_bsdf_input(bsdf, ["Subsurface Weight", "Subsurface"], 0.10 if not glow_on else 0.0)
    set_bsdf_input(bsdf, ["Subsurface Scale"], 0.5)
    set_bsdf_input(bsdf, ["Subsurface Radius"], (1.0, 0.58, 0.14))
    set_bsdf_input(bsdf, ["Emission Color"], (1.0, 0.56, 0.14, 1.0))
    set_bsdf_input(bsdf, ["Emission Strength"], 0.0)
    if glow_on and out_node is not None:
        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        trans.inputs["Color"].default_value = (0.96, 0.72, 0.34, 1.0)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.24
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mat


def make_night_cap_mat():
    """Warm hemp-PLA cap material with physical 2200K Translucent BSDF transmission (zero self-emission)."""
    mat = make_pla_mat("NightCapMat", (0.82, 0.60, 0.34, 1.0), roughness=0.48, subsurf=0.0)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    out_node = nt.nodes.get("Material Output")
    set_bsdf_input(bsdf, ["Emission Strength"], 0.0)
    if out_node is not None and bsdf is not None:
        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        trans.inputs["Color"].default_value = (0.98, 0.72, 0.36, 1.0)
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.32
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mat


def make_brass_mat():
    return make_pla_mat("SolidBrushedBrass", (0.92, 0.72, 0.26, 1.0), roughness=0.20, coat=0.15, metallic=0.98)


def add_cylinder_mesh(name, loc, radius, depth, mat):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    es = obj.modifiers.new("Crisp", "EDGE_SPLIT")
    es.split_angle = math.radians(35.0)
    return obj


def _bilateral_denoise_rgba(arr_hwc, radius=2, sigma_s=1.8, sigma_c=0.055):
    """Edge-preserving bilateral filter in pure NumPy to eliminate Cycles Monte Carlo dark-shadow speckle."""
    import numpy as np

    h, w, c = arr_hwc.shape
    rgb = arr_hwc[:, :, :3].astype(np.float32)
    padded = np.pad(rgb, ((radius, radius), (radius, radius), (0, 0)), mode="edge")
    acc = np.zeros_like(rgb)
    w_sum = np.zeros((h, w, 1), dtype=np.float32)
    inv_2s2 = 1.0 / (2.0 * sigma_s * sigma_s)
    inv_2c2 = 1.0 / (2.0 * sigma_c * sigma_c)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            ws = math.exp(-(dx * dx + dy * dy) * inv_2s2)
            nbr = padded[radius + dy : radius + dy + h, radius + dx : radius + dx + w]
            diff = nbr - rgb
            dist2 = np.sum(diff * diff, axis=2, keepdims=True)
            wc = np.exp(-dist2 * inv_2c2)
            wt = ws * wc
            acc += nbr * wt
            w_sum += wt
    out = arr_hwc.copy()
    out[:, :, :3] = np.clip(acc / np.maximum(w_sum, 1e-6), 0.0, 1.0)
    return out


def stitch_side_by_side(left_path, right_path, out_path):
    import numpy as np

    im_l = bpy.data.images.load(left_path)
    im_r = bpy.data.images.load(right_path)
    w, h = im_l.size[0], im_l.size[1]
    arr_l = np.empty(w * h * 4, dtype=np.float32)
    arr_r = np.empty(w * h * 4, dtype=np.float32)
    im_l.pixels.foreach_get(arr_l)
    im_r.pixels.foreach_get(arr_r)
    day_hwc = _bilateral_denoise_rgba(arr_l.reshape((h, w, 4)), radius=1, sigma_s=1.2, sigma_c=0.032)
    night_hwc = _bilateral_denoise_rgba(arr_r.reshape((h, w, 4)), radius=2, sigma_s=1.9, sigma_c=0.055)
    night_hwc = _bilateral_denoise_rgba(night_hwc, radius=2, sigma_s=1.6, sigma_c=0.042)
    comp = np.concatenate([day_hwc, night_hwc], axis=1)
    comp[:, w - 1 : w + 1, :3] = 0.36
    comp[:, w - 1 : w + 1, 3] = 1.0
    out_img = bpy.data.images.new("StudioComposite", width=w * 2, height=h, alpha=False)
    out_img.pixels.foreach_set(comp.ravel())
    out_img.filepath_raw = out_path
    out_img.file_format = "PNG"
    out_img.save()


def configure_cycles(scene, w, h, samples=224, adaptive_thresh=0.008):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_thresh
    denoiser_items = [i.identifier for i in scene.cycles.bl_rna.properties["denoiser"].enum_items]
    scene.cycles.use_denoising = bool(denoiser_items)
    if "OPENIMAGEDENOISE" in denoiser_items:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    for attr, val in (("sample_clamp_direct", 12.0), ("sample_clamp_indirect", 2.5)):
        if hasattr(scene.cycles, attr):
            setattr(scene.cycles, attr, val)
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15


def clear_lights():
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT":
            bpy.data.objects.remove(ob, do_unlink=True)


def add_area_light(name, loc, target_pt, energy, color, size=220.0):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler = (Vector(target_pt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_point_light(name, loc, energy, color, radius=4.0):
    ld = bpy.data.lights.new(name=name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    bpy.context.collection.objects.link(ob)
    return ob


def make_plaque_mat():
    """Matte Cream stone (`#F2EAD8`) with tight AO-darkened V-carved dedication grooves for instant legibility."""
    mat = make_pla_mat("CreamKeepsakePLA", (0.95, 0.91, 0.82, 1.0), roughness=0.42)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.70
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.55
    ramp.color_ramp.elements[0].color = (0.28, 0.19, 0.11, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (0.95, 0.91, 0.82, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def main():
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJECT_DIR, "model.blend"))
    scene = bpy.context.scene

    m_walnut = make_walnut_wood_pla_mat()
    m_woven_day = make_woven_nest_mat(glow_on=False)
    m_eye = make_pla_mat("CharcoalEyePLA", (0.032, 0.036, 0.044, 1.0), roughness=0.14, coat=0.55)
    mats = {
        "acacia_pebble_plinth": m_walnut,
        "baya_arch_bough": m_walnut,
        "baya_woven_nest": m_woven_day,
        "baya_nest_cap": m_woven_day,
        "baya_bird_body": make_pla_mat("SageBirdPLA", (0.42, 0.72, 0.54, 1.0), roughness=0.34, subsurf=0.14),
        "baya_bird_belly": make_pla_mat("CreamBellyPLA", (0.97, 0.94, 0.86, 1.0), roughness=0.40, subsurf=0.10),
        "baya_bird_beak": make_pla_mat("CoralBeakPLA", (0.761, 0.153, 0.102, 1.0), roughness=0.36),
        "baya_bird_eye_l": m_eye,
        "baya_bird_eye_r": m_eye,
        "baya_custom_plaque": make_plaque_mat(),
    }

    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name in mats:
            ob.data.materials.clear()
            ob.data.materials.append(mats[ob.name])
            for p in ob.data.polygons:
                p.use_smooth = True
            es = ob.modifiers.new("StudioEdge", "EDGE_SPLIT")
            es.use_edge_angle = True
            es.split_angle = math.radians(36.0)

    # Chamfered Honey Solid Acacia Coaster + Exposed Brushed Solid Brass M4 Rod & Finial
    m_acacia = make_acacia_wood_mat()
    m_brass = make_brass_mat()
    acacia_ob = add_cylinder_mesh("StudioAcaciaCoaster", (COASTER_CX, 0.0, PLINTH_FLOOR_Z + 5.05), 50.0, 10.0, m_acacia)
    bev = acacia_ob.modifiers.new("AcaciaChamfer", "BEVEL")
    bev.width = 1.2
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = acacia_ob
    bpy.ops.object.modifier_apply(modifier=bev.name)

    add_cylinder_mesh("BrassPendantStem", (COASTER_CX, 0.0, 180.5), 2.1, 27.0, m_brass)
    add_cylinder_mesh("BrassCapCollar", (COASTER_CX, 0.0, 171.0), 5.0, 2.0, m_brass)
    add_cylinder_mesh("BrassTopCollar", (COASTER_CX, 0.0, 182.2), 4.6, 2.0, m_brass)
    # Opaque Ø37 x 28 mm USB-C LED Tealight Puck seated cleanly inside crown cap (seals bayonet seam light bleed)
    m_puck_body = make_pla_mat("TeaPuckBodyMat", (0.94, 0.91, 0.85, 1.0), roughness=0.45)
    add_cylinder_mesh("USBC_Puck_Body", (COASTER_CX, 0.0, 138.2), 18.2, 27.6, m_puck_body)
    m_puck_lens = make_pla_mat("TeaPuckLensMat", (1.0, 0.72, 0.30, 1.0), roughness=0.35)
    add_cylinder_mesh("USBC_Puck_Lens", (COASTER_CX, 0.0, 124.2), 16.0, 1.4, m_puck_lens)
    bm_ac = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ac, u_segments=24, v_segments=16, radius=4.2)
    for v in bm_ac.verts:
        v.co += Vector((COASTER_CX, 0.0, 195.1))
    m_ac_mesh = bpy.data.meshes.new("AcornM")
    bm_ac.to_mesh(m_ac_mesh)
    bm_ac.free()
    acorn = bpy.data.objects.new("BrassAcornFinial", m_ac_mesh)
    bpy.context.collection.objects.link(acorn)
    acorn.data.materials.append(m_brass)
    for p in acorn.data.polygons:
        p.use_smooth = True

    # Seamless Studio Cyclorama
    bm_cyc = bmesh.new()
    n_x, n_y = 24, 36
    verts_grid = []
    for iy in range(n_y + 1):
        v = iy / float(n_y)
        if v < 0.55:
            y, z = -480.0 + (v / 0.55) * 660.0, 0.0
        else:
            ang = ((v - 0.55) / 0.45) * (0.5 * math.pi)
            y = 180.0 + 180.0 * math.sin(ang)
            z = 180.0 - 180.0 * math.cos(ang) + (420.0 * max(0.0, (v - 0.85) / 0.15))
        verts_grid.append([bm_cyc.verts.new((-680.0 + (ix / float(n_x)) * 1360.0, y, z)) for ix in range(n_x + 1)])
    for iy in range(n_y):
        for ix in range(n_x):
            bm_cyc.faces.new((verts_grid[iy][ix], verts_grid[iy][ix + 1], verts_grid[iy + 1][ix + 1], verts_grid[iy + 1][ix]))
    cyc_mesh = bpy.data.meshes.new("StudioCycMesh")
    bm_cyc.to_mesh(cyc_mesh)
    bm_cyc.free()
    cyc = bpy.data.objects.new("StudioCyc", cyc_mesh)
    bpy.context.collection.objects.link(cyc)
    for p in cyc.data.polygons:
        p.use_smooth = True
    cyc.data.materials.append(make_pla_mat("DayCycMat", (0.87, 0.84, 0.79, 1.0), roughness=0.70))

    # Full-Arch Uncropped Studio Hero Camera (`>=10%` breathing room on top sprig + plinth!)
    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    target.location = (-10.0, -2.0, 99.0)
    cam_d = bpy.data.cameras.new("HeroCam")
    cam_d.lens = 48.0
    cam = bpy.data.objects.new("HeroCam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    tc_c = cam.constraints.new(type="TRACK_TO")
    tc_c.target = target
    tc_c.track_axis = "TRACK_NEGATIVE_Z"
    tc_c.up_axis = "UP_Y"
    cam.location = (112.0, -455.0, 134.0)

    world = bpy.data.worlds.new("BayaWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")

    # ------------------------------------------------------------------
    # PANEL 1: DAYLIGHT LED-OFF (Crisp Grazing Lighting on Rattan Lattice!)
    # ------------------------------------------------------------------
    configure_cycles(scene, 800, 1000, samples=256, adaptive_thresh=0.007)
    clear_lights()
    bg.inputs[0].default_value = (0.85, 0.82, 0.77, 1.0)
    bg.inputs[1].default_value = 0.72
    add_area_light("DayKey", (-260.0, -210.0, 260.0), (-10.0, 0.0, 96.0), 82000.0, (1.0, 0.96, 0.90), size=160.0)
    add_area_light("DayFill", (270.0, -170.0, 200.0), (-10.0, 0.0, 96.0), 18000.0, (0.86, 0.93, 1.0), size=320.0)
    add_area_light("DayRim", (-40.0, 260.0, 250.0), (-10.0, 0.0, 112.0), 46000.0, (1.0, 0.93, 0.82), size=180.0)

    day_tmp = os.path.join(PREVIEWS_DIR, "_tmp_daylight.png")
    scene.render.filepath = day_tmp
    bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------------
    # PANEL 2: WARM 2200K NIGHT-GLOW (Sharp Filigree Rays + Clean Foreground Shadow Convergence)
    # ------------------------------------------------------------------
    clear_lights()
    m_woven_glow = make_woven_nest_mat(glow_on=True)
    m_cap_night = make_night_cap_mat()
    bpy.data.objects["baya_woven_nest"].data.materials[0] = m_woven_glow
    bpy.data.objects["baya_nest_cap"].data.materials[0] = m_cap_night
    cyc.data.materials[0] = make_pla_mat("NightCycMat", (0.055, 0.070, 0.11, 1.0), roughness=0.72)
    bg.inputs[0].default_value = (0.038, 0.050, 0.088, 1.0)
    bg.inputs[1].default_value = 0.58

    # Small intense 2200K central point source below USB-C puck diffuser projecting crisp downward diamond shadows!
    add_point_light("NestFiligreeCore", (COASTER_CX, 0.0, 104.0), 28000.0, (1.0, 0.55, 0.14), radius=2.0)
    add_point_light("NestCapNeckBounce", (COASTER_CX, 0.0, 118.0), 3800.0, (1.0, 0.58, 0.16), radius=8.0)
    sp_d = bpy.data.lights.new("SpoutCandleSpot", type="SPOT")
    sp_d.energy = 34000.0
    sp_d.color = (1.0, 0.58, 0.16)
    sp_d.spot_size = math.radians(68.0)
    sp_d.spot_blend = 0.65
    sp_d.shadow_soft_size = 4.5
    sp_ob = bpy.data.objects.new("SpoutCandleSpot", sp_d)
    sp_ob.location = (COASTER_CX, -4.5, 72.0)
    bpy.context.collection.objects.link(sp_ob)
    sp_ob.rotation_euler = (Vector((COASTER_CX, -7.0, 28.0)) - sp_ob.location).to_track_quat("-Z", "Y").to_euler()
    add_area_light("NightFill", (-220.0, -240.0, 260.0), (-10.0, 0.0, 96.0), 22000.0, (0.68, 0.78, 1.0), size=280.0)
    add_area_light("NightForegroundSmooth", (80.0, -320.0, 240.0), (0.0, -60.0, 10.0), 12000.0, (0.60, 0.72, 1.0), size=460.0)
    add_area_light("NightRim", (220.0, 190.0, 230.0), (-10.0, 0.0, 108.0), 18000.0, (0.95, 0.85, 0.72), size=240.0)

    night_tmp = os.path.join(PREVIEWS_DIR, "_tmp_nightglow.png")
    scene.render.filepath = night_tmp
    bpy.ops.render.render(write_still=True)

    studio_out = os.path.join(PREVIEWS_DIR, "studio_render.png")
    stitch_side_by_side(day_tmp, night_tmp, studio_out)
    for p in (day_tmp, night_tmp):
        if os.path.exists(p):
            os.remove(p)

    # ------------------------------------------------------------------
    # MACRO CLOSEUP: 3-Part Songbird (Mint Body + Cream Bib + Coral Beak) + Pierced Weave
    # ------------------------------------------------------------------
    configure_cycles(scene, 1000, 1000, samples=192, adaptive_thresh=0.008)
    clear_lights()
    cyc.data.materials[0] = make_pla_mat("CloseCycMat", (0.14, 0.16, 0.21, 1.0), roughness=0.62)
    bg.inputs[0].default_value = (0.12, 0.15, 0.20, 1.0)
    bg.inputs[1].default_value = 0.55
    add_point_light("CloseNestWarm", (COASTER_CX, 0.0, 104.0), 26000.0, (1.0, 0.56, 0.15), radius=2.0)
    add_area_light("CloseKey", (-160.0, -220.0, 220.0), (-20.0, -2.0, 130.0), 46000.0, (1.0, 0.96, 0.90), size=140.0)
    add_area_light("CloseFill", (180.0, -140.0, 170.0), (-20.0, -2.0, 130.0), 18000.0, (0.82, 0.90, 1.0), size=220.0)
    add_area_light("CloseRim", (-40.0, 180.0, 210.0), (-22.0, 0.0, 134.0), 28000.0, (1.0, 0.92, 0.78), size=180.0)

    target.location = (-20.0, -2.0, 130.0)
    cam_d.lens = 78.0
    cam.location = (-24.0, -198.0, 144.0)
    bpy.context.view_layer.update()
    close_out = os.path.join(PREVIEWS_DIR, "bird_and_nest_closeup.png")
    scene.render.filepath = close_out
    bpy.ops.render.render(write_still=True)
    import numpy as np
    im_c = bpy.data.images.load(close_out)
    cw, ch = im_c.size[0], im_c.size[1]
    arr_c = np.empty(cw * ch * 4, dtype=np.float32)
    im_c.pixels.foreach_get(arr_c)
    den_c = _bilateral_denoise_rgba(arr_c.reshape((ch, cw, 4)), radius=2, sigma_s=1.6, sigma_c=0.045)
    im_c.pixels.foreach_set(den_c.ravel())
    im_c.save()
    print(f"RENDER_DONE: {studio_out} & {close_out}")


if __name__ == "__main__":
    main()
