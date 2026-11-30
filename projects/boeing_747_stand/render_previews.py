#!/usr/bin/env python3
"""Studio Diagnostic, Exploded View & 4-Panel Assembly Renderer (Iteration 2.1)
for the Heavy-Duty 148g "Contrail Swoosh" 2-Piece Herpa Wings 512091 Boeing 747-400 Stand.

Generates:
  1. previews/diagnostic_views.png : 4-view print-plate sheet of swoosh_pedestal.stl + belly_cradle.stl
  2. previews/exploded_view.png    : Studio 3-tier exploded diagram (Pedestal -> Belly Pod -> 747-400)
                                     with exact 3D-projected assembly axis vectors & callouts
  3. previews/assembly_preview.png : 4-panel showcase (3/4 Hero, Side Swoosh Profile,
                                     Creep-Proof Pod & OG Gear Clearance, +0.40mm Conformal Micro-Text Macro)
"""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw, ImageFont

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Part
import Mesh

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import build_stand as bs


BLENDER_SMOOTH_HELPER = """
def load_smooth_stl(path, name, rgba, offset=(0.0, 0.0, 0.0), sharp_deg=34.0):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.location = offset
    obj.color = rgba
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-5)
    bpy.ops.object.mode_set(mode='OBJECT')
    if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(sharp_deg))
    else:
        bpy.ops.object.shade_smooth()
        mod = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT')
        mod.split_angle = math.radians(sharp_deg)
    obj.select_set(False)
    return obj
"""


def load_font(size, bold=False):
    path = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    )
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_dashed_line(draw, p0, p1, fill=(58, 118, 198), width=3, dash_len=9, gap_len=7):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return
    ux, uy = dx / dist, dy / dist
    s = 0.0
    while s < dist:
        e = min(dist, s + dash_len)
        draw.line(
            [(p0[0] + ux * s, p0[1] + uy * s), (p0[0] + ux * e, p0[1] + uy * e)],
            fill=fill,
            width=width,
        )
        s += dash_len + gap_len


def draw_pill_badge(draw, xy, text, font, bg_rgb=(30, 39, 52), fg_rgb=(255, 255, 255), pad_x=12, pad_y=6):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x, y = xy
    rect = [x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y]
    draw.rounded_rectangle(rect, radius=10, fill=bg_rgb, outline=(210, 218, 228), width=1)
    draw.text((x + pad_x, y + pad_y - 1), text, fill=fg_rgb, font=font)
    return rect


def compose_quad_sheet(panel_paths_and_labels, header_title, header_sub, out_png, bg=(244, 247, 251)):
    """Stitch 4 rendered panels (960x720 each) into a crisp annotated 2x2 studio sheet."""
    pw, ph = 960, 720
    pad = 24
    header_h = 90
    W = pw * 2 + pad * 3
    H = header_h + ph * 2 + pad * 3

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26, bold=True)
    f_sub = load_font(17, bold=False)
    f_lbl = load_font(18, bold=True)

    draw.text((pad, 18), header_title, fill=(22, 28, 36), font=f_title)
    draw.text((pad, 54), header_sub, fill=(82, 94, 110), font=f_sub)

    for idx, (img_p, label) in enumerate(panel_paths_and_labels):
        col = idx % 2
        row = idx // 2
        x0 = pad + col * (pw + pad)
        y0 = header_h + pad + row * (ph + pad)

        card = Image.new("RGB", (pw, ph), (255, 255, 255))
        # Subtle top-to-bottom studio gradient background on each card
        card_draw = ImageDraw.Draw(card)
        for yy in range(ph):
            t = yy / max(1, ph - 1)
            c_val = int(253 - 11 * t)
            card_draw.line([(0, yy), (pw, yy)], fill=(c_val, c_val + 1, min(255, c_val + 4)))

        p_img = Image.open(img_p).convert("RGBA")
        if p_img.size != (pw, ph):
            p_img = p_img.resize((pw, ph), Image.Resampling.LANCZOS)
        card.paste(p_img, (0, 0), p_img)
        canvas.paste(card, (x0, y0))
        draw.rectangle([x0, y0, x0 + pw, y0 + ph], outline=(210, 217, 226), width=2)
        draw_pill_badge(draw, (x0 + 12, y0 + 10), label, f_lbl, bg_rgb=(248, 250, 253), fg_rgb=(28, 38, 50), pad_x=11, pad_y=5)

    canvas.save(out_png)
    print(f"  -> Saved sheet: {out_png}")


