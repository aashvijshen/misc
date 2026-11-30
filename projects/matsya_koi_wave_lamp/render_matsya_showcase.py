#!/usr/bin/env python3
"""Studio Gallery-Grade Cycles Showcase Renderer for Matsya Koi & Moonlight-Wave Lamp (MCTS Node 256 v1.1).

Strictly preserves `Emission Strength == 0.0` on ALL PLA materials (`Translucent BSDF` + real 2200K cavity LED).
"""

import json
import math
import os
import sys

import bmesh
import bpy
import mathutils

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")

# Exact synced layout coordinates from build_matsya_koi_wave.py
SLATE_CX, SLATE_CY, SLATE_Z0, SLATE_H = 17.5, -6.0, 4.20, 5.0
WAVE_CX, WAVE_CY, WAVE_SEAT_Z = -52.5, 29.0, 15.20
TIG_X, TIG_Y = -21.5, 42.5
KOI_MOUNT_X, KOI_MOUNT_Y, KOI_MOUNT_Z, KOI_YAW_DEG = TIG_X, TIG_Y, 48.00, -42.0
BALL1_XY = (-64.0, -3.5)
BALL2_XY = (-66.5, 60.5)
LOTUS_XY = (62.5, -51.0)
LOTUS_SEAT_Z = 11.15
CARTON_L, CARTON_W, CARTON_H = 159.0, 144.0, 89.0


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_cycles(samples=192, rx=960, ry=720):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.diffuse_bounces = 6
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 10
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_direct = 14.0
    sc.cycles.sample_clamp_indirect = 2.0
    sc.cycles.use_denoising = True
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.15


def make_pbr(name, rgba, rough=0.45, metallic=0.0, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def make_translucent_pla(name, rgba, rough=0.38, trans_fac=0.58):
    """Physically honest translucent Cream PLA (`Emission Strength == 0.0`!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = trans_fac
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.35
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trans.inputs["Color"].default_value = (rgba[0] * 0.98, rgba[1] * 0.93, rgba[2] * 0.84, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_natural_slate_mat(name="NaturalBlackSlate"):
    """Procedural riven black basalt slate coaster material (`Emission Strength == 0.0`)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.14
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.045, 0.048, 0.052, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.105, 0.112, 0.120, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.45
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.68
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def add_stl(rel_path, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0), mat=None, name=None):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, rel_path))
    obj = bpy.context.selected_objects[0]
    if name:
        obj.name = name
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def add_cyl(name, r, z0, z1, cx=0.0, cy=0.0, mat=None, segs=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=z1 - z0, location=(cx, cy, 0.5 * (z0 + z1)))
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat is not None:
        o.data.materials.append(mat)
    return o


