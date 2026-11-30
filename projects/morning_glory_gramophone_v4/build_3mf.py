#!/usr/bin/env python3
"""Bambu Lab A1 .3mf plate suite for the Morning-Glory Gramophone (Ideator-05, Node 260).

Builds two OPC/3MF packages from the verified STLs (pure Python, no slicer needed):
  morning_glory_a1_production_plates.3mf  10 single-spool plates (both editions), 'by layer', counts sized for a
                                          16-unit run (drum and horn plates repeat 4x; small-part plates 1x)
  morning_glory_a1_express_byobject.3mf   2 kit plates (one complete small-part kit per edition), 'by object',
                                          AMS lite per-object filament, tallest object last

Package layout follows the campaign convention: 3D/3dmodel.model (meshes + build items in bed coordinates),
Metadata/model_settings.config (objects, per-object filament/brim, plates with model_instance identify_ids),
Metadata/slice_info.config (per-plate prediction seconds, weight grams, filament used_m/used_g),
Metadata/project_settings.json, Metadata/plate_N.json, Metadata/plate_N.png (384 px top view) and
Metadata/plate_N.gcode. HONESTY NOTE: the embedded G-code is a FIRST-LAYER OUTLINE PROOF (homes, heats, traces each
instance's first-layer convex outline at Z 0.20 in print order, parks) so an operator can check placement and bed
adhesion in ~2 min. Production G-code must come from re-slicing this project in Bambu Studio. Grams are the
dfm_audit.py estimates and times use the campaign app.js model (grams / 22 g/h), so slice_info stays in exact
parity with PROJECT_LOG.md; real slicer numbers will differ.

Usage: python3 build_3mf.py            # build both packages + previews/a1_3mf_plates_sheet.png
       python3 build_3mf.py --verify   # verify the written packages and write morning_glory_3mf_verification_report.json
       python3 build_3mf.py --verify --report /tmp/r.json   # same checks, report written elsewhere (no side effects)
"""

import hashlib
import io
import json
import math
import os
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
BED = 256.0
G_PER_H = 22.0                 # app.js print-rate model
SETUP_S = 300                  # heat + home + level per plate
FIL_G_PER_M = 2.98             # 1.75 mm PLA
MARGIN_MIN = 5.0
GAP_LAYER_MIN = 5.0
GAP_OBJECT_MIN = 35.0          # toolhead clearance for by-object plates
ROD_CLEAR_H = 20.0             # A1 extruder_clearance_height_to_rod: only the last object may be taller

PARTS = {  # stl, grams (dfm_audit est_pla_grams), brim mm
    "cabinet_drum": ("cabinet_drum.stl", 38.3, 0.0),
    "swan_neck": ("swan_neck.stl", 9.8, 8.0),
    "morning_glory_bloom": ("morning_glory_bloom.stl", 39.0, 0.0),
    "record_platter": ("record_platter.stl", 5.6, 0.0),
    "tonearm": ("tonearm.stl", 1.5, 0.0),
    "ipomoea_bloom": ("ipomoea_bloom.stl", 39.2, 0.0),
    "heart_leaf_clip": ("heart_leaf_clip.stl", 1.7, 0.0),
}
SPOOLS = {"matte-cream": "#F2EAD8", "silk-antique-brass": "#C9A050", "matte-black": "#1E1E20",
          "sakura-pink": "#F4B4C4", "botanical-sage": "#6B9E82", "hemp-rope": "#B9996B", "charcoal-slate": "#3A3F45"}
UNIT = {"classic": ["cabinet_drum", "swan_neck", "morning_glory_bloom", "record_platter", "tonearm"],
        "ipomoea": ["cabinet_drum", "swan_neck", "ipomoea_bloom", "record_platter", "tonearm", "heart_leaf_clip"]}


def grid(nx, ny, px, py):
    x0 = BED / 2 - (nx - 1) * px / 2
    y0 = BED / 2 - (ny - 1) * py / 2
    return [(x0 + i * px, y0 + j * py) for j in range(ny) for i in range(nx)]