def render_diagnostic_views(pedestal_stl, cradle_stl, out_png):
    """Render 4-view print-plate diagnostic sheet showing both zero-support STL parts side-by-side."""
    tmp_dir = tempfile.mkdtemp(prefix="b747_v2_diag_")
    try:
        blender_code = f"""
import bpy, mathutils, math
{BLENDER_SMOOTH_HELPER}

bpy.ops.wm.read_factory_settings(use_empty=True)

ped = load_smooth_stl({repr(pedestal_stl)}, "SwooshPedestal", (0.19, 0.23, 0.30, 1.0), offset=(-26.0, 0.0, 0.0), sharp_deg=34.0)
crd = load_smooth_stl({repr(cradle_stl)},   "BellyCradle",    (0.28, 0.39, 0.52, 1.0), offset=(30.0, 0.0, 0.0),  sharp_deg=34.0)

bpy.context.view_layer.update()

mins, maxs = [], []
for o in (ped, crd):
    for c in o.bound_box:
        wc = o.matrix_world @ mathutils.Vector(c)
        mins.append(wc)
        maxs.append(wc)

min_v = mathutils.Vector((min(v.x for v in mins), min(v.y for v in mins), min(v.z for v in mins)))
max_v = mathutils.Vector((max(v.x for v in maxs), max(v.y for v in maxs), max(v.z for v in maxs)))
center = 0.5 * (min_v + max_v)
dims = max_v - min_v
diag = dims.length
d = max(diag * 2.6, 150.0)

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = diag * 1.12
cam_data.clip_start = 1.0
cam_data.clip_end = 2000.0
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam

target = bpy.data.objects.new("Target", None)
target.location = center
bpy.context.collection.objects.link(target)
trk = cam.constraints.new(type='TRACK_TO')
trk.target = target
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'OBJECT'
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.85
sh.cavity_valley_factor = 0.95
sh.show_shadows = True
sh.shadow_intensity = 0.28

scene.render.film_transparent = True
scene.render.resolution_x = 960
scene.render.resolution_y = 720

views = [
    ("iso",   center + mathutils.Vector((d * 0.66, -d * 0.74, d * 0.52)), diag * 1.08),
    ("front", center + mathutils.Vector((0.0, -d, 0.0)),                   diag * 1.04),
    ("right", center + mathutils.Vector((d, 0.0, 0.0)),                    diag * 1.02),
    ("top",   center + mathutils.Vector((0.0, -0.01, d)),                  diag * 0.98),
]
for name, loc, sc in views:
    cam.location = loc
    cam_data.ortho_scale = sc
    bpy.context.view_layer.update()
    scene.render.filepath = "{tmp_dir}/" + name + ".png"
    bpy.ops.render.render(write_still=True)
"""
        subprocess.run(
            ["blender", "-b", "--python-expr", blender_code],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        m_ped = Mesh.Mesh(pedestal_stl).BoundBox
        m_crd = Mesh.Mesh(cradle_stl).BoundBox
        compose_quad_sheet(
            [
                (f"{tmp_dir}/iso.png",   "1. 3/4 Isometric Print-Plate Layout (Both Parts Flat on Z=0)"),
                (f"{tmp_dir}/front.png", "2. Front View (-Y: Pebble Dome +0.40mm Text & Cradle Bore)"),
                (f"{tmp_dir}/right.png", "3. Right Side View (+X: Swept Contrail Fin & Scalloped Pod)"),
                (f"{tmp_dir}/top.png",   "4. Top Plan View (+Z: Teardrop Base, Tenon & Yehudi Stops)"),
            ],
            header_title="Iteration 2.1 'Contrail Swoosh' Heavy-Duty 148g Stand — Print-Plate Diagnostic Views",
            header_sub=(
                f"swoosh_pedestal: {m_ped.XLength:.1f}x{m_ped.YLength:.1f}x{m_ped.ZLength:.1f} mm  |  "
                f"belly_cradle: {m_crd.XLength:.1f}x{m_crd.YLength:.1f}x{m_crd.ZLength:.1f} mm  |  "
                "Pure 3D Print on Z=0 with ZERO Supports"
            ),
            out_png=out_png,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def export_temp_meshes_for_scene(tmp_dir, cradle_explode_n_mm=0.02, plane_explode_n_mm=0.0, plane_slide_s=0.15):
    """Export assembled/exploded cradle and 1:500 Boeing 747-400 sub-meshes into tmp_dir."""
    _, cradle_local = bs.build_swoosh_pedestal(), bs.build_belly_cradle_local()
    # Wait: reuse swoosh_pedestal.stl from disk if already built, only build cradle_local!
    return None


def write_scene_stls(tmp_dir, cradle_local, cradle_explode_n_mm, plane_explode_n_mm, plane_slide_s=0.15):
    cradle_placed = bs.place_belly_cradle_assembled(cradle_local, explode_n_mm=cradle_explode_n_mm)
    cradle_stl_placed = os.path.join(tmp_dir, "cradle_placed.stl")
    mc = Mesh.Mesh()
    mc.addFacets(cradle_placed.tessellate(0.022))
    mc.write(cradle_stl_placed)

    ac = bs.build_reference_747_400(slide_offset_s=plane_slide_s, explode_n_mm=plane_explode_n_mm)
    part_files = {}
    for name, shape in ac.items():
        p_stl = os.path.join(tmp_dir, f"ref_{name}.stl")
        m = Mesh.Mesh()
        m.addFacets(shape.tessellate(0.045))
        m.write(p_stl)
        part_files[name] = p_stl
    return cradle_stl_placed, part_files


def render_exploded_view(pedestal_stl, cradle_local, out_png):
    """Render a dedicated high-resolution 3-tier Exploded Assembly Diagram:
       - Left (1180x840): 3/4 Hero Exploded Perspective with 3D-projected assembly axis vectors & badges
       - Top-Right (740x408): Side Orthographic Exploded Alignment (12° n_hat Axis)
       - Bottom-Right (740x408): Underside Close-Up of Stadium Tenon -> Gothic-Arch Mortise Socket
    """
    tmp_dir = tempfile.mkdtemp(prefix="b747_v2_exp_")
    try:
        exp_cradle_n = 25.0
        exp_plane_n = 58.0
        cradle_exp_stl, part_files = write_scene_stls(
            tmp_dir, cradle_local, cradle_explode_n_mm=exp_cradle_n, plane_explode_n_mm=exp_plane_n, plane_slide_s=0.15
        )

        # Compute exact 3D anchor coordinates along the assembly lines for 2D projection in Blender!
        p_tenon_base = bs.aircraft_pt(0.0, bs.JOINT_S_CENTER, bs.CRADLE_KEEL_H)
        p_tenon_tip = bs.aircraft_pt(0.0, bs.JOINT_S_CENTER, bs.CRADLE_KEEL_H + bs.TENON_HEIGHT)
        p_mortise_entry = bs.aircraft_pt(0.0, bs.JOINT_S_CENTER, bs.CRADLE_KEEL_H + exp_cradle_n)
        p_fwd_saddle = bs.aircraft_pt(0.0, -23.0, exp_cradle_n)
        p_aft_saddle = bs.aircraft_pt(0.0, 22.7, exp_cradle_n)
        p_fwd_belly = bs.aircraft_pt(0.0, -23.0, exp_plane_n)
        p_aft_belly = bs.aircraft_pt(0.0, 22.7, exp_plane_n)

        anchors = {
            "tenon_tip": [p_tenon_tip.x, p_tenon_tip.y, p_tenon_tip.z],
            "mortise_entry": [p_mortise_entry.x, p_mortise_entry.y, p_mortise_entry.z],
            "fwd_saddle": [p_fwd_saddle.x, p_fwd_saddle.y, p_fwd_saddle.z],
            "fwd_belly": [p_fwd_belly.x, p_fwd_belly.y, p_fwd_belly.z],
            "aft_saddle": [p_aft_saddle.x, p_aft_saddle.y, p_aft_saddle.z],
            "aft_belly": [p_aft_belly.x, p_aft_belly.y, p_aft_belly.z],
            "lbl_pedestal": [0.0, -25.0, 12.0],
            "lbl_cradle": [0.0, -20.0, p_mortise_entry.z + 10.0],
            "lbl_plane": [0.0, -35.0, p_fwd_belly.z + 12.0],
        }
        anchors_json = os.path.join(tmp_dir, "anchors.json")
        proj_json = os.path.join(tmp_dir, "projected.json")
        with open(anchors_json, "w") as f:
            json.dump(anchors, f)

        blender_code = f"""
import bpy, mathutils, math, json
from bpy_extras.object_utils import world_to_camera_view
{BLENDER_SMOOTH_HELPER}

bpy.ops.wm.read_factory_settings(use_empty=True)

load_smooth_stl({repr(pedestal_stl)},   "Pedestal",     (0.17, 0.21, 0.27, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(cradle_exp_stl)}, "BellyCradle",  (0.27, 0.40, 0.55, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['fuselage'])},       "Fuselage",     (0.95, 0.93, 0.89, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['belly_fairing'])},  "BellyFairing", (0.76, 0.77, 0.79, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['wings_and_tail'])}, "WingsAndTail", (0.85, 0.21, 0.19, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['engines'])},        "Engines",      (0.86, 0.87, 0.89, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['nose_gear'])},      "NoseGear",     (0.14, 0.14, 0.16, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['wing_main_gear'])}, "WingMainGear", (0.14, 0.14, 0.16, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['body_main_gear'])}, "BodyMainGear", (0.14, 0.14, 0.16, 1.0), sharp_deg=34.0)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'OBJECT'
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.85
sh.cavity_valley_factor = 0.95
sh.show_shadows = True
sh.shadow_intensity = 0.30
scene.render.film_transparent = True

cam_data = bpy.data.cameras.new("Cam")
cam_data.clip_start = 1.0
cam_data.clip_end = 2500.0
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam

target = bpy.data.objects.new("Target", None)
bpy.context.collection.objects.link(target)
trk = cam.constraints.new(type='TRACK_TO')
trk.target = target
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

with open({repr(anchors_json)}) as f:
    anchors = json.load(f)

proj_out = {{}}

def render_shot(name, rx, ry, ctype, param, cloc, tloc):
    scene.render.resolution_x = rx
    scene.render.resolution_y = ry
    cam_data.type = ctype
    if ctype == 'ORTHO':
        cam_data.ortho_scale = param
    else:
        cam_data.lens = param
    cam.location = cloc
    target.location = tloc
    bpy.context.view_layer.update()
    pts_2d = {{}}
    for k, xyz in anchors.items():
        co_ndc = world_to_camera_view(scene, cam, mathutils.Vector(xyz))
        pts_2d[k] = [co_ndc.x * rx, (1.0 - co_ndc.y) * ry]
    proj_out[name] = pts_2d
    scene.render.filepath = "{tmp_dir}/" + name + ".png"
    bpy.ops.render.render(write_still=True)

render_shot("exp_hero",  1180, 840, 'PERSP', 46.0, (205.0, -235.0, 165.0), (0.0, 10.0, 73.0))
render_shot("exp_side",   740, 408, 'ORTHO', 336.0, (300.0, 8.0, 81.0),    (0.0, 8.0, 81.0))
render_shot("exp_joint",  740, 408, 'PERSP', 60.0, (78.0, -82.0, 50.0),    (0.0, 2.0, 67.5))

with open({repr(proj_json)}, "w") as f:
    json.dump(proj_out, f)
"""
        subprocess.run(
            ["blender", "-b", "--python-expr", blender_code],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        with open(proj_json) as f:
            proj = json.load(f)

        # Compose Widescreen Exploded Poster (1992 x 964)
        pad = 24
        header_h = 92
        w_left, h_left = 1180, 840
        w_right, h_right = 740, 408
        W = pad * 3 + w_left + w_right
        H = header_h + pad * 2 + h_left

        canvas = Image.new("RGB", (W, H), (244, 247, 251))
        draw = ImageDraw.Draw(canvas)
        f_title = load_font(26, bold=True)
        f_sub = load_font(17, bold=False)
        f_lbl = load_font(18, bold=True)
        f_badge = load_font(15, bold=True)

        draw.text(
            (pad, 18),
            "Herpa 512091 Boeing 747-400 'Konark' — 2-Piece Contrail Swoosh Exploded View",
            fill=(22, 28, 36),
            font=f_title,
        )
        draw.text(
            (pad, 54),
            "Tool-Free Keyed Press-Fit Assembly Along 12° Flight Axis  |  "
            "① Contrail Swoosh Pedestal  ->  ② Slim Scalloped Belly Pod  ->  ③ 1:500 Boeing 747-400",
            fill=(82, 94, 110),
            font=f_sub,
        )

        def make_gradient_card(w, h, png_path):
            card = Image.new("RGB", (w, h), (255, 255, 255))
            cd = ImageDraw.Draw(card)
            for yy in range(h):
                t = yy / max(1, h - 1)
                cv = int(253 - 12 * t)
                cd.line([(0, yy), (w, yy)], fill=(cv, cv + 1, min(255, cv + 4)))
            im = Image.open(png_path).convert("RGBA")
            card.paste(im, (0, 0), im)
            return card

        # 1) Left Main Hero Exploded Panel
        x_l, y_l = pad, header_h + pad
        hero_card = make_gradient_card(w_left, h_left, f"{tmp_dir}/exp_hero.png")
        hd = ImageDraw.Draw(hero_card)
        ph = proj["exp_hero"]
        # Draw exact 3D-projected dashed assembly vectors!
        draw_dashed_line(hd, ph["tenon_tip"], ph["mortise_entry"], fill=(46, 112, 200), width=3)
        draw_dashed_line(hd, ph["fwd_saddle"], ph["fwd_belly"], fill=(205, 68, 62), width=2)
        draw_dashed_line(hd, ph["aft_saddle"], ph["aft_belly"], fill=(205, 68, 62), width=2)

        # Callout pills in left margin with subtle leader lines
        b3 = draw_pill_badge(hd, (26, 155), "③ Herpa 512091 747-400 'Konark'", f_badge, bg_rgb=(176, 44, 40))
        b2 = draw_pill_badge(hd, (26, 415), "② Slim Belly Cradle Pod (Zero Supports)", f_badge, bg_rgb=(54, 82, 114))
        b1 = draw_pill_badge(hd, (26, 685), "① Contrail Swoosh Pedestal (+0.4mm Text)", f_badge, bg_rgb=(36, 44, 56))
        hd.line([(b3[2], 0.5 * (b3[1] + b3[3])), tuple(ph["lbl_plane"])], fill=(176, 44, 40), width=2)
        hd.line([(b2[2], 0.5 * (b2[1] + b2[3])), tuple(ph["lbl_cradle"])], fill=(54, 82, 114), width=2)
        hd.line([(b1[2], 0.5 * (b1[1] + b1[3])), tuple(ph["lbl_pedestal"])], fill=(36, 44, 56), width=2)

        draw_pill_badge(hd, (14, 12), "1. 3/4 Exploded Assembly Perspective (Along 12° Climb Axis)", f_lbl, bg_rgb=(248, 250, 253), fg_rgb=(28, 38, 50), pad_x=11, pad_y=5)
        canvas.paste(hero_card, (x_l, y_l))
        draw.rectangle([x_l, y_l, x_l + w_left, y_l + h_left], outline=(210, 217, 226), width=2)

        # 2) Top-Right Side Orthographic Exploded Panel
        x_r = pad * 2 + w_left
        y_rt = header_h + pad
        side_card = make_gradient_card(w_right, h_right, f"{tmp_dir}/exp_side.png")
        sd = ImageDraw.Draw(side_card)
        ps = proj["exp_side"]
        draw_dashed_line(sd, ps["tenon_tip"], ps["mortise_entry"], fill=(46, 112, 200), width=3)
        draw_dashed_line(sd, ps["fwd_saddle"], ps["fwd_belly"], fill=(205, 68, 62), width=2)
        draw_dashed_line(sd, ps["aft_saddle"], ps["aft_belly"], fill=(205, 68, 62), width=2)
        draw_pill_badge(sd, (12, 10), "2. Side Alignment (Coaxial Saddles & OG Gear Free)", f_lbl, bg_rgb=(248, 250, 253), fg_rgb=(28, 38, 50), pad_x=10, pad_y=5)
        canvas.paste(side_card, (x_r, y_rt))
        draw.rectangle([x_r, y_rt, x_r + w_right, y_rt + h_right], outline=(210, 217, 226), width=2)

        # 3) Bottom-Right Underside Keyed Joint Zoom Panel
        y_rb = y_rt + h_right + pad
        joint_card = make_gradient_card(w_right, h_right, f"{tmp_dir}/exp_joint.png")
        jd = ImageDraw.Draw(joint_card)
        pj = proj["exp_joint"]
        draw_dashed_line(jd, pj["tenon_tip"], pj["mortise_entry"], fill=(46, 112, 200), width=3)
        draw_pill_badge(jd, (12, 10), "3. Underside Keyed Joint (Stadium Tenon -> Gothic Mortise)", f_lbl, bg_rgb=(248, 250, 253), fg_rgb=(28, 38, 50), pad_x=10, pad_y=5)
        canvas.paste(joint_card, (x_r, y_rb))
        draw.rectangle([x_r, y_rb, x_r + w_right, y_rb + h_right], outline=(210, 217, 226), width=2)

        canvas.save(out_png)
        print(f"  -> Saved sheet: {out_png}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def render_assembly_preview(pedestal_stl, cradle_local, out_png):
    """Render 4-panel studio showcase of the assembled Contrail Swoosh Stand + Air India 747-400."""
    tmp_dir = tempfile.mkdtemp(prefix="b747_v2_asm_")
    try:
        cradle_asm_stl, part_files = write_scene_stls(
            tmp_dir, cradle_local, cradle_explode_n_mm=0.02, plane_explode_n_mm=0.0, plane_slide_s=0.15
        )

        blender_code = f"""
import bpy, mathutils, math
{BLENDER_SMOOTH_HELPER}

bpy.ops.wm.read_factory_settings(use_empty=True)

# Sleek unified executive titanium-charcoal finish on both mated stand components
load_smooth_stl({repr(pedestal_stl)},   "Pedestal",    (0.18, 0.22, 0.28, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(cradle_asm_stl)}, "BellyCradle", (0.20, 0.25, 0.32, 1.0), sharp_deg=34.0)

load_smooth_stl({repr(part_files['fuselage'])},       "Fuselage",     (0.95, 0.93, 0.89, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['belly_fairing'])},  "BellyFairing", (0.76, 0.77, 0.79, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['wings_and_tail'])}, "WingsAndTail", (0.85, 0.21, 0.19, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['engines'])},        "Engines",      (0.86, 0.87, 0.89, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['nose_gear'])},      "NoseGear",     (0.14, 0.14, 0.16, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['wing_main_gear'])}, "WingMainGear", (0.14, 0.14, 0.16, 1.0), sharp_deg=34.0)
load_smooth_stl({repr(part_files['body_main_gear'])}, "BodyMainGear", (0.14, 0.14, 0.16, 1.0), sharp_deg=34.0)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'OBJECT'
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 0.85
sh.cavity_valley_factor = 0.95
sh.show_shadows = True
sh.shadow_intensity = 0.32

scene.render.film_transparent = True
scene.render.resolution_x = 960
scene.render.resolution_y = 720

cam_data = bpy.data.cameras.new("Cam")
cam_data.clip_start = 1.0
cam_data.clip_end = 2500.0
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam

target = bpy.data.objects.new("Target", None)
bpy.context.collection.objects.link(target)
trk = cam.constraints.new(type='TRACK_TO')
trk.target = target
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

shots = [
    ("hero_iso",   'PERSP', 46.0, (172.0, -196.0, 130.0), (0.0, 3.0, 46.0)),
    ("side_ortho", 'ORTHO', 178.0, (280.0, 8.5, 50.0),    (0.0, 8.5, 50.0)),
    ("pod_zoom",   'PERSP', 56.0, (84.0, -58.0, 53.0),    (0.0, 3.0, 65.0)),
    ("plaque_mac", 'PERSP', 64.0, (26.0, -100.0, 46.0),   (0.0, -18.5, 6.5)),
]

for fname, ctype, param, cloc, tloc in shots:
    cam_data.type = ctype
    if ctype == 'ORTHO':
        cam_data.ortho_scale = param
    else:
        cam_data.lens = param
    cam.location = cloc
    target.location = tloc
    bpy.context.view_layer.update()
    scene.render.filepath = "{tmp_dir}/" + fname + ".png"
    bpy.ops.render.render(write_still=True)
"""
        subprocess.run(
            ["blender", "-b", "--python-expr", blender_code],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        compose_quad_sheet(
            [
                (f"{tmp_dir}/hero_iso.png",   "1. 3/4 Showcase Pose (Contrail Swoosh Fin + Compact Pebble Base)"),
                (f"{tmp_dir}/side_ortho.png", "2. Pure Side Profile (Swept Airfoil Fin & All 5 OG Bogies Free)"),
                (f"{tmp_dir}/pod_zoom.png",   "3. Close-Up: Slim Scalloped Belly Pod & Yehudi Wing-Root Stop"),
                (f"{tmp_dir}/plaque_mac.png", "4. Macro: Smooth Pebble Dome & +0.40mm Conformal Micro-Text"),
            ],
            header_title="Herpa 512091 Air India Boeing 747-400 'Konark' (VT-ESM) — Heavy-Duty 148g Contrail Swoosh",
            header_sub=(
                "58x78x6.2mm Smooth River-Pebble Base (>22° Stability @ 148g)  |  "
                "6.8mm Swept NACA Fin  |  <0.50 MPa Creep-Proof Spine"
            ),
            out_png=out_png,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main():
    pedestal_stl = os.path.join(PROJECT_DIR, "swoosh_pedestal.stl")
    cradle_stl = os.path.join(PROJECT_DIR, "belly_cradle.stl")
    if not (os.path.exists(pedestal_stl) and os.path.exists(cradle_stl)):
        _, cradle_local = bs.export_deliverables(PROJECT_DIR)
    else:
        cradle_local = bs.build_belly_cradle_local()

    diag_png = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
    exp_png = os.path.join(PREVIEWS_DIR, "exploded_view.png")
    asm_png = os.path.join(PREVIEWS_DIR, "assembly_preview.png")

    print("Rendering Iteration 2.1 smooth studio previews (Diagnostic, Exploded & Assembly)...")
    render_diagnostic_views(pedestal_stl, cradle_stl, diag_png)
    render_exploded_view(pedestal_stl, cradle_local, exp_png)
    render_assembly_preview(pedestal_stl, cradle_local, asm_png)


if __name__ == "__main__":
    main()
