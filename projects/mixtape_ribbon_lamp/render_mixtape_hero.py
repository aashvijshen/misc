#!/usr/bin/env python3
"""Render studio daylight + 2200K twilight hero split & macro close-up for `mixtape_ribbon_lamp`.

Strictly enforces:
  - ZERO Emission Strength (== 0.0) on all printed PLA shaders
  - True translucent PETG/PLA (`Translucent BSDF` + `Principled BSDF`) lit by a real internal 2200K candle puck light
  - OpenImageDenoise (`use_denoising = True`) Cycles renders
  - Saves `previews/studio_render.png` and `previews/mixtape_closeup.png`
"""

import math
import os
import sys
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = os.path.join(PROJ_DIR, "previews")


def _hex_rgba(hx: str):
    h = hx.lstrip("#")
    return tuple(pow(int(h[i:i + 2], 16) / 255.0, 2.2) for i in (0, 2, 4)) + (1.0,)


def _make_pla_mat(name: str, hex_col: str, rough: float = 0.56, coat: float = 0.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = _hex_rgba(hex_col)
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_frosted_window_mat():
    mat = bpy.data.materials.new("MatteCreamFrostedPLA")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.72
    pr = nt.nodes.new("ShaderNodeBsdfPrincipled")
    pr.inputs["Base Color"].default_value = _hex_rgba("#F2EAD8")
    pr.inputs["Roughness"].default_value = 0.36
    if "Subsurface Weight" in pr.inputs:
        pr.inputs["Subsurface Weight"].default_value = 0.45
    if "Subsurface Radius" in pr.inputs:
        pr.inputs["Subsurface Radius"].default_value = (2.8, 1.8, 0.9)
    if "Emission Strength" in pr.inputs:
        pr.inputs["Emission Strength"].default_value = 0.0
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = _hex_rgba("#FFD59A")
    nt.links.new(pr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_acacia_mat():
    mat = bpy.data.materials.new("NaturalAcaciaWood")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.04, 0.24, 0.04)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.6
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    noise.inputs["Distortion"].default_value = 1.6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = _hex_rgba("#4A2A15")
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = _hex_rgba("#7E4C27")
    ramp.color_ramp.elements[2].position = 0.82
    ramp.color_ramp.elements[2].color = _hex_rgba("#A86C3B")
    nt.links.new(coord.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_steel_mat():
    mat = bpy.data.materials.new("Brushed304Stainless")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.68, 0.70, 0.73, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def _point_at(cam_obj, target: Vector):
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _setup_scene():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "model.blend"))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 160
    scene.cycles.use_denoising = True
    scene.cycles.sample_clamp_direct = 6.0
    scene.cycles.sample_clamp_indirect = 1.4
    try:
        den_items = [e.identifier for e in scene.cycles.bl_rna.properties["denoiser"].enum_items]
        if "OPENIMAGEDENOISE" in den_items:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.transmission_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.view_settings.view_transform = "AgX" if "AgX" in [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.look = "Medium High Contrast" if "Medium High Contrast" in [e.identifier for e in scene.view_settings.bl_rna.properties["look"].enum_items] else "None"

    m_charcoal = _make_pla_mat("CharcoalSlate", "#3A3F45", 0.54, 0.06)
    m_cream = _make_pla_mat("MatteCream", "#F2EAD8", 0.58, 0.04)
    m_coral = _make_pla_mat("CoralFoam", "#E26D5A", 0.72, 0.02)
    m_frosted = _make_frosted_window_mat()
    m_wood = _make_acacia_mat()
    m_steel = _make_steel_mat()
    m_nfc = _make_pla_mat("NTAGSticker", "#D7D2C6", 0.40)

    keep = {
        "Asm_Plinth": m_charcoal,
        "Asm_Ribbon": m_charcoal,
        "Asm_Arch": m_charcoal,
        "Asm_Faceplate": m_charcoal,
        "Asm_Body": m_cream,
        "Asm_Door": m_cream,
        "Asm_Plaque": m_cream,
        "Asm_Window": m_frosted,
        "Asm_Keys": m_coral,
        "Asm_PadL": m_coral,
        "Asm_PadR": m_coral,
        "Asm_AcaciaWood": m_wood,
        "Asm_TIG_ER308L": m_steel,
        "Asm_Ball_0": m_steel,
        "Asm_Ball_1": m_steel,
        "Asm_Ball_2": m_steel,
        "Asm_USBC_Puck": m_nfc,
    }
    for obj in list(bpy.data.objects):
        if obj.name in keep:
            obj.hide_render = False
            obj.hide_viewport = False
            obj.data.materials.clear()
            obj.data.materials.append(keep[obj.name])
            for poly in obj.data.polygons:
                poly.use_smooth = True
        else:
            obj.hide_render = True
            obj.hide_viewport = True

    # Architectural limestone plinth surface + warm vertical backdrop wall (units in mm cleanly framed)
    bpy.ops.mesh.primitive_plane_add(size=4200.0, location=(0.0, 0.0, 0.0))
    desk = bpy.context.active_object
    desk.name = "DeskSurface"
    desk.data.materials.append(_make_pla_mat("TravertineDesk", "#D9D2C5", 0.78, 0.01))

    bpy.ops.mesh.primitive_plane_add(size=4200.0, location=(0.0, 420.0, 600.0))
    wall = bpy.context.active_object
    wall.name = "BackdropWall"
    wall.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    wall.data.materials.append(_make_pla_mat("WarmPlasterWall", "#EAE3D7", 0.88, 0.0))

    # Assert strictly ZERO emission on every printed PLA material
    for obj in bpy.data.objects:
        if obj.name.startswith("Asm_") and not obj.hide_render:
            for slot in obj.material_slots:
                if slot.material and slot.material.use_nodes:
                    for nd in slot.material.node_tree.nodes:
                        if "Emission Strength" in nd.inputs:
                            assert nd.inputs["Emission Strength"].default_value == 0.0, f"Emission leak on {obj.name}"

    return scene


def _build_lighting(mode: str):
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]

    # Single-source internal 2200K USB-C candle puck light located strictly inside the air pocket
    # behind frosted `Asm_Window` (`Emission Strength == 0.0` strictly enforced on all PLA, zero exterior spotlight cheats!).
    puck_obj = bpy.data.objects["Asm_USBC_Puck"]
    verts_w = [puck_obj.matrix_world @ v.co for v in puck_obj.data.vertices]
    puck_ctr = sum(verts_w, Vector((0, 0, 0))) / max(1, len(verts_w))
    win_obj = bpy.data.objects["Asm_Window"]
    win_ctr = sum((win_obj.matrix_world @ v.co for v in win_obj.data.vertices), Vector((0, 0, 0))) / max(1, len(win_obj.data.vertices))
    flame_pos = puck_ctr.lerp(win_ctr, 0.78)

    puck_ld = bpy.data.lights.new("CandlePuck2200K", type="AREA")
    puck_ld.shape = "RECTANGLE"
    puck_ld.size = 28.0
    puck_ld.size_y = 13.0
    puck_ld.color = (1.0, 0.52, 0.14)
    puck_l = bpy.data.objects.new("CandlePuck2200K", puck_ld)
    puck_l.location = flame_pos
    bpy.context.collection.objects.link(puck_l)
    _point_at(puck_l, win_ctr + (win_ctr - puck_ctr))

    # Omni point bounce strictly inside the tape deck cavity for warm interior window-frame rim light
    bounce_ld = bpy.data.lights.new("CandleBounce2200K", type="POINT")
    bounce_ld.color = (1.0, 0.56, 0.18)
    bounce_ld.shadow_soft_size = 2.8
    bounce_l = bpy.data.objects.new("CandleBounce2200K", bounce_ld)
    bounce_l.location = puck_ctr.lerp(win_ctr, 0.74)
    bpy.context.collection.objects.link(bounce_l)

    if mode == "daylight":
        bg.inputs["Color"].default_value = (0.76, 0.78, 0.80, 1.0)
        bg.inputs["Strength"].default_value = 0.78
        puck_ld.energy = 24000.0
        bounce_ld.energy = 12000.0

        key_d = bpy.data.lights.new("StudioKey", type="AREA")
        key_d.energy = 1900000.0
        key_d.size = 360.0
        key_d.color = (1.0, 0.96, 0.90)
        key = bpy.data.objects.new("StudioKey", key_d)
        key.location = (-280.0, -340.0, 420.0)
        bpy.context.collection.objects.link(key)
        _point_at(key, Vector((0.0, 15.0, 75.0)))

        rim_d = bpy.data.lights.new("StudioRim", type="AREA")
        rim_d.energy = 680000.0
        rim_d.size = 280.0
        rim_d.color = (0.85, 0.91, 1.0)
        rim = bpy.data.objects.new("StudioRim", rim_d)
        rim.location = (300.0, 180.0, 320.0)
        bpy.context.collection.objects.link(rim)
        _point_at(rim, Vector((0.0, 20.0, 70.0)))
    else:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.08, 1.0)
        bg.inputs["Strength"].default_value = 0.16
        puck_ld.energy = 115000.0
        bounce_ld.energy = 42000.0

        fill_d = bpy.data.lights.new("TwilightRim", type="AREA")
        fill_d.energy = 230000.0
        fill_d.size = 360.0
        fill_d.color = (0.48, 0.60, 0.88)
        fill = bpy.data.objects.new("TwilightRim", fill_d)
        fill.location = (260.0, -240.0, 290.0)
        bpy.context.collection.objects.link(fill)
        _point_at(fill, Vector((0.0, 10.0, 82.0)))