Q4 = grid(2, 2, 128.0, 128.0)
PRODUCTION = [  # name, spool, part, positions, repeats per 16-unit run, editions
    ("P01_Cream_Drums_4up", "matte-cream", "cabinet_drum", Q4, 4, "classic+ipomoea"),
    ("P02_SilkBrass_Horns_4up", "silk-antique-brass", "morning_glory_bloom", Q4, 4, "classic"),
    ("P03_SilkBrass_Necks_16up_brim8", "silk-antique-brass", "swan_neck", grid(4, 4, 60.0, 62.0), 1, "classic"),
    ("P04_SilkBrass_Tonearms_16up", "silk-antique-brass", "tonearm", grid(4, 4, 60.0, 30.0), 1, "classic"),
    ("P05_Black_Records_16up", "matte-black", "record_platter", grid(4, 4, 62.0, 62.0), 1, "classic"),
    ("P06_Sakura_Corollas_4up", "sakura-pink", "ipomoea_bloom", Q4, 4, "ipomoea"),
    ("P07_Sage_Necks_16up_brim8", "botanical-sage", "swan_neck", grid(4, 4, 60.0, 62.0), 1, "ipomoea"),
    ("P08_Sage_HeartLeafClips_16up", "botanical-sage", "heart_leaf_clip", grid(4, 4, 60.0, 40.0), 1, "ipomoea"),
    ("P09_Hemp_Tonearms_16up", "hemp-rope", "tonearm", grid(4, 4, 60.0, 30.0), 1, "ipomoea"),
    ("P10_Charcoal_Records_16up", "charcoal-slate", "record_platter", grid(4, 4, 62.0, 62.0), 1, "ipomoea"),
]
EXPRESS = [  # name, [(part, spool, (x, y))] in print order (tallest last)
    ("E01_Ipomoea_Kit_ByObject", [("heart_leaf_clip", "botanical-sage", (52.0, 52.0)),
                                  ("record_platter", "charcoal-slate", (52.0, 200.0)),
                                  ("tonearm", "hemp-rope", (196.0, 40.0)),
                                  ("swan_neck", "botanical-sage", (186.0, 182.0))]),
    ("E02_Classic_Kit_ByObject", [("record_platter", "matte-black", (60.0, 60.0)),
                                  ("tonearm", "silk-antique-brass", (196.0, 52.0)),
                                  ("swan_neck", "silk-antique-brass", (128.0, 186.0))]),
]


def read_stl(path):
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack_from("<I", data, 80)[0]
    verts, index, tris = [], {}, []
    for k in range(n):
        vals = struct.unpack_from("<12f", data, 84 + 50 * k)
        ids = []
        for j in range(3):
            v = (round(vals[3 + 3 * j], 5), round(vals[4 + 3 * j], 5), round(vals[5 + 3 * j], 5))
            if v not in index:
                index[v] = len(verts)
                verts.append(v)
            ids.append(index[v])
        if len(set(ids)) == 3:
            tris.append(tuple(ids))
    xs, ys, zs = zip(*verts)
    cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    verts = [(x - cx, y - cy, z - min(zs)) for (x, y, z) in verts]     # centre XY, sit on the bed
    return verts, tris


def convex_hull(pts):
    P = sorted(set(pts))
    if len(P) < 3:
        return P

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


class Mesh:
    def __init__(self, name):
        stl, grams, brim = PARTS[name]
        self.name, self.grams, self.brim = name, grams, brim
        self.verts, self.tris = read_stl(os.path.join(HERE, stl))
        xs, ys, zs = zip(*self.verts)
        self.bbox = (min(xs), max(xs), min(ys), max(ys), 0.0, max(zs))
        self.first_layer = convex_hull([(round(x, 3), round(y, 3)) for (x, y, z) in self.verts if z <= 0.25])


