#!/usr/bin/env python3
"""Komorebi Banyan Canopy v4.2 (MCTS Node 255 <- Node 251) — Photorealistic Cycles Render Suite (Emission=0.0, 2200K CRI 95+ LEDs, Clean Carton Miters)."""

import math
import os
import bmesh
import bpy
import mathutils
import numpy as np
from PIL import Image

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(PROJ_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)


def bilateral_despeckle_png(path, sigma_space=1.6, sigma_color=0.065, passes=2):
    """Multi-pass edge-preserving bilateral despeckle (Blender 5.0.1 host has has_oidn=False)."""
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    r = 2
    inv_2ss2 = 1.0 / (2.0 * sigma_space * sigma_space)
    for p_i in range(passes):
        sc = sigma_color * (0.85 if p_i > 0 else 1.0)
        inv_2sc2 = 1.0 / (2.0 * sc * sc)
        out = np.zeros_like(arr)
        w_sum = np.zeros((h, w, 1), dtype=np.float32)
        padded = np.pad(arr, ((r, r), (r, r), (0, 0)), mode="edge")
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                nbr = padded[r + dy : r + dy + h, r + dx : r + dx + w]
                w_s = math.exp(-(dx * dx + dy * dy) * inv_2ss2)
                diff2 = np.sum((nbr - arr) ** 2, axis=2, keepdims=True)
                wt = w_s * np.exp(-diff2 * inv_2sc2)
                out += nbr * wt
                w_sum += wt
        arr = np.clip(out / np.maximum(w_sum, 1e-6), 0.0, 1.0)
    gray = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    lap = (
        -4.0 * gray[1:-1, 1:-1]
        + gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
    )
    lap_score = float(np.mean(np.abs(lap)) * 255.0)
    Image.fromarray((arr * 255.0).round().astype(np.uint8)).save(path)
    return round(lap_score, 3)