def add_sphere(name, r, loc, mat=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    for p in o.data.polygons:
        p.use_smooth = True
    if mat is not None:
        o.data.materials.append(mat)
    return o


def add_studio_backdrop(dark_plinth=True):
    """360-degree seamless studio cyclorama + smoked dark walnut architectural tabletop plinth (`Emission=0`)."""
    bm = bmesh.new()
    n_seg = 96
    rings_rz = [
        (0.0, -0.5),
        (460.0, -0.5),
        (680.0, 22.0),
        (920.0, 125.0),
        (1150.0, 340.0),
        (1340.0, 680.0),
        (1450.0, 1120.0),
    ]
    v_center = bm.verts.new((0.0, 0.0, -0.5))
    rings = []
    for r, z in rings_rz[1:]:
        rings.append([
            bm.verts.new((r * math.cos(2.0 * math.pi * k / n_seg), r * math.sin(2.0 * math.pi * k / n_seg), z))
            for k in range(n_seg)
        ])
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm.faces.new((v_center, rings[0][k], rings[0][kn]))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
    mesh = bpy.data.meshes.new("StudioCoveMesh")
    bm.to_mesh(mesh)
    bm.free()
    cove = bpy.data.objects.new("StudioCove", mesh)
    bpy.context.collection.objects.link(cove)
    for p in cove.data.polygons:
        p.use_smooth = True

    cove_col = (0.72, 0.70, 0.67, 1.0) if dark_plinth else (0.86, 0.85, 0.83, 1.0)
    m_cove = make_pbr("CycloramaMat", cove_col, rough=0.88)
    cove.data.materials.append(m_cove)

    if dark_plinth:
        # Procedural smoked dark walnut gallery plinth slab (r=230mm, crisp contrast against bright cyclorama!)
        bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=235.0, depth=14.0, location=(0.0, 0.0, -7.25))
        slab = bpy.context.active_object
        slab.name = "WalnutStudioTable"
        bev = slab.modifiers.new("TableBevel", "BEVEL")
        bev.width = 2.0
        bev.segments = 4
        bpy.ops.object.modifier_apply(modifier=bev.name)
        for p in slab.data.polygons:
            p.use_smooth = True
        m_wood = bpy.data.materials.new("SmokedWalnutTable")
        m_wood.use_nodes = True
        nt = m_wood.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.40
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        texcoord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (1.0, 10.5, 1.0)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 18.0
        noise.inputs["Detail"].default_value = 7.0
        noise.inputs["Roughness"].default_value = 0.58
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.28
        ramp.color_ramp.elements[0].color = (0.11, 0.072, 0.046, 1.0)
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = (0.21, 0.140, 0.088, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.04
        bump.inputs["Distance"].default_value = 0.4
        nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        slab.data.materials.append(m_wood)

    return cove, m_cove


def add_cam_and_target(name, loc, tgt_loc, lens=55.0):
    tgt = bpy.data.objects.new(name + "_Tgt", None)
    tgt.location = tgt_loc
    bpy.context.collection.objects.link(tgt)
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 5000.0
    cam = bpy.data.objects.new(name, cd)
    cam.location = loc
    bpy.context.collection.objects.link(cam)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return cam, tgt


def add_area_light(name, loc, tgt_loc, energy, size, rgb=(1.0, 0.98, 0.95)):
    tgt = bpy.data.objects.new(name + "_LgtTgt", None)
    tgt.location = tgt_loc
    bpy.context.collection.objects.link(tgt)
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    ld.color = rgb
    lgt = bpy.data.objects.new(name, ld)
    lgt.location = loc
    bpy.context.collection.objects.link(lgt)
    con = lgt.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return ld


def load_assembled_lamp(mats):
    with open(os.path.join(PROJECT_DIR, "verification_report.json"), "r", encoding="utf-8") as fp:
        rep = json.load(fp)
    crown_loc = rep["crown_assy_loc_koi_frame"]
    eye_meta = rep["eye_meta_koi_frame"]

    cradle = add_stl("matsya_slate_cradle.stl", (0, 0, 0), (0, 0, 0), mats["slate_pla"], "Cradle")
    bayonet = add_stl("matsya_light_bayonet_cap.stl", (WAVE_CX, WAVE_CY, 0.0), (0, 0, 0), mats["slate_pla"], "Bayonet")
    wave = add_stl("matsya_wave_diffuser.stl", (WAVE_CX, WAVE_CY, WAVE_SEAT_Z + 0.03), (0, 0, 0), mats["cream_wave"], "Wave")
    koi = add_stl("matsya_koi_sculpture.stl", (KOI_MOUNT_X, KOI_MOUNT_Y, KOI_MOUNT_Z + 0.06), (0, 0, KOI_YAW_DEG), mats["cream_koi"], "Koi")

    kr = math.radians(KOI_YAW_DEG)
    cx_r, cy_r, cz_r, tilt_deg = crown_loc
    crown = add_stl(
        "matsya_kohaku_crown.stl",
        (KOI_MOUNT_X + cx_r * math.cos(kr) - cy_r * math.sin(kr), KOI_MOUNT_Y + cx_r * math.sin(kr) + cy_r * math.cos(kr), KOI_MOUNT_Z + 0.06 + cz_r),
        (0.0, tilt_deg, KOI_YAW_DEG),
        mats["coral_pla"],
        "KohakuCrown",
    )
    lotus = add_stl("matsya_lotus_blossom.stl", (LOTUS_XY[0], LOTUS_XY[1], LOTUS_SEAT_Z + 0.05), (0, 0, 0), mats["coral_pla"], "Lotus")

    # Twin Obsidian Eye Cabochons inserted into Koi lenses
    ex, ey_abs, ey_off, ez = eye_meta
    eyes = []
    for sign, tag in ((-1.0, "R"), (1.0, "L")):
        lx, ly = ex, ey_abs + sign * ey_off
        wx = KOI_MOUNT_X + lx * math.cos(kr) - ly * math.sin(kr)
        wy = KOI_MOUNT_Y + lx * math.sin(kr) + ly * math.cos(kr)
        eyes.append(add_sphere(f"EyeCabochon_{tag}", 1.82, (wx, wy, KOI_MOUNT_Z + 0.06 + ez), mats["obsidian"]))

    # Authentic hardware items (Slate disk, 2x concealed SS Ballasts inside blind Z=8.2mm stone domes, ER308L TIG pin, LED puck)
    hw_slate = add_cyl("HW_Slate_100x5", 49.55, SLATE_Z0 + 0.05, SLATE_Z0 + SLATE_H, SLATE_CX, SLATE_CY, mats["slate_stone"], segs=96)
    hw_b1 = add_sphere("HW_SteelBall_1", 7.96, (BALL1_XY[0], BALL1_XY[1], 8.20), mats["steel"])
    hw_b2 = add_sphere("HW_SteelBall_2", 7.96, (BALL2_XY[0], BALL2_XY[1], 8.20), mats["steel"])
    hw_tig = add_cyl("HW_TIG_308L_Spine", 0.80, 4.25, 59.25, TIG_X, TIG_Y, mats["steel"], segs=24)
    hw_puck = add_cyl("HW_LED_Puck_37x21", 18.25, 14.8, 35.8, WAVE_CX, WAVE_CY, mats["puck"], segs=48)

    return {
        "cradle": cradle, "bayonet": bayonet, "wave": wave, "koi": koi,
        "crown": crown, "lotus": lotus, "eyes": eyes,
        "hw_slate": hw_slate, "hw_b1": hw_b1, "hw_b2": hw_b2, "hw_tig": hw_tig, "hw_puck": hw_puck,
    }


def make_material_suite():
    return {
        "slate_pla": make_pbr("MatteSlatePLA", (0.145, 0.160, 0.180, 1.0), rough=0.52),
        "cream_koi": make_pbr("PorcelainCreamPLA", (0.915, 0.865, 0.765, 1.0), rough=0.32, coat=0.18),
        "cream_wave": make_translucent_pla("TranslucentWavePLA", (0.935, 0.895, 0.805, 1.0), rough=0.35, trans_fac=0.42),
        "coral_pla": make_pbr("KohakuCoralPLA", (0.815, 0.255, 0.195, 1.0), rough=0.36, coat=0.12),
        "obsidian": make_pbr("ObsidianEyePLA", (0.025, 0.028, 0.032, 1.0), rough=0.12, coat=0.65),
        "slate_stone": make_natural_slate_mat(),
        "steel": make_pbr("BrushedStainless308L", (0.72, 0.74, 0.77, 1.0), rough=0.22, metallic=0.95),
        "puck": make_pbr("LEDPuckHousing", (0.82, 0.80, 0.76, 1.0), rough=0.45),
    }


def render_hero_studio_closeup_and_night():
    reset_scene()
    set_cycles(samples=192, rx=960, ry=720)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    mats = make_material_suite()
    cove, m_cove = add_studio_backdrop(dark_plinth=True)
    objs = load_assembled_lamp(mats)

    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("StudioWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.86, 0.85, 0.83, 1.0)
    bg.inputs[1].default_value = 0.90

    key = add_area_light("KeyLight", (-220.0, -230.0, 270.0), (-4.0, 4.0, 52.0), 34000.0, 165.0, (1.0, 0.96, 0.91))
    fill = add_area_light("FillLight", (245.0, -210.0, 185.0), (-4.0, 4.0, 46.0), 19500.0, 220.0, (0.90, 0.94, 1.0))
    rim = add_area_light("RimLight", (55.0, 260.0, 220.0), (-4.0, 4.0, 62.0), 26000.0, 130.0, (1.0, 0.97, 0.92))

    # 2200K LED cavity point light inside WaveDiffuser — strictly 0W for Daylight!
    led_d = bpy.data.lights.new("WaveLED2200K", "POINT")
    led_d.energy = 0.0
    led_d.color = (1.0, 0.56, 0.22)
    led_d.shadow_soft_size = 11.0
    led_o = bpy.data.objects.new("WaveLED2200K", led_d)
    led_o.location = (WAVE_CX, WAVE_CY, 37.5)
    bpy.context.collection.objects.link(led_o)

    led_spill_d = bpy.data.lights.new("WaveTopSpill2200K", "POINT")
    led_spill_d.energy = 0.0
    led_spill_d.color = (1.0, 0.58, 0.24)
    led_spill_d.shadow_soft_size = 14.0
    led_spill_o = bpy.data.objects.new("WaveTopSpill2200K", led_spill_d)
    led_spill_o.location = (WAVE_CX - 3.0, WAVE_CY + 2.0, 62.0)
    bpy.context.collection.objects.link(led_spill_o)

    # 1. Hero Daylight (sweeping 112deg side-3/4 silhouette: fluted Wave -> leaping Koi -> Slate -> Coral Lotus on walnut plinth!)
    cam_hero, _ = add_cam_and_target("HeroCam", (-185.0, -225.0, 152.0), (-4.0, 6.0, 56.0), lens=48.0)
    sc.camera = cam_hero
    sc.render.filepath = os.path.join(PREVIEWS_DIR, "hero_daylight.png")
    bpy.ops.render.render(write_still=True)

    # 2. Studio Alternate 3/4 Turntable Shot (right-front 3/4 framing Lotus foreground, Slate pond, arched Koi & Hokusai crest)
    cam_studio, _ = add_cam_and_target("StudioCam", (255.0, -110.0, 154.0), (-4.0, 6.0, 56.0), lens=48.0)
    sc.camera = cam_studio
    sc.render.filepath = os.path.join(PREVIEWS_DIR, "studio_render.png")
    bpy.ops.render.render(write_still=True)

    # 3. Macro Koi Portrait + Swept Kohaku Crown + Obsidian Eyes + Scalloped Fins + Hokusai Wave Crest
    cam_cu, _ = add_cam_and_target("CloseupCam", (-112.0, -105.0, 148.0), (-9.0, 20.0, 96.0), lens=55.0)
    sc.camera = cam_cu
    sc.render.filepath = os.path.join(PREVIEWS_DIR, "koi_closeup.png")
    bpy.ops.render.render(write_still=True)

    # 4. Night 2200K Glow Shot (`576` fixed samples + capped bounces, indirect clamping, Emission == 0.0, optional OIDN)
    sc.camera = cam_hero
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.samples = 576
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.sample_clamp_indirect = 1.25
    sc.cycles.sample_clamp_direct = 8.0
    if hasattr(sc.cycles, "use_denoising"):
        denoiser_items = [it.identifier for it in sc.cycles.bl_rna.properties["denoiser"].enum_items]
        if "OPENIMAGEDENOISE" in denoiser_items:
            sc.cycles.use_denoising = True
            sc.cycles.denoiser = "OPENIMAGEDENOISE"
            sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            sc.cycles.denoising_prefilter = "ACCURATE"
    sc.view_settings.exposure = 0.72
    cove_nt = m_cove.node_tree.nodes.get("Principled BSDF")
    cove_nt.inputs["Base Color"].default_value = (0.095, 0.112, 0.155, 1.0)
    bg.inputs[0].default_value = (0.065, 0.082, 0.132, 1.0)
    bg.inputs[1].default_value = 1.05
    key.energy = 6400.0
    fill.energy = 8800.0
    rim.energy = 21500.0
    led_d.energy = 26000.0
    led_spill_d.energy = 8200.0
    sc.render.filepath = os.path.join(PREVIEWS_DIR, "hero_night_glow.png")
    bpy.ops.render.render(write_still=True)


def render_exploded_pose_diagnostic():
    """Vertically exploded 3D diagram showing zero-tool assembly stack + underside ballast drop-ins above Z=0."""
    reset_scene()
    set_cycles(samples=128, rx=900, ry=675)
    mats = make_material_suite()
    add_studio_backdrop(dark_plinth=False)

    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("DiagWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.93, 0.92, 0.90, 1.0)
    bg.inputs[1].default_value = 0.90
    add_area_light("DiagKey", (180.0, -240.0, 340.0), (0.0, 0.0, 95.0), 26000.0, 200.0)
    add_area_light("DiagFill", (-240.0, -160.0, 220.0), (0.0, 0.0, 95.0), 15000.0, 220.0)

    with open(os.path.join(PROJECT_DIR, "verification_report.json"), "r", encoding="utf-8") as fp:
        exp_rep = json.load(fp)
    crown_loc = exp_rep["crown_assy_loc_koi_frame"]
    kr = math.radians(KOI_YAW_DEG)
    cx_r, cy_r, cz_r, tilt_deg = crown_loc

    # Stagger cleanly ABOVE studio floor (Bayonet at Z=2, underside steel spheres at Z=14, Cradle at Z=42!)
    add_stl("matsya_light_bayonet_cap.stl", (WAVE_CX, WAVE_CY, 2.0), (0, 0, 0), mats["slate_pla"])
    add_sphere("Exp_Ball1", 7.96, (BALL1_XY[0], BALL1_XY[1], 14.0), mats["steel"])
    add_sphere("Exp_Ball2", 7.96, (BALL2_XY[0], BALL2_XY[1], 14.0), mats["steel"])
    add_stl("matsya_slate_cradle.stl", (0, 0, 42.0), (0, 0, 0), mats["slate_pla"])
    add_cyl("Exp_Slate", 49.55, 76.0, 81.0, SLATE_CX, SLATE_CY, mats["slate_stone"], segs=96)
    add_cyl("Exp_Puck", 18.25, 66.0, 87.0, WAVE_CX, WAVE_CY, mats["puck"], segs=48)
    add_stl("matsya_wave_diffuser.stl", (WAVE_CX, WAVE_CY, 100.0), (0, 0, 0), mats["cream_wave"])
    add_cyl("Exp_TIG", 0.80, 72.0, 127.0, TIG_X, TIG_Y, mats["steel"], segs=24)
    add_stl("matsya_koi_sculpture.stl", (KOI_MOUNT_X, KOI_MOUNT_Y, 146.0), (0, 0, KOI_YAW_DEG), mats["cream_koi"])
    add_stl(
        "matsya_kohaku_crown.stl",
        (KOI_MOUNT_X + cx_r * math.cos(kr) - cy_r * math.sin(kr), KOI_MOUNT_Y + cx_r * math.sin(kr) + cy_r * math.cos(kr), 146.0 + cz_r + 22.0),
        (0.0, tilt_deg, KOI_YAW_DEG),
        mats["coral_pla"],
    )
    add_stl("matsya_lotus_blossom.stl", (LOTUS_XY[0], LOTUS_XY[1], 78.0), (0, 0, 0), mats["coral_pla"])

    cam, _ = add_cam_and_target("DiagCam", (-240.0, -365.0, 240.0), (-4.0, 4.0, 114.0), lens=38.0)
    sc.camera = cam
    sc.render.filepath = os.path.join(PREVIEWS_DIR, "diagnostic_3mf_and_pose.png")
    bpy.ops.render.render(write_still=True)


def render_carton_pack():
    """Cutaway render of the real verified 159x144x89 mm knock-down Shiprocket 0.5kg carton pack."""
    reset_scene()
    set_cycles(samples=96, rx=900, ry=675)
    mats = make_material_suite()
    add_studio_backdrop(dark_plinth=False)

    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("PackWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.93, 0.92, 0.90, 1.0)
    bg.inputs[1].default_value = 0.90
    add_area_light("PackKey", (220.0, -250.0, 310.0), (0.0, 0.0, 45.0), 22000.0, 220.0)
    add_area_light("PackFill", (-220.0, -180.0, 220.0), (0.0, 0.0, 45.0), 12000.0, 240.0)

    m_kraft = make_pbr("KraftCarton", (0.60, 0.45, 0.29, 1.0), rough=0.84)
    m_kraft_shelf = bpy.data.materials.new("KraftPartitionGlass")
    m_kraft_shelf.use_nodes = True
    nt_s = m_kraft_shelf.node_tree
    nt_s.nodes.clear()
    out_s = nt_s.nodes.new("ShaderNodeOutputMaterial")
    mix_s = nt_s.nodes.new("ShaderNodeMixShader")
    mix_s.inputs["Fac"].default_value = 0.58
    bsdf_s = nt_s.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_s.inputs["Base Color"].default_value = (0.74, 0.58, 0.36, 1.0)
    bsdf_s.inputs["Roughness"].default_value = 0.78
    if "Emission Strength" in bsdf_s.inputs:
        bsdf_s.inputs["Emission Strength"].default_value = 0.0
    transp_s = nt_s.nodes.new("ShaderNodeBsdfTransparent")
    transp_s.inputs["Color"].default_value = (0.94, 0.90, 0.84, 1.0)
    nt_s.links.new(bsdf_s.outputs["BSDF"], mix_s.inputs[1])
    nt_s.links.new(transp_s.outputs["BSDF"], mix_s.inputs[2])
    nt_s.links.new(mix_s.outputs["Shader"], out_s.inputs["Surface"])

    def make_box_obj(name, cx, cy, cz, sx, sy, sz, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, cz))
        o = bpy.context.active_object
        o.name = name
        o.scale = (sx, sy, sz)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(mat)
        return o

    # Cutaway corrugated outer box (`159x144x89 mm`, front-right wall opened cleanly for visibility!)
    wall_t = 2.2
    tray = make_box_obj("PackTray", 0.0, 0.0, (CARTON_H - wall_t) * 0.5, CARTON_L, CARTON_W, CARTON_H - wall_t, m_kraft)
    cav = make_box_obj("PackCav", 0.0, 0.0, 50.0, CARTON_L - 2 * wall_t, CARTON_W - 2 * wall_t, 96.0, m_kraft)
    cut = make_box_obj("PackCut", 18.0, -52.0, 62.0, 175.0, 90.0, 88.0, m_kraft)
    for cutter_obj in (cav, cut):
        mod = tray.modifiers.new("Bool", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cutter_obj
        bpy.context.view_layer.objects.active = tray
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter_obj, do_unlink=True)

    def spawn_stl_baked(rel, mat, rot_deg=(0.0, 0.0, 0.0)):
        o = add_stl(rel, (0, 0, 0), (0, 0, 0), mat)
        if any(abs(a) > 1e-4 for a in rot_deg):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            eul = mathutils.Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix()
            bmesh.ops.rotate(bm, matrix=eul, verts=bm.verts)
            bm.to_mesh(o.data)
            bm.free()
        return o

    def place_on(o, cx=None, cy=None, min_x=None, min_z=26.2):
        pts = [v.co for v in o.data.vertices]
        mx0, mx1 = min(p.x for p in pts), max(p.x for p in pts)
        my0, my1 = min(p.y for p in pts), max(p.y for p in pts)
        mz0 = min(p.z for p in pts)
        dx = (min_x - mx0) if min_x is not None else ((cx - 0.5 * (mx0 + mx1)) if cx is not None else 0.0)
        dy = (cy - 0.5 * (my0 + my1)) if cy is not None else 0.0
        dz = min_z - mz0
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.translate(bm, vec=(dx, dy, dz), verts=bm.verts)
        bm.to_mesh(o.data)
        bm.free()
        return dx, dy

    pk_cradle = spawn_stl_baked("matsya_slate_cradle.stl", mats["slate_pla"])
    cdx, cdy = place_on(pk_cradle, cx=0.0, cy=0.0, min_z=2.4)
    add_stl("matsya_light_bayonet_cap.stl", (WAVE_CX + cdx, WAVE_CY + cdy, 2.4), (0, 0, 0), mats["slate_pla"])
    add_cyl("Pk_Slate", 49.55, 2.4 + SLATE_Z0 + 0.05, 2.4 + SLATE_Z0 + SLATE_H, SLATE_CX + cdx, SLATE_CY + cdy, mats["slate_stone"], segs=72)

    # Full semi-translucent Kraft Mid-Shelf (`supports 100% of upper items at Z=28.0mm, clearing enclosed ballast domes`)
    make_box_obj("Pk_MidShelf", 0.0, 0.0, 28.0, CARTON_L - 5.2, CARTON_W - 5.2, 2.2, m_kraft_shelf)

    wave_rot_z = 90.0 - math.degrees(math.atan2(TIG_Y - WAVE_CY, TIG_X - WAVE_CX))
    pk_w = spawn_stl_baked("matsya_wave_diffuser.stl", mats["cream_wave"], rot_deg=(0.0, 0.0, wave_rot_z))
    bm_w = bmesh.new()
    bm_w.from_mesh(pk_w.data)
    bmesh.ops.rotate(bm_w, matrix=mathutils.Matrix.Rotation(math.radians(90.0), 3, "Y"), verts=bm_w.verts)
    bm_w.to_mesh(pk_w.data)
    bm_w.free()
    place_on(pk_w, min_x=-75.0, cy=32.0, min_z=29.4)

    pk_k = spawn_stl_baked("matsya_koi_sculpture.stl", mats["cream_koi"], rot_deg=(0.0, 90.0, 0.0))
    place_on(pk_k, min_x=-74.0, cy=-34.0, min_z=29.4)

    place_on(spawn_stl_baked("matsya_lotus_blossom.stl", mats["coral_pla"]), cx=46.0, cy=42.0, min_z=29.4)
    place_on(spawn_stl_baked("matsya_kohaku_crown.stl", mats["coral_pla"]), cx=46.0, cy=14.0, min_z=29.4)
    place_on(spawn_stl_baked("matsya_eye_pins_cassette.stl", mats["obsidian"]), cx=46.0, cy=-6.0, min_z=29.4)
    add_cyl("Pk_Puck", 18.25, 29.4, 50.4, 46.0, -38.0, mats["puck"], segs=40)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.8, depth=56.0, location=(46.0, -63.0, 31.8), rotation=(0.0, math.radians(90.0), 0.0))
    pk_tig = bpy.context.active_object
    pk_tig.name = "Pk_TIG_Sleeve"
    pk_tig.data.materials.append(mats["steel"])

    # Contoured LD18 EPE Foam Compartment Dividers protecting every upper-tier component
    m_epe = make_pbr("EPEDividerFoam", (0.20, 0.23, 0.27, 1.0), rough=0.92)
    for dname, dcx, dcy, dcz, dsx, dsy, dsz in [
        ("Pk_EPE_MainX", 15.0, 0.0, 42.2, 2.2, 138.0, 26.0),
        ("Pk_EPE_LeftY", -31.55, -8.4, 42.2, 90.5, 2.2, 26.0),
        ("Pk_EPE_LeftKoiFront", -31.55, -61.5, 39.2, 90.5, 2.0, 20.0),
        ("Pk_EPE_RightLotusY", 46.55, 24.0, 37.2, 60.5, 2.0, 16.0),
        ("Pk_EPE_RightCrownY", 46.55, 4.5, 37.2, 60.5, 2.0, 16.0),
        ("Pk_EPE_RightEyeY", 46.55, -14.5, 37.2, 60.5, 2.0, 16.0),
        ("Pk_EPE_RightPuckY", 46.55, -58.5, 37.2, 60.5, 2.0, 16.0),
    ]:
        make_box_obj(dname, dcx, dcy, dcz, dsx, dsy, dsz, m_epe)

    cam, _ = add_cam_and_target("PackCam", (155.0, -175.0, 265.0), (0.0, 0.0, 42.0), lens=46.0)
    sc.camera = cam
    sc.render.filepath = os.path.join(PREVIEWS_DIR, "carton_pack_view.png")
    bpy.ops.render.render(write_still=True)


def main():
    render_hero_studio_closeup_and_night()
    render_exploded_pose_diagnostic()
    render_carton_pack()
    print("[Matsya Render] All 6 showcase Cycles PNGs rendered cleanly with Emission Strength == 0.0.")


if __name__ == "__main__":
    main()