def plate_png(instances, meshes):
    """384 px top view: every triangle projected, flat-shaded by its normal, painter-sorted by height."""
    S = 384
    k = S / BED
    img = Image.new("RGB", (S, S), (236, 236, 238))
    dr = ImageDraw.Draw(img)
    for g in range(0, 257, 32):
        dr.line([(g * k, 0), (g * k, S)], fill=(222, 222, 226))
        dr.line([(0, g * k), (S, g * k)], fill=(222, 222, 226))
    faces = []
    for inst in instances:
        m = meshes[inst["part"]]
        hexc = SPOOLS[inst["spool"]].lstrip("#")
        base = tuple(int(hexc[i:i + 2], 16) for i in (0, 2, 4))
        ox, oy = inst["xy"]
        if m.brim > 0:
            hull = convex_hull([(x, y) for (x, y, z) in m.verts if z <= 0.25])
            ring = [(ox + x * (1 + m.brim / max(1e-6, math.hypot(x, y))), oy + y * (1 + m.brim / max(1e-6, math.hypot(x, y))))
                    for (x, y) in hull]
            faces.append((-1.0, [(px * k, S - py * k) for px, py in ring], tuple(min(255, c + 30) for c in base)))
        for (a, b, c) in m.tris:
            A, B, C = m.verts[a], m.verts[b], m.verts[c]
            ux, uy, uz = B[0] - A[0], B[1] - A[1], B[2] - A[2]
            vx, vy, vz = C[0] - A[0], C[1] - A[1], C[2] - A[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            shade = 0.55 + 0.45 * abs(nz) / ln
            col = tuple(int(ch * shade) for ch in base)
            faces.append((max(A[2], B[2], C[2]),
                          [((ox + P[0]) * k, S - (oy + P[1]) * k) for P in (A, B, C)], col))
    faces.sort(key=lambda f: f[0])
    for _, poly, col in faces:
        dr.polygon(poly, fill=col)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def outline_gcode(plate_name, seq, spool_desc, instances, meshes):
    """FIRST-LAYER OUTLINE PROOF: home, heat, trace each instance's first-layer hull at Z 0.20 in print order, park."""
    e_per_mm = (0.42 * 0.20) / (math.pi * 0.875 ** 2)
    L = [f"; === MORNING-GLORY GRAMOPHONE v4.3 | BAMBU A1 | {plate_name} ===",
         f"; Sequence: {seq} | Filament: {spool_desc}",
         "; FIRST-LAYER OUTLINE PROOF ONLY (placement + bed-adhesion check, ~2 min).",
         "; Production G-code: open this project in Bambu Studio and re-slice (0.20 mm Standard @BBL A1).",
         "G21 ; mm", "G90 ; absolute XYZ", "M83 ; relative E", "M140 S65 ; textured PEI 65 C", "M104 S220 ; PLA 220 C",
         "G28 ; home all axes", "M190 S65", "M109 S220", "G0 Z5.00 F3000", "; EXECUTABLE_BLOCK_START"]
    for order, inst in enumerate(instances, start=1):
        hull = meshes[inst["part"]].first_layer
        ox, oy = inst["xy"]
        pts = [(ox + x, oy + y) for (x, y) in hull] + [(ox + hull[0][0], oy + hull[0][1])]
        L.append(f"; OBJECT_START order={order} id={inst['identify_id']} name={inst['name']}")
        L.append(f"G0 X{pts[0][0]:.2f} Y{pts[0][1]:.2f} F7200")
        L.append("G0 Z0.20 F3000")
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L.append(f"G1 X{x1:.2f} Y{y1:.2f} E{math.hypot(x1 - x0, y1 - y0) * e_per_mm:.4f} F1800")
        L.append("G0 Z2.00 F3000")
        L.append(f"; OBJECT_END order={order} id={inst['identify_id']} name={inst['name']}")
    L += ["; EXECUTABLE_BLOCK_END", "G1 E-0.80 F2400 ; retract", "G0 Z15.00 F3000 ; clear the parts",
          "G0 X128.00 Y250.00 F6000 ; park", "M140 S0", "M104 S0", "M84", ""]
    return "\n".join(L)


def build_package(path, plates, seq, meshes):
    used = []
    for p in plates:
        for inst in p["instances"]:
            if inst["part"] not in used:
                used.append(inst["part"])
    obj_id = {name: i + 1 for i, name in enumerate(used)}
    # 3D model
    model = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
             'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">',
             ' <metadata name="Application">Ideator05-MorningGlory-A1-PlateCompiler-v1.0</metadata>',
             f' <metadata name="BambuA1_PrintSequence">{seq}</metadata>', ' <resources>']
    for name in used:
        m = meshes[name]
        model.append(f'  <object id="{obj_id[name]}" type="model" name="{name}">')
        model.append('   <mesh>')
        model.append('    <vertices>')
        model += [f'     <vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for (x, y, z) in m.verts]
        model.append('    </vertices>')
        model.append('    <triangles>')
        model += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for (a, b, c) in m.tris]
        model.append('    </triangles>')
        model.append('   </mesh>')
        model.append('  </object>')
    model.append(' </resources>')
    model.append(' <build>')
    for p in plates:
        for inst in p["instances"]:
            x, y = inst["xy"]
            model.append(f'  <item objectid="{obj_id[inst["part"]]}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0" '
                         f'p:UUID="mg-{p["index"]}-{inst["identify_id"]}" printable="1"/>')
    model.append(' </build>')
    model.append('</model>')
    # model_settings.config
    ms = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']
    for name in used:
        m = meshes[name]
        ms += [f' <object id="{obj_id[name]}">', f'  <metadata key="name" value="{name}"/>',
               f'  <metadata key="brim_type" value="{"outer_only" if m.brim > 0 else "no_brim"}"/>',
               f'  <metadata key="brim_width" value="{m.brim:.1f}"/>', '  <metadata key="enable_support" value="0"/>',
               ' </object>']
    for p in plates:
        ms += [' <plate>', f'  <metadata key="plater_id" value="{p["index"]}"/>',
               f'  <metadata key="plater_name" value="{p["name"]}"/>', f'  <metadata key="print_sequence" value="{seq}"/>',
               f'  <metadata key="filament_spool" value="{p["spool_desc"]}"/>',
               f'  <metadata key="repeat_per_16_units" value="{p["repeat"]}"/>',
               f'  <metadata key="thumbnail_file" value="Metadata/plate_{p["index"]}.png"/>',
               f'  <metadata key="gcode_file" value="Metadata/plate_{p["index"]}.gcode"/>']
        for order, inst in enumerate(p["instances"], start=1):
            ms += ['  <model_instance>', f'   <metadata key="object_id" value="{obj_id[inst["part"]]}"/>',
                   f'   <metadata key="identify_id" value="{inst["identify_id"]}"/>',
                   f'   <metadata key="plate_id" value="{p["index"]}"/>', f'   <metadata key="print_order" value="{order}"/>',
                   f'   <metadata key="filament" value="{inst["spool"]}"/>',
                   f'   <metadata key="instance_name" value="{inst["name"]}"/>', '  </model_instance>']
        ms.append(' </plate>')
    ms.append('</config>')
    # slice_info.config
    si = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>', ' <header>',
          '  <header_item key="X-BBL-Client-Type" value="slicer"/>',
          '  <header_item key="X-Orion-Note" value="app.js model estimates (dfm grams, 22 g/h); re-slice for production"/>',
          ' </header>']
    for p in plates:
        si += [' <plate>', f'  <metadata key="index" value="{p["index"]}"/>', '  <metadata key="printer_model_id" value="N2S"/>',
               '  <metadata key="nozzle_diameters" value="0.4"/>', f'  <metadata key="print_sequence" value="{seq}"/>']
        si += [f'  <object identify_id="{i["identify_id"]}" name="{i["name"]}" skipped="false"/>' for i in p["instances"]]
        si += [f'  <metadata key="prediction" value="{p["prediction_s"]}"/>', f'  <metadata key="weight" value="{p["weight_g"]:.1f}"/>']
        for spool, g in p["by_spool"].items():
            si.append(f'  <filament type="PLA" spool="{spool}" color="{SPOOLS[spool]}" used_m="{g / FIL_G_PER_M:.2f}" '
                      f'used_g="{g:.1f}"/>')
        si.append(' </plate>')
    si.append('</config>')
    proj = {"printer_model": "Bambu Lab A1", "printable_area": ["0x0", "256x0", "256x256", "0x256"],
            "printable_height": "256", "nozzle_diameter": ["0.4"], "print_settings_id": "0.20mm Standard @BBL A1",
            "layer_height": "0.2", "wall_loops": "3", "sparse_infill_density": "15%", "print_sequence": seq,
            "enable_support": "0", "extruder_clearance_radius": "73.0",
            "extruder_clearance_height_to_rod": f"{ROD_CLEAR_H:.1f}", "ams": "AMS lite 4-slot" if seq == "by object" else "none",
            "filament_colour": sorted({SPOOLS[i["spool"]] for p in plates for i in p["instances"]})}
    files = {"[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?>\n'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
             ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
             ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
             ' <Default Extension="config" ContentType="text/xml"/>\n <Default Extension="json" ContentType="application/json"/>\n'
             ' <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/plain"/>\n</Types>\n',
             "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?>\n'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
             ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
             'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n',
             "3D/3dmodel.model": "\n".join(model) + "\n", "Metadata/model_settings.config": "\n".join(ms) + "\n",
             "Metadata/slice_info.config": "\n".join(si) + "\n",
             "Metadata/project_settings.json": json.dumps(proj, indent=2) + "\n"}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in files.items():
            zf.writestr(name, text)
        for p in plates:
            zf.writestr(f"Metadata/plate_{p['index']}.json", json.dumps(
                {k: p[k] for k in ("index", "name", "spool_desc", "repeat", "prediction_s", "weight_g", "editions")}
                | {"instances": [{"identify_id": i["identify_id"], "name": i["name"], "part": i["part"], "filament": i["spool"],
                                  "center_xy_mm": list(i["xy"])} for i in p["instances"]]}, indent=2) + "\n")
            zf.writestr(f"Metadata/plate_{p['index']}.png", plate_png(p["instances"], meshes))
            zf.writestr(f"Metadata/plate_{p['index']}.gcode",
                        outline_gcode(p["name"], seq, p["spool_desc"], p["instances"], meshes))


