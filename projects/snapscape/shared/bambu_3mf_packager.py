#!/usr/bin/env python3
"""Reusable Bambu Lab A1 Native Multi-Plate `.3mf` Packager & Verifier for Snapscape.

Produces editable Bambu Studio `.3mf` project files using the 3MF Production
Extension (`requiredextensions="p"`, globally unique mesh & wrapper IDs,
PartPlateList grid layout, pure-geometry Z-shaded build-plate thumbnails,
per-part slicer overrides including contour Fuzzy Skin, and NO fake `.gcode`).
"""

import io
import json
import math
import os
import struct
import uuid
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2  # Bambu Studio standard 256 mm bed spacing (256 * 1.2)
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

ZERO_SUPPORT_SMOOTH = {
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "15%",
    "outer_wall_speed": "55",
}

CERAMIC_FUZZY_VASE = {
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "15%",
    "outer_wall_speed": "50",
    "fuzzy_skin": "contour",
    "fuzzy_skin_thickness": "0.10",
    "fuzzy_skin_point_distance": "0.30",
    "fuzzy_skin_first_layer": "0",
}

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
 <Default Extension="png" ContentType="image/png"/>
</Types>
"""

ROOT_RELS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def _det_uuid(namespace_tag: str, tag: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"snapscape.{namespace_tag}.{tag}"))


def parse_binary_stl(stl_path: str) -> Tuple[np.ndarray, np.ndarray]:
    """Fast vectorized binary STL reader -> deduplicated `(verts [V,3] float32, tris [T,3] int32)`."""
    with open(stl_path, "rb") as fp:
        raw = fp.read()
    tri_count = struct.unpack("<I", raw[80:84])[0]
    assert len(raw) == 84 + 50 * tri_count, f"Invalid binary STL (maybe ASCII?): {stl_path}"
    dtype = np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("attr", "<u2")])
    arr = np.frombuffer(raw, dtype=dtype, offset=84, count=tri_count)
    all_v = np.ascontiguousarray(arr["v"].reshape(-1, 3), dtype=np.float32)
    q = np.round(all_v.astype(np.float64) * 10000.0).astype(np.int64)
    q_view = np.ascontiguousarray(q).view([("x", "<i8"), ("y", "<i8"), ("z", "<i8")]).ravel()
    _, first_idx, inv = np.unique(q_view, return_index=True, return_inverse=True)
    verts = all_v[first_idx]
    tris = inv.reshape(-1, 3).astype(np.int32)
    return verts, tris


def center_mesh_local(verts: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float, float]]:
    """Center mesh at `(0, 0, 0)` in object-local space; return `(centered_verts, (dx, dy, dz))`."""
    mn = verts.min(axis=0).astype(np.float64)
    mx = verts.max(axis=0).astype(np.float64)
    mid = 0.5 * (mn + mx)
    dims = mx - mn
    centered = (verts.astype(np.float64) - mid).astype(np.float32)
    return centered, (float(dims[0]), float(dims[1]), float(dims[2]))


def serialize_object_model_xml(mesh_id: int, verts: np.ndarray, tris: np.ndarray, obj_uuid: str) -> bytes:
    """Serialize `3D/Objects/object_N.model` with globally unique `id="{mesh_id}"`."""
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>\n',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n',
        ' <resources>\n',
        f'  <object id="{mesh_id}" p:UUID="{obj_uuid}" type="model">\n',
        '   <mesh>\n    <vertices>\n',
    ]
    vx, vy, vz = verts[:, 0].tolist(), verts[:, 1].tolist(), verts[:, 2].tolist()
    out.extend(f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>\n' for x, y, z in zip(vx, vy, vz))
    out.append('    </vertices>\n    <triangles>\n')
    i0, i1, i2 = tris[:, 0].tolist(), tris[:, 1].tolist(), tris[:, 2].tolist()
    out.extend(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in zip(i0, i1, i2))
    out.append('    </triangles>\n   </mesh>\n  </object>\n </resources>\n</model>\n')
    return "".join(out).encode("utf-8")


def plate_origin_xy(plate_id: int, num_plates: int) -> Tuple[float, float]:
    cols = max(1, math.ceil(math.sqrt(num_plates)))
    col = (plate_id - 1) % cols
    row = (plate_id - 1) // cols
    return col * PLATE_STRIDE_MM, -row * PLATE_STRIDE_MM


def render_plate_thumbnail(meshes_by_oid: Dict[int, Dict], instances: List[Dict], size: int = 384) -> bytes:
    """Render clean orthographic 2.5D Z-shaded Bambu Lab A1 Textured PEI build-plate thumbnail."""
    bed_bg = (26, 28, 33)
    grid_c = (38, 41, 48)
    img = Image.new("RGB", (size, size), bed_bg)
    draw = ImageDraw.Draw(img)
    scale = size / BED_MM
    for mm in range(32, 256, 32):
        px = int(round(mm * scale))
        draw.line([(px, 0), (px, size)], fill=grid_c, width=1)
        draw.line([(0, px), (size, px)], fill=grid_c, width=1)
    m_px = int(round(4.0 * scale))
    draw.rectangle([m_px, m_px, size - m_px, size - m_px], outline=(52, 56, 65), width=2)

    arr = np.array(img, copy=True)
    for inst in instances:
        m = meshes_by_oid[inst["object_id"]]
        v = m["verts"]
        hx = m["color_hex"].lstrip("#")
        base_col = np.array([int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)], dtype=np.float32)
        wx = v[:, 0] + inst["local_x"]
        wy = v[:, 1] + inst["local_y"]
        wz = v[:, 2] + inst["local_z"]
        z_max = max(float(wz.max()), 1.0)
        z_rel = np.clip(wz / z_max, 0.0, 1.0)

        t = m["tris"]
        px_v = np.clip(np.round(wx * scale).astype(np.int32), 1, size - 2)
        py_v = np.clip(np.round((BED_MM - wy) * scale).astype(np.int32), 1, size - 2)
        cx_t = (wx[t[:, 0]] + wx[t[:, 1]] + wx[t[:, 2]]) / 3.0
        cy_t = (wy[t[:, 0]] + wy[t[:, 1]] + wy[t[:, 2]]) / 3.0
        cz_t = (z_rel[t[:, 0]] + z_rel[t[:, 1]] + z_rel[t[:, 2]]) / 3.0
        px_t = np.clip(np.round(cx_t * scale).astype(np.int32), 1, size - 2)
        py_t = np.clip(np.round((BED_MM - cy_t) * scale).astype(np.int32), 1, size - 2)

        fg = np.zeros((size, size), dtype=bool)
        zbuf = np.full((size, size), -1.0, dtype=np.float32)
        for ox, oy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            qx = np.clip(px_v + ox, 1, size - 2)
            qy = np.clip(py_v + oy, 1, size - 2)
            fg[qy, qx] = True
            np.maximum.at(zbuf, (qy, qx), z_rel)
        fg[py_t, px_t] = True
        np.maximum.at(zbuf, (py_t, px_t), cz_t)

        # Scanline-fill larger triangles
        p0x, p0y = wx[t[:, 0]] * scale, (BED_MM - wy[t[:, 0]]) * scale
        p1x, p1y = wx[t[:, 1]] * scale, (BED_MM - wy[t[:, 1]]) * scale
        p2x, p2y = wx[t[:, 2]] * scale, (BED_MM - wy[t[:, 2]]) * scale
        bx0 = np.floor(np.minimum(np.minimum(p0x, p1x), p2x)).astype(np.int32)
        bx1 = np.ceil(np.maximum(np.maximum(p0x, p1x), p2x)).astype(np.int32)
        by0 = np.floor(np.minimum(np.minimum(p0y, p1y), p2y)).astype(np.int32)
        by1 = np.ceil(np.maximum(np.maximum(p0y, p1y), p2y)).astype(np.int32)
        macro = np.flatnonzero(((bx1 - bx0) >= 3) | ((by1 - by0) >= 3))
        for ti in macro:
            x0, x1 = max(1, int(bx0[ti])), min(size - 2, int(bx1[ti]))
            y0, y1 = max(1, int(by0[ti])), min(size - 2, int(by1[ti]))
            if x1 < x0 or y1 < y0:
                continue
            ax, ay = float(p0x[ti]), float(p0y[ti])
            bx, by = float(p1x[ti]), float(p1y[ti])
            cxv, cyv = float(p2x[ti]), float(p2y[ti])
            area2 = (bx - ax) * (cyv - ay) - (by - ay) * (cxv - ax)
            if abs(area2) < 0.05:
                continue
            gx = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
            gy = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
            e0 = (bx - ax) * (gy - ay) - (by - ay) * (gx - ax)
            e1 = (cxv - bx) * (gy - by) - (cyv - by) * (gx - bx)
            e2 = (ax - cxv) * (gy - cyv) - (ay - cyv) * (gx - cxv)
            if area2 < 0.0:
                e0, e1, e2 = -e0, -e1, -e2
            tm = (e0 >= -0.05) & (e1 >= -0.05) & (e2 >= -0.05)
            fg[y0 : y1 + 1, x0 : x1 + 1] |= tm
            zv = float(cz_t[ti])
            zp = zbuf[y0 : y1 + 1, x0 : x1 + 1]
            zp[tm & (zv > zp)] = zv

        for _ in range(2):
            nb = (
                fg[:-2, 1:-1].astype(np.int8) + fg[2:, 1:-1].astype(np.int8)
                + fg[1:-1, :-2].astype(np.int8) + fg[1:-1, 2:].astype(np.int8)
            )
            hole = (~fg[1:-1, 1:-1]) & (nb >= 3)
            if not np.any(hole):
                break
            zn = np.maximum(np.maximum(zbuf[:-2, 1:-1], zbuf[2:, 1:-1]), np.maximum(zbuf[1:-1, :-2], zbuf[1:-1, 2:]))
            zbuf[1:-1, 1:-1][hole] = zn[hole]
            fg[1:-1, 1:-1] |= hole

        shade = 0.58 + 0.46 * np.clip(zbuf, 0.0, 1.0)
        shaded_rgb = np.clip(base_col[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
        arr[fg] = shaded_rgb[fg]

    out_im = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    out_im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def save_contact_sheet(
    path_3mf: str,
    plates: List[Dict],
    out_png: str,
    title: str,
    subtitle: str,
) -> None:
    """Create a multi-panel Bambu Studio build-plate contact sheet directly from the `.3mf`."""
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    n = len(plates)
    cols = 2 if n == 4 else min(n, 3)
    rows = math.ceil(n / cols)
    tile = 384
    pad = 24
    hdr = 72
    cap_h = 54
    w = cols * tile + (cols + 1) * pad
    h = hdr + rows * (tile + cap_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (w, h), (18, 20, 24))
    draw = ImageDraw.Draw(sheet)

    def _fit_font(text, max_px, start_sz, bold=False):
        fpath = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        for sz in range(start_sz, 9, -1):
            try:
                f = ImageFont.truetype(fpath, sz)
            except Exception:
                return ImageFont.load_default()
            if draw.textlength(text, font=f) <= max_px:
                return f
        return ImageFont.load_default()

    font_title = _fit_font(title, w - 2 * pad, 20, bold=True)
    font_sub = _fit_font(subtitle, w - 2 * pad, 13, bold=False)

    draw.text((pad, 14), title, fill=(240, 242, 246), font=font_title)
    draw.text((pad, 44), subtitle, fill=(165, 173, 188), font=font_sub)

    with zipfile.ZipFile(path_3mf, "r") as zf:
        for idx, pl in enumerate(plates):
            r = idx // cols
            c = idx % cols
            pid = pl["plate_id"]
            im = Image.open(io.BytesIO(zf.read(f"Metadata/plate_{pid}.png")))
            x0 = pad + c * (tile + pad)
            y0 = hdr + pad + r * (tile + cap_h + pad)
            sheet.paste(im, (x0, y0))
            draw.rectangle([x0, y0, x0 + tile - 1, y0 + tile - 1], outline=(70, 76, 88), width=2)
            f_pl_t = _fit_font(pl["short_title"], tile - 8, 15, bold=True)
            f_pl_s = _fit_font(pl["subtitle"], tile - 8, 12, bold=False)
            draw.text((x0 + 4, y0 + tile + 8), pl["short_title"], fill=(240, 242, 246), font=f_pl_t)
            draw.text((x0 + 4, y0 + tile + 30), pl["subtitle"], fill=(165, 173, 188), font=f_pl_s)

    sheet.save(out_png, format="PNG", optimize=True)
    print(f"  [Contact Sheet] {out_png} ({os.path.getsize(out_png):,} bytes)")


def pack_bambu_3mf(
    namespace_tag: str,
    title: str,
    subtitle: str,
    filaments: List[Dict],
    part_specs: List[Tuple[str, str, int, Dict]],
    plate_defs: List[Dict],
    parts_dir: str,
    out_3mf: str,
    out_sheet: Optional[str] = None,
    min_gap_mm: float = 8.0,
) -> Dict[str, object]:
    """Pack watertight binary STLs into a verified multi-plate Bambu Studio `.3mf`."""
    meshes: Dict[int, Dict] = {}
    oid_by_name: Dict[str, int] = {}
    for oid, (clean_name, stl_file, ext_id, ov) in enumerate(part_specs, start=1):
        v_raw, tris = parse_binary_stl(os.path.join(parts_dir, stl_file))
        cv, dims = center_mesh_local(v_raw)
        meshes[oid] = {
            "object_id": oid,
            "name": clean_name,
            "source_file": stl_file,
            "verts": cv,
            "tris": tris,
            "dims": dims,
            "extruder": ext_id,
            "color_hex": filaments[ext_id - 1]["hex"],
            "overrides": dict(ov),
            "obj_uuid": _det_uuid(namespace_tag, f"obj_{oid}_{clean_name}"),
            "part_uuid": _det_uuid(namespace_tag, f"part_{oid}_{clean_name}"),
            "comp_uuid": _det_uuid(namespace_tag, f"comp_{oid}_{clean_name}"),
        }
        oid_by_name[clean_name] = oid

    plates = []
    for pdef in plate_defs:
        insts = []
        for pname, lx, ly in pdef["items"]:
            oid = oid_by_name[pname]
            dz = meshes[oid]["dims"][2]
            insts.append({"object_id": oid, "local_x": float(lx), "local_y": float(ly), "local_z": 0.5 * dz})
        plates.append({
            "plate_id": pdef["plate_id"],
            "name": pdef["name"],
            "short_title": pdef["short_title"],
            "subtitle": pdef["subtitle"],
            "instances": insts,
        })

    # Bed-bounds & inter-part gap verification
    min_global_gap = 999.0
    for pl in plates:
        boxes = []
        for inst in pl["instances"]:
            m = meshes[inst["object_id"]]
            dx, dy, dz = m["dims"]
            x0, x1 = inst["local_x"] - 0.5 * dx, inst["local_x"] + 0.5 * dx
            y0, y1 = inst["local_y"] - 0.5 * dy, inst["local_y"] + 0.5 * dy
            assert x0 >= 10.0 and x1 <= BED_MM - 10.0 and y0 >= 10.0 and y1 <= BED_MM - 10.0, (
                f"Bed margin violation on Plate {pl['plate_id']} ({m['name']}): X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]"
            )
            assert dz <= BED_MM - 10.0
            boxes.append((m["name"], x0, x1, y0, y1))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                na, ax0, ax1, ay0, ay1 = boxes[i]
                nb, bx0, bx1, by0, by1 = boxes[j]
                gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
                gy = max(0.0, max(ay0 - by1, by0 - ay1))
                gap = math.hypot(gx, gy) if (gx > 0 and gy > 0) else max(gx, gy)
                assert gap >= min_gap_mm, f"Tight gap on Plate {pl['plate_id']}: {na} vs {nb} = {gap:.1f} mm!"
                if gap < min_global_gap:
                    min_global_gap = gap

    # Build XML payloads
    rels_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    model_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}" requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-01.09.07.52</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        f' <metadata name="Title">{title}</metadata>',
        ' <resources>',
    ]
    cfg_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']

    for oid in sorted(meshes):
        m = meshes[oid]
        wid = 100 + oid
        obj_rel_path = f"/3D/Objects/object_{oid}.model"
        rels_lines.append(
            f' <Relationship Target="{obj_rel_path}" Id="rel-{oid}" '
            f'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
        model_lines.extend([
            f'  <object id="{wid}" p:UUID="{m["comp_uuid"]}" type="model">',
            '   <components>',
            f'    <component p:path="{obj_rel_path}" objectid="{oid}" p:UUID="{m["part_uuid"]}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>',
            '   </components>',
            '  </object>',
        ])
        cfg_lines.append(f' <object id="{wid}">')
        cfg_lines.append(f'  <metadata key="name" value="{m["name"]}"/>')
        cfg_lines.append(f'  <metadata key="extruder" value="{m["extruder"]}"/>')
        for k_ov, v_ov in m["overrides"].items():
            cfg_lines.append(f'  <metadata key="{k_ov}" value="{v_ov}"/>')
        cfg_lines.append(f'  <part id="{oid}" subtype="normal_part">')
        cfg_lines.append(f'   <metadata key="name" value="{m["name"]}"/>')
        cfg_lines.append('   <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        cfg_lines.append(f'   <metadata key="source_file" value="{m["source_file"]}"/>')
        cfg_lines.append('   <metadata key="source_object_id" value="0"/>')
        cfg_lines.append('   <metadata key="source_volume_id" value="0"/>')
        cfg_lines.append(f'   <metadata key="extruder" value="{m["extruder"]}"/>')
        cfg_lines.append('  </part>')
        cfg_lines.append(' </object>')

    rels_lines.append('</Relationships>')
    model_lines.append(' </resources>')
    model_lines.append(f' <build p:UUID="{_det_uuid(namespace_tag, "build_root")}">')

    inst_counter: Dict[int, int] = defaultdict(int)
    identify_id = 100
    assemble_lines = [' <assemble>']
    plate_thumbs: Dict[int, bytes] = {}

    for pl in plates:
        pid = pl["plate_id"]
        ox, oy = plate_origin_xy(pid, len(plates))
        cfg_lines.append(' <plate>')
        cfg_lines.append(f'  <metadata key="plater_id" value="{pid}"/>')
        cfg_lines.append(f'  <metadata key="plater_name" value="{pl["name"]}"/>')
        cfg_lines.append('  <metadata key="locked" value="false"/>')
        cfg_lines.append(f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>')

        for inst in pl["instances"]:
            oid = inst["object_id"]
            wid = 100 + oid
            inst_id = inst_counter[wid]
            inst_counter[wid] += 1
            identify_id += 1
            wx = ox + inst["local_x"]
            wy = oy + inst["local_y"]
            wz = inst["local_z"]
            xf = f"1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"
            item_uuid = _det_uuid(namespace_tag, f"item_{pid}_{wid}_{inst_id}")
            model_lines.append(f'  <item objectid="{wid}" p:UUID="{item_uuid}" transform="{xf}" printable="1"/>')
            cfg_lines.append('  <model_instance>')
            cfg_lines.append(f'   <metadata key="object_id" value="{wid}"/>')
            cfg_lines.append(f'   <metadata key="instance_id" value="{inst_id}"/>')
            cfg_lines.append(f'   <metadata key="identify_id" value="{identify_id}"/>')
            cfg_lines.append('  </model_instance>')
            assemble_lines.append(
                f'  <assemble_item object_id="{wid}" instance_id="{inst_id}" transform="{xf}" offset="0 0 0"/>'
            )

        cfg_lines.append(' </plate>')
        plate_thumbs[pid] = render_plate_thumbnail(meshes, pl["instances"])

    assemble_lines.append(' </assemble>')
    cfg_lines.extend(assemble_lines)
    cfg_lines.append('</config>')
    model_lines.extend([' </build>', '</model>'])

    project_settings = {
        "printer_model": "Bambu Lab A1",
        "printer_settings_id": "Bambu Lab A1 0.4 nozzle",
        "print_settings_id": "0.20mm Standard @BBL A1",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "256",
        "nozzle_diameter": ["0.4"],
        "curr_bed_type": "Textured PEI Plate",
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "line_width": "0.42",
        "wall_loops": "3",
        "outer_wall_speed": "55",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "filament_colour": [f["hex"] for f in filaments],
        "filament_type": ["PLA"] * len(filaments),
        "filament_settings_id": ["Generic PLA @BBL A1"] * len(filaments),
        "filament_density": ["1.24"] * len(filaments),
        "filament_diameter": ["1.75"] * len(filaments),
        "nozzle_temperature": ["220"] * len(filaments),
        "textured_plate_temp": ["65"] * len(filaments),
        "version": "01.09.07.52",
    }

    fixed_dt = (2026, 12, 1, 0, 0, 0)

    def _write(zf: zipfile.ZipFile, name: str, data: bytes):
        zi = zipfile.ZipInfo(name, date_time=fixed_dt)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        _write(zf, "[Content_Types].xml", CONTENT_TYPES_XML.encode("utf-8"))
        _write(zf, "_rels/.rels", ROOT_RELS_XML.encode("utf-8"))
        _write(zf, "3D/_rels/3dmodel.model.rels", ("\n".join(rels_lines) + "\n").encode("utf-8"))
        for oid in sorted(meshes):
            m = meshes[oid]
            _write(zf, f"3D/Objects/object_{oid}.model", serialize_object_model_xml(oid, m["verts"], m["tris"], m["obj_uuid"]))
        _write(zf, "3D/3dmodel.model", ("\n".join(model_lines) + "\n").encode("utf-8"))
        _write(zf, "Metadata/model_settings.config", ("\n".join(cfg_lines) + "\n").encode("utf-8"))
        _write(zf, "Metadata/project_settings.config", json.dumps(project_settings, indent=2).encode("utf-8"))
        for pid, png_bytes in plate_thumbs.items():
            _write(zf, f"Metadata/plate_{pid}.png", png_bytes)

    # Round-trip ZIP/XML/ID verification
    exp_instances = sum(len(p["instances"]) for p in plates)
    with zipfile.ZipFile(out_3mf, "r") as zf:
        assert zf.testzip() is None, "Corrupt ZIP entry!"
        names = set(zf.namelist())
        assert not any(n.endswith(".gcode") for n in names), "Must not contain fake .gcode!"
        root_m = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns = {"m": NS_3MF, "p": NS_PROD}
        assert root_m.attrib.get("requiredextensions") == "p"
        assert len(root_m.findall("./m:build/m:item", ns)) == exp_instances
        seen_ids = set()
        for w_obj in root_m.findall("./m:resources/m:object", ns):
            wid = int(w_obj.attrib["id"])
            assert wid not in seen_ids
            seen_ids.add(wid)
            comp = w_obj.find("./m:components/m:component", ns)
            c_path = comp.attrib[f"{{{NS_PROD}}}path"].lstrip("/")
            c_oid = int(comp.attrib["objectid"])
            sub_root = ET.fromstring(zf.read(c_path))
            assert int(sub_root.find("./m:resources/m:object", ns).attrib["id"]) == c_oid
            assert c_oid not in seen_ids
            seen_ids.add(c_oid)
        assert len(seen_ids) == 2 * len(meshes)

    size_mib = os.path.getsize(out_3mf) / (1024.0 * 1024.0)
    print(
        f"  [3MF VERIFIED] {os.path.basename(out_3mf)} ({size_mib:.2f} MiB) · "
        f"{len(plates)} plates · {len(meshes)} unique meshes · {exp_instances} instances · "
        f"min gap {min_global_gap:.1f} mm"
    )
    if out_sheet:
        save_contact_sheet(out_3mf, plates, out_sheet, title, subtitle)

    return {
        "path": out_3mf,
        "size_mib": round(size_mib, 2),
        "plates": len(plates),
        "unique_meshes": len(meshes),
        "instances": exp_instances,
        "min_gap_mm": round(min_global_gap, 1),
    }