def make_mat_pla_cream(translucent_mix=0.0):
    mat = bpy.data.materials.new("Mat_PLA_MatteCream")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.875, 0.815, 0.680, 1.0)  # #F2EAD8 linear
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Subsurface Weight"].default_value = 0.14 if translucent_mix == 0.0 else 0.0
    bsdf.inputs["Subsurface Radius"].default_value = (1.6, 1.0, 0.5)
    bsdf.inputs["Subsurface Scale"].default_value = 1.2
    bsdf.inputs["Emission Strength"].default_value = 0.0  # Optical honesty invariant!
    if translucent_mix > 0.0:
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = translucent_mix
        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        trans.inputs["Color"].default_value = (1.0, 0.88, 0.66, 1.0)
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_mat_pla_charcoal():
    mat = bpy.data.materials.new("Mat_PLA_CharcoalSlate")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.044, 0.050, 0.058, 1.0)  # #3A3F45 linear
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_mat_acacia_wood():
    mat = bpy.data.materials.new("Mat_Acacia_Honey")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.04, 0.16, 0.08)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Distortion"].default_value = 1.2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.20, 0.095, 0.036, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.48, 0.255, 0.098, 1.0)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Coat Weight"].default_value = 0.22
    bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_mat_brass():
    mat = bpy.data.materials.new("Mat_TurnedBrass")
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.86, 0.64, 0.25, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.94
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def make_mat_simple(name, rgba, rough=0.65, metal=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def make_mat_led_die(name, rgb, strength=35.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def verify_zero_pla_emission():
    for m in bpy.data.materials:
        if "PLA" in m.name or "Acacia" in m.name or "EPE" in m.name:
            bsdf = m.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                assert bsdf.inputs["Emission Strength"].default_value == 0.0, f"Non-zero emission on {m.name}!"


def smooth_shade_auto(obj, angle_deg=36.0):
    if obj.type != "MESH":
        return
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.new("EdgeSplitSmooth", "EDGE_SPLIT")
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_angle = True


def build_sleek_usbc_cord(mat_slate, mat_metal):
    """Beveled brushed-steel USB-C plug housing + curved braided textile cable exiting -Y arch."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -56.0, 15.2))
    plug = bpy.context.active_object
    plug.name = "Render_USBC_Plug"
    plug.scale = (9.6, 14.0, 5.2)
    bpy.ops.object.transform_apply(scale=True)
    bev = plug.modifiers.new("Bev", "BEVEL")
    bev.width = 1.6
    bev.segments = 4
    plug.data.materials.append(mat_metal)

    # Braided cord path curving smoothly away to rear-left behind lamp
    curve_data = bpy.data.curves.new("CordSpline", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 2.0
    curve_data.bevel_resolution = 4
    spl = curve_data.splines.new("NURBS")
    pts = [
        (0.0, -28.0, 15.2),
        (0.0, -64.0, 15.0),
        (-22.0, -96.0, 5.5),
        (-75.0, -142.0, 2.1),
        (-165.0, -172.0, 2.0),
    ]
    spl.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        spl.points[i].co = (p[0], p[1], p[2], 1.0)
    spl.use_endpoint_u = True
    cord = bpy.data.objects.new("Render_Braided_Cord", curve_data)
    bpy.context.scene.collection.objects.link(cord)
    cord.data.materials.append(mat_slate)


def point_camera_at(cam, target_pt):
    direction = mathutils.Vector(target_pt) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configure_cycles(samples=120, w=1600, h=1060):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 2.5
    scene.cycles.use_denoising = False
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def make_corner_studio(mat_table, mat_wall, ceil_z=275.0):
    """Tabletop at Z=0 + limestone corner walls behind lamp (Y=-215, X=-220) + upper canopy shelf."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Env_Table"
    floor.scale = (1400.0, 1400.0, 1.0)
    floor.data.materials.append(mat_table)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -215.0, 260.0))
    wall_back = bpy.context.active_object
    wall_back.name = "Env_Wall_Back"
    wall_back.scale = (1200.0, 750.0, 1.0)
    wall_back.rotation_euler = (math.radians(-90.0), 0.0, 0.0)
    wall_back.data.materials.append(mat_wall)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-220.0, 0.0, 260.0))
    wall_left = bpy.context.active_object
    wall_left.name = "Env_Wall_Left"
    wall_left.scale = (1200.0, 750.0, 1.0)
    wall_left.rotation_euler = (math.radians(90.0), 0.0, math.radians(-90.0))
    wall_left.data.materials.append(mat_wall)

    if ceil_z is not None:
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-40.0, -40.0, ceil_z))
        ceil = bpy.context.active_object
        ceil.name = "Env_Canopy_Soffit"
        ceil.scale = (1000.0, 1000.0, 1.0)
        ceil.rotation_euler = (math.radians(180.0), 0.0, 0.0)
        ceil.data.materials.append(mat_wall)


def setup_assembled_materials(with_led=False, cream_trans=0.0):
    m_cream = make_mat_pla_cream(translucent_mix=cream_trans)
    m_slate = make_mat_pla_charcoal()
    m_acacia = make_mat_acacia_wood()
    m_brass = make_mat_brass()
    m_pcb = make_mat_simple("Mat_MCPCB_Dark", (0.04, 0.04, 0.045, 1.0), rough=0.35)
    m_metal = make_mat_simple("Mat_AnodizedPlug", (0.12, 0.13, 0.15, 1.0), rough=0.32, metal=0.75)

    for o in bpy.data.objects:
        if (
            o.name.startswith("Pack_")
            or o.name.startswith("epe_")
            or o.name.startswith("Probe_")
            or o.name in ("ceiling_gobo_monstera", "ceiling_gobo_gulmohar", "HW_USB_C_4mm_Cord", "HW_USB_C_Plug_Overmold_12x65")
        ):
            o.hide_render = True
            o.hide_viewport = True

    bpy.data.objects["komorebi_canopy_shade"].data.materials.append(m_cream)
    smooth_shade_auto(bpy.data.objects["komorebi_canopy_shade"], 36.0)
    bpy.data.objects["komorebi_acacia_cradle"].data.materials.append(m_slate)
    smooth_shade_auto(bpy.data.objects["komorebi_acacia_cradle"], 36.0)
    bpy.data.objects["komorebi_optical_tower"].data.materials.append(m_slate)
    bpy.data.objects["ceiling_gobo_banyan"].data.materials.append(m_slate)
    bpy.data.objects["komorebi_crown_bezel_ring"].data.materials.append(m_slate)
    smooth_shade_auto(bpy.data.objects["komorebi_crown_bezel_ring"], 36.0)
    bpy.data.objects["HW_Acacia_Coaster_100x10"].data.materials.append(m_acacia)
    smooth_shade_auto(bpy.data.objects["HW_Acacia_Coaster_100x10"], 36.0)
    bpy.data.objects["HW_R390_3LED_WarmWhite_MCPCB"].data.materials.append(m_pcb)
    bpy.data.objects["HW_Brass_Optical_Collar"].data.materials.append(m_brass)
    build_sleek_usbc_cord(m_slate, m_metal)
    if with_led:
        m_led = make_mat_led_die("Mat_WarmWhite_2200K_SMD", (1.0, 0.60, 0.18), strength=36.0)
        for idx, ang_d in enumerate((30.0, 150.0, 270.0)):
            rad = math.radians(ang_d)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.15, location=(3.9 * math.cos(rad), 3.9 * math.sin(rad), 28.8))
            d = bpy.context.active_object
            d.name = f"HW_LED_Die_{idx}"
            d.visible_diffuse = False
            d.visible_glossy = False
            d.visible_transmission = False
            d.data.materials.append(m_led)