def make_plates(meshes):
    prod, ident = [], 100
    for idx, (name, spool, part, pos, rep, eds) in enumerate(PRODUCTION, start=1):
        insts = []
        for n, xy in enumerate(pos, start=1):
            ident += 1
            insts.append({"part": part, "spool": spool, "xy": xy, "identify_id": ident, "name": f"{part}#{n}"})
        g = meshes[part].grams * len(insts)
        prod.append({"index": idx, "name": name, "spool_desc": f"{spool} ({SPOOLS[spool]})", "repeat": rep, "editions": eds,
                     "instances": insts, "weight_g": g, "by_spool": {spool: g},
                     "prediction_s": int(round(g / G_PER_H * 3600 + SETUP_S))})
    exp, ident = [], 500
    for idx, (name, items) in enumerate(EXPRESS, start=1):
        insts, by_spool = [], {}
        for n, (part, spool, xy) in enumerate(items, start=1):
            ident += 1
            insts.append({"part": part, "spool": spool, "xy": xy, "identify_id": ident, "name": f"{part}#{n}"})
            by_spool[spool] = by_spool.get(spool, 0.0) + meshes[part].grams
        g = sum(by_spool.values())
        exp.append({"index": idx, "name": name, "spool_desc": " + ".join(f"{s} ({SPOOLS[s]})" for s in by_spool),
                    "repeat": 1, "editions": "ipomoea" if "Ipomoea" in name else "classic", "instances": insts,
                    "weight_g": g, "by_spool": by_spool, "prediction_s": int(round(g / G_PER_H * 3600 + SETUP_S))})
    return prod, exp