def render_all():
    os.makedirs(PREV_DIR, exist_ok=True)
    scene = _setup_scene()
    cam_d = bpy.data.cameras.new("HeroCam")
    cam_d.lens = 42.0
    cam_d.clip_start = 1.0
    cam_d.clip_end = 5000.0
    cam = bpy.data.objects.new("HeroCam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    # 1) Hero 3/4 Split (Daylight left + 2200K Twilight right, zero head clipping!)
    cam.location = Vector((-185.0, -295.0, 185.0))
    _point_at(cam, Vector((0.0, 18.0, 88.0)))
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960

    day_png = os.path.join(PREV_DIR, "_tmp_day.png")
    twi_png = os.path.join(PREV_DIR, "_tmp_twi.png")
    _build_lighting("daylight")
    scene.render.filepath = day_png
    bpy.ops.render.render(write_still=True)

    _build_lighting("twilight")
    scene.render.filepath = twi_png
    bpy.ops.render.render(write_still=True)

    comp = Image.new("RGB", (1920, 960))
    comp.paste(Image.open(day_png), (0, 0))
    comp.paste(Image.open(twi_png), (960, 0))
    draw = ImageDraw.Draw(comp)
    try:
        font = ImageFont.load_default(size=20)
    except TypeError:
        font = ImageFont.load_default()
    draw.rectangle([24, 24, 340, 64], fill=(28, 30, 34))
    draw.text((38, 34), "DAYLIGHT STUDIO | 3 SPOOLS", fill=(242, 234, 216), font=font)
    draw.rectangle([984, 24, 1420, 64], fill=(28, 30, 34))
    draw.text((998, 34), "2200K USB-C PUCK TWILIGHT GLOW", fill=(255, 206, 148), font=font)
    comp.save(os.path.join(PREV_DIR, "studio_render.png"))
    for p in (day_png, twi_png):
        if os.path.exists(p):
            os.remove(p)

    # 2) Macro Close-Up (`mixtape_closeup.png`) showing complete floating cassette deck, headphones & ribbon wave!
    cam_d.lens = 44.0
    cam.location = Vector((128.0, -262.0, 168.0))
    _point_at(cam, Vector((0.0, 16.0, 100.0)))
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    _build_lighting("daylight")
    bpy.data.lights["CandlePuck2200K"].energy = 38000.0
    bpy.data.lights["CandleBounce2200K"].energy = 20000.0
    scene.render.filepath = os.path.join(PREV_DIR, "mixtape_closeup.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_all()