def render_daylight_hero():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "model.blend"))
    setup_assembled_materials(with_led=False)

    m_table = make_mat_simple("Mat_WarmTravertine", (0.58, 0.53, 0.46, 1.0), rough=0.64)
    m_wall = make_mat_simple("Mat_WarmPlaster", (0.76, 0.72, 0.65, 1.0), rough=0.82)
    make_corner_studio(m_table, m_wall, ceil_z=None)

    # Daylight calibrated for millimeter scene (1 mm = 1 Blender unit -> ~1e6x watts!)
    world = bpy.data.worlds.new("DayWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.76, 0.80, 0.86, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    # Raking side sunlight across sculpted Banyan flutes + soft cool window fill
    bpy.ops.object.light_add(type="AREA", location=(340.0, 110.0, 175.0))
    key = bpy.context.active_object
    key.data.energy = 1.75e6
    key.data.size = 180.0
    key.data.color = (1.0, 0.96, 0.90)
    point_camera_at(key, (0.0, 0.0, 48.0))

    bpy.ops.object.light_add(type="AREA", location=(-240.0, 220.0, 180.0))
    fill = bpy.context.active_object
    fill.data.energy = 4.5e5
    fill.data.size = 380.0
    fill.data.color = (0.86, 0.92, 1.0)
    point_camera_at(fill, (0.0, 0.0, 45.0))

    bpy.ops.object.light_add(type="AREA", location=(-120.0, -180.0, 200.0))
    rim = bpy.context.active_object
    rim.data.energy = 3.2e5
    rim.data.size = 220.0
    rim.data.color = (1.0, 0.94, 0.86)
    point_camera_at(rim, (0.0, 0.0, 52.0))

    # Front-right three-quarter angle showing generous Acacia foreground headroom, sculptural Banyan ribs, AND Banyan Gobo crown!
    bpy.ops.object.camera_add(location=(176.0, 232.0, 166.0))
    cam = bpy.context.active_object
    cam.data.lens = 48.0
    cam.data.clip_start = 1.0
    cam.data.clip_end = 5000.0
    point_camera_at(cam, (-4.0, -4.0, 48.0))
    bpy.context.scene.camera = cam

    verify_zero_pla_emission()
    configure_cycles(samples=128, w=1600, h=1060)
    out_p = os.path.join(PREVIEWS_DIR, "komorebi_daylight_hero.png")
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    lap = bilateral_despeckle_png(out_p, sigma_color=0.085)
    print(f"Rendered {out_p} (lap={lap})")


def render_twilight_hero():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "model.blend"))
    setup_assembled_materials(with_led=True, cream_trans=0.14)

    m_table = make_mat_simple("Mat_TwilightTable", (0.34, 0.30, 0.26, 1.0), rough=0.72)
    m_wall = make_mat_simple("Mat_TwilightPlaster", (0.78, 0.74, 0.68, 1.0), rough=0.84)
    make_corner_studio(m_table, m_wall, ceil_z=255.0)

    # Twilight dusk ambiance (noise-free warm/cool contrast against golden leaf wall projections!)
    world = bpy.data.worlds.new("TwilightWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.16, 0.19, 0.28, 1.0)
    bg.inputs["Strength"].default_value = 0.28

    bpy.ops.object.light_add(type="AREA", location=(290.0, 310.0, 220.0))
    moon = bpy.context.active_object
    moon.data.energy = 1.8e5
    moon.data.size = 550.0
    moon.data.color = (0.65, 0.76, 0.98)
    point_camera_at(moon, (0.0, -40.0, 90.0))

    # Single coherent optical core point (Z=38.8mm clears tower rim so 1 low-variance source casts BOTH crisp wall leaf shadows & overhead Banyan Gobo!)
    bpy.ops.object.light_add(type="POINT", location=(1.8, 1.2, 38.8))
    pt = bpy.context.active_object
    pt.name = "Komorebi_Optic_Core"
    pt.data.energy = 1.55e6
    pt.data.shadow_soft_size = 0.95
    pt.data.color = (1.0, 0.62, 0.20)

    # Wide corner view framing the warm translucent porcelain lamp + corner wall leaf shadows + ceiling Banyan Gobo projection!
    bpy.ops.object.camera_add(location=(218.0, 265.0, 108.0))
    cam = bpy.context.active_object
    cam.data.lens = 28.0
    cam.data.clip_start = 1.0
    cam.data.clip_end = 5000.0
    point_camera_at(cam, (-32.0, -52.0, 114.0))
    bpy.context.scene.camera = cam

    verify_zero_pla_emission()
    configure_cycles(samples=224, w=1600, h=1060)
    out_p = os.path.join(PREVIEWS_DIR, "komorebi_twilight_hero.png")
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    lap = bilateral_despeckle_png(out_p, sigma_space=1.9, sigma_color=0.075, passes=3)
    print(f"Rendered {out_p} (lap={lap})")


def render_acacia_detail():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "model.blend"))
    setup_assembled_materials(with_led=True)

    m_table = make_mat_simple("Mat_DetailStone", (0.58, 0.54, 0.48, 1.0), rough=0.64)
    m_wall = make_mat_simple("Mat_DetailWall", (0.76, 0.72, 0.66, 1.0), rough=0.82)
    make_corner_studio(m_table, m_wall, ceil_z=None)

    world = bpy.data.worlds.new("DetWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.78, 0.82, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.68

    bpy.ops.object.light_add(type="AREA", location=(180.0, 220.0, 180.0))
    k = bpy.context.active_object
    k.data.energy = 1.35e6
    k.data.size = 180.0
    point_camera_at(k, (0.0, 0.0, 24.0))

    bpy.ops.object.light_add(type="AREA", location=(-190.0, 160.0, 170.0))
    f = bpy.context.active_object
    f.data.energy = 5.0e5
    f.data.size = 260.0
    f.data.color = (0.88, 0.92, 1.0)
    point_camera_at(f, (0.0, 0.0, 24.0))

    # Tight architectural macro onto front-right pier reveal + honey Acacia grain + optical brass collar + glowing LEDs inside glade!
    bpy.ops.object.camera_add(location=(120.0, 132.0, 72.0))
    cam = bpy.context.active_object
    cam.data.lens = 54.0
    point_camera_at(cam, (2.0, 4.0, 28.0))
    bpy.context.scene.camera = cam

    verify_zero_pla_emission()
    configure_cycles(samples=144, w=1200, h=900)
    out_p = os.path.join(PREVIEWS_DIR, "komorebi_acacia_detail.png")
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    lap = bilateral_despeckle_png(out_p, sigma_color=0.075, passes=2)
    print(f"Rendered {out_p} (lap={lap})")


def render_carton_pack():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "model.blend"))
    for o in bpy.data.objects:
        if o.name.startswith("Pack_") or o.name.startswith("epe_"):
            o.hide_render = False
            o.hide_viewport = False
        elif not o.name.startswith("Probe_"):
            o.hide_render = True
            o.hide_viewport = True

    m_cream = make_mat_pla_cream()
    m_slate = make_mat_pla_charcoal()
    m_acacia = make_mat_acacia_wood()
    m_epe_low = make_mat_simple("Mat_EPE_Lower", (0.16, 0.18, 0.22, 1.0), rough=0.72)
    m_kraft = make_mat_simple("Mat_Kraft_Mailer", (0.56, 0.41, 0.25, 1.0), rough=0.78)
    m_table = make_mat_simple("Mat_PackTable", (0.76, 0.74, 0.70, 1.0), rough=0.66)

    bpy.data.objects["Pack_Shade"].data.materials.append(m_cream)
    smooth_shade_auto(bpy.data.objects["Pack_Shade"], 36.0)
    bpy.data.objects["Pack_Gobo"].data.materials.append(m_slate)
    bpy.data.objects["Pack_Bezel"].data.materials.append(m_slate)
    bpy.data.objects["Pack_USBC_Coil"].data.materials.append(m_slate)
    bpy.data.objects["Pack_Tower"].data.materials.append(m_slate)
    bpy.data.objects["Pack_Cradle"].data.materials.append(m_slate)
    bpy.data.objects["Pack_Acacia"].data.materials.append(m_acacia)
    smooth_shade_auto(bpy.data.objects["Pack_Acacia"], 36.0)
    bpy.data.objects["epe_lower_cradle"].data.materials.append(m_epe_low)

    # Tilt epe_upper_pad open behind (-118°) so its matching CNC-cut interior EPE pockets face straight toward the camera!
    up_obj = bpy.data.objects["epe_upper_pad"]
    up_obj.data.materials.append(m_epe_low)
    up_obj.rotation_euler = (math.radians(-118.0), 0.0, 0.0)
    up_obj.location = (0.0, 96.0, 146.0)

    # Open-front, open-top 4-panel Kraft 219.8x109.8x99.8mm corrugated mailer tray (strict non-overlapping mitered panels -> 0 corner Z-fighting!)
    for pname, dims, loc in [
        ("Kraft_Bottom", (219.8, 109.8, 1.9), (0.0, 0.0, -0.95)),
        ("Kraft_Back",   (215.96, 1.9, 97.88), (0.0, 53.95, 48.96)),
        ("Kraft_Left",   (1.9, 109.8, 97.88), (-108.95, 0.0, 48.96)),
        ("Kraft_Right",  (1.9, 109.8, 97.88), (108.95, 0.0, 48.96)),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        p = bpy.context.active_object
        p.name = pname
        p.scale = dims
        p.data.materials.append(m_kraft)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, -2.0))
    tbl = bpy.context.active_object
    tbl.scale = (1400.0, 1400.0, 1.0)
    tbl.data.materials.append(m_table)

    world = bpy.data.worlds.new("PackWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.82, 0.85, 0.90, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    bpy.ops.object.light_add(type="AREA", location=(210.0, -260.0, 290.0))
    lk = bpy.context.active_object
    lk.data.energy = 1.6e6
    lk.data.size = 300.0
    point_camera_at(lk, (0.0, 0.0, 55.0))

    bpy.ops.object.light_add(type="AREA", location=(-210.0, -180.0, 220.0))
    lf = bpy.context.active_object
    lf.data.energy = 6.5e5
    lf.data.size = 300.0
    lf.data.color = (0.88, 0.92, 1.0)
    point_camera_at(lf, (0.0, 0.0, 55.0))

    bpy.ops.object.camera_add(location=(55.0, -320.0, 215.0))
    cam = bpy.context.active_object
    cam.data.lens = 38.0
    point_camera_at(cam, (0.0, 5.0, 68.0))
    bpy.context.scene.camera = cam

    verify_zero_pla_emission()
    configure_cycles(samples=112, w=1400, h=950)
    out_p = os.path.join(PREVIEWS_DIR, "komorebi_carton_pack.png")
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    lap = bilateral_despeckle_png(out_p, sigma_color=0.085)
    print(f"Rendered {out_p} (lap={lap})")


def main():
    render_daylight_hero()
    render_twilight_hero()
    render_acacia_detail()
    render_carton_pack()
    print("ALL 4 KOMOREBI CYCLES PREVIEWS RENDERED CLEANLY!")


if __name__ == "__main__":
    main()