def contact_sheet(paths, out_png):
    tiles = []
    for label, path in paths:
        with zipfile.ZipFile(path) as zf:
            n = len([f for f in zf.namelist() if f.endswith(".png")])
            for i in range(1, n + 1):
                tiles.append((f"{label} P{i}", Image.open(io.BytesIO(zf.read(f"Metadata/plate_{i}.png"))).convert("RGB")))
    cols, t, pad, hdr = 4, 384, 18, 40
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * t + (cols + 1) * pad, hdr + rows * (t + 26 + pad) + pad), (24, 26, 30))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 12), "MORNING-GLORY GRAMOPHONE v4.3 (NODE 260) | BAMBU A1 .3MF: 10 PRODUCTION PLATES + 2 EXPRESS KITS",
           fill=(242, 234, 216))
    for k, (label, im) in enumerate(tiles):
        x0 = pad + (k % cols) * (t + pad)
        y0 = hdr + pad + (k // cols) * (t + 26 + pad)
        sheet.paste(im, (x0, y0))
        d.text((x0, y0 + t + 6), label, fill=(210, 214, 220))
    sheet.save(out_png)


def verify_package(path, meshes, expect_seq):
    rep = {"path": os.path.basename(path), "bytes": os.path.getsize(path)}
    with open(path, "rb") as fh:
        rep["sha256"] = hashlib.sha256(fh.read()).hexdigest()
    with zipfile.ZipFile(path) as zf:
        rep["zip_testzip_ok"] = zf.testzip() is None
        names = zf.namelist()
        text = {n: zf.read(n).decode("utf-8") for n in names if not n.endswith(".png")}
        pngs = {n: zf.read(n) for n in names if n.endswith(".png")}
    rep["opc_parts_present"] = all(n in names for n in ("[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model",
                                                         "Metadata/model_settings.config", "Metadata/slice_info.config"))
    rep["zero_stl_reference_tokens"] = not any(".stl" in t.lower() for t in text.values())
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    model = ET.fromstring(text["3D/3dmodel.model"])
    objs = {o.get("id"): o.get("name") for o in model.find("m:resources", ns).findall("m:object", ns)}
    items = model.find("m:build", ns).findall("m:item", ns)
    rep["build_items_reference_known_objects"] = all(i.get("objectid") in objs for i in items)
    ms = ET.fromstring(text["Metadata/model_settings.config"])
    si = ET.fromstring(text["Metadata/slice_info.config"])
    plates = ms.findall("plate")
    si_plates = si.findall("plate")
    ok_ids, ok_g28, ok_png, ok_bed, ok_gap, ok_parity, ok_byobj = True, True, True, True, True, True, True
    min_margin, min_gap, summaries = 1e9, 1e9, []
    for pl, sp in zip(plates, si_plates):
        pid = int(pl.find("metadata[@key='plater_id']").get("value"))
        inst_ids = [int(mi.find("metadata[@key='identify_id']").get("value")) for mi in pl.findall("model_instance")]
        si_ids = [int(o.get("identify_id")) for o in sp.findall("object")]
        g = text[f"Metadata/plate_{pid}.gcode"]
        g_ids = [int(ln.split("id=")[1].split()[0]) for ln in g.splitlines() if ln.startswith("; OBJECT_START")]
        uuid_ids = [int(i.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID").split("-")[2])
                    for i in items if i.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID").split("-")[1] == str(pid)]
        pj = json.loads(text[f"Metadata/plate_{pid}.json"])
        pj_ids = [i["identify_id"] for i in pj["instances"]]
        ok_ids &= inst_ids == si_ids == g_ids == uuid_ids == pj_ids
        lines = g.splitlines()
        first_g28 = next((i for i, ln in enumerate(lines) if ln.startswith("G28")), 10 ** 9)
        first_ext = next((i for i, ln in enumerate(lines) if ln.startswith("G1") and " E" in ln), -1)
        ok_g28 &= first_g28 < first_ext
        im = Image.open(io.BytesIO(pngs[f"Metadata/plate_{pid}.png"]))
        ok_png &= im.size == (384, 384)
        boxes = []
        for inst in pj["instances"]:
            m = meshes[inst["part"]]
            cx, cy = inst["center_xy_mm"]
            b = m.brim
            box = (cx + m.bbox[0] - b, cx + m.bbox[1] + b, cy + m.bbox[2] - b, cy + m.bbox[3] + b, m.bbox[5])
            boxes.append((inst, box))
            margin = min(box[0], box[2], BED - box[1], BED - box[3])
            min_margin = min(min_margin, margin)
            ok_bed &= margin >= MARGIN_MIN and box[4] <= BED
        need = GAP_OBJECT_MIN if expect_seq == "by object" else GAP_LAYER_MIN
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b2 = boxes[i][1], boxes[j][1]
                gx = max(b2[0] - a[1], a[0] - b2[1])
                gy = max(b2[2] - a[3], a[2] - b2[3])
                gap = max(gx, gy)
                min_gap = min(min_gap, gap)
                ok_gap &= gap >= need
        if expect_seq == "by object":
            hs = [b[4] for _, b in boxes]
            ok_byobj &= all(h <= ROD_CLEAR_H for h in hs[:-1]) and hs[-1] == max(hs)
        w = float(sp.find("metadata[@key='weight']").get("value"))
        pred = int(sp.find("metadata[@key='prediction']").get("value"))
        g_sum = sum(meshes[i["part"]].grams for i in pj["instances"])
        ok_parity &= abs(w - g_sum) < 0.05 and abs(pred - round(g_sum / G_PER_H * 3600 + SETUP_S)) <= 1
        summaries.append({"plate_id": pid, "name": pj["name"], "instances": len(inst_ids), "weight_g": w,
                          "prediction_s": pred, "repeat_per_16_units": pj["repeat"]})
    rep.update({"plates": len(plates), "unique_objects": len(objs), "total_instances": len(items),
                "five_way_identify_id_parity": ok_ids, "all_plates_g28_before_extrusion": ok_g28,
                "plate_thumbnails_384px": ok_png, "all_instances_on_bed_with_margin": ok_bed,
                "min_bed_margin_mm": round(min_margin, 2), "spacing_ok": ok_gap, "min_instance_gap_mm": round(min_gap, 2),
                "by_object_rules_ok": ok_byobj, "slice_info_mass_time_parity": ok_parity, "plate_summaries": summaries})
    rep["verified"] = all(rep[k] for k in ("zip_testzip_ok", "opc_parts_present", "zero_stl_reference_tokens",
                                           "build_items_reference_known_objects", "five_way_identify_id_parity",
                                           "all_plates_g28_before_extrusion", "plate_thumbnails_384px",
                                           "all_instances_on_bed_with_margin", "spacing_ok", "by_object_rules_ok",
                                           "slice_info_mass_time_parity"))
    return rep


def unit_parity(meshes):
    out = {}
    for ed, parts in UNIT.items():
        g = sum(meshes[p].grams for p in parts)
        out[ed] = {"unit_grams": round(g, 1), "unit_print_hours_app_js": round(g / G_PER_H + 0.12 * len(parts), 2)}
    return out


def main():
    meshes = {name: Mesh(name) for name in PARTS}
    prod_path = os.path.join(HERE, "morning_glory_a1_production_plates.3mf")
    exp_path = os.path.join(HERE, "morning_glory_a1_express_byobject.3mf")
    if "--verify" not in sys.argv:
        prod, exp = make_plates(meshes)
        build_package(prod_path, prod, "by layer", meshes)
        build_package(exp_path, exp, "by object", meshes)
        os.makedirs(os.path.join(HERE, "previews"), exist_ok=True)
        contact_sheet([("Production", prod_path), ("Express", exp_path)],
                      os.path.join(HERE, "previews", "a1_3mf_plates_sheet.png"))
        print(f"WROTE {os.path.basename(prod_path)} ({len(prod)} plates) and {os.path.basename(exp_path)} ({len(exp)} plates)")
    rp = verify_package(prod_path, meshes, "by layer")
    re_ = verify_package(exp_path, meshes, "by object")
    per16 = {}
    for name, spool, part, pos, rep, eds in PRODUCTION:
        for ed in eds.split("+"):
            per16.setdefault(ed, {}).setdefault(part, 0)
            per16[ed][part] += len(pos) * rep
    run_ok = all(per16[ed][p] >= 16 for ed in UNIT for p in UNIT[ed] if not (p == "cabinet_drum"))
    run_ok &= per16["classic"]["cabinet_drum"] >= 16
    report = {"mcts_node_id": "260", "production": rp, "express": re_, "unit_parity_with_project_log": unit_parity(meshes),
              "sixteen_unit_run_part_counts": per16, "sixteen_unit_run_covered": run_ok,
              "gcode_kind": "first-layer outline proof (re-slice in Bambu Studio for production)"}
    report["verified"] = rp["verified"] and re_["verified"] and run_ok
    rpt = os.path.join(HERE, "morning_glory_3mf_verification_report.json")
    if "--report" in sys.argv:  # verifiers write the fresh report to scratch and diff it against the committed one
        rpt = sys.argv[sys.argv.index("--report") + 1]
    with open(rpt, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    for tag, r in (("production", rp), ("express", re_)):
        print(f"[{'PASS' if r['verified'] else 'FAIL'}] {tag}: {r['plates']} plates, {r['unique_objects']} meshes, "
              f"{r['total_instances']} instances, testzip ok={r['zip_testzip_ok']}, 0 .stl refs={r['zero_stl_reference_tokens']}, "
              f"5-way id parity={r['five_way_identify_id_parity']}, G28 first={r['all_plates_g28_before_extrusion']}, "
              f"min margin {r['min_bed_margin_mm']} mm, min gap {r['min_instance_gap_mm']} mm, "
              f"slice_info parity={r['slice_info_mass_time_parity']}")
    print("UNIT PARITY", json.dumps(report["unit_parity_with_project_log"]), "16-unit run covered:", run_ok)
    print("3MF SUITE", "VERIFIED" if report["verified"] else "FAILED")
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
