#!/usr/bin/env python3
"""Shared Bambu Lab A1 Native Multi-Plate `.3mf` Packager & Verifier.

Produces editable Bambu Studio `.3mf` project files using the 3MF Production
Extension (`requiredextensions="p"`, globally unique mesh & wrapper IDs,
PartPlateList square-grid layout at 307.2 mm stride, pure-geometry Z-shaded
build-plate thumbnails, per-object slicer overrides, and ZERO fake `.gcode`
files so Bambu Studio opens directly in the editable Prepare view).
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
from typing import Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2  # Bambu Studio standard 256 mm bed spacing (256 * 1.2)
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# Common reusable Bambu Lab A1 slicer preset baselines.
# NOTE: Do NOT blindly use one preset for every part! Analyze each component's actual
# structural load, watertightness, overhang/feature size, and visual exposure, and
# override `wall_loops`, `sparse_infill_density`, `outer_wall_speed`, and `layer_height`
# per part so prints hit full quality without wasting filament or time.
ZERO_SUPPORT = {
    "enable_support": "0",
    "wall_loops": "2",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "10%",
    "outer_wall_speed": "200",
}

TREE_SLIM_PLATE_ONLY = {
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_style": "tree_slim",
    "support_on_build_plate_only": "1",
    "support_top_z_distance": "0.25",
    "support_interface_top_layers": "3",
    "support_interface_spacing": "0.15",
    "support_interface_pattern": "concentric",
    "wall_loops": "2",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "10%",
    "outer_wall_speed": "160",
}

# NOTE: Bambu Studio often drops/resets imported `.3mf` Fuzzy Skin overrides — always
# document per-object Fuzzy Skin settings in the project's `PRINT_SETTINGS.md`!
FUZZY_CERAMIC = {
    "enable_support": "0",
    "wall_loops": "2",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "10%",
    "outer_wall_speed": "140",
    "fuzzy_skin": "contour",
    "fuzzy_skin_thickness": "0.12",
    "fuzzy_skin_point_distance": "0.35",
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
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"aashvij3d.{namespace_tag}.{tag}"))


def parse_stl(stl_path: str) -> Tuple[np.ndarray, np.ndarray]:
    """Read binary (or ASCII fallback) STL -> deduplicated `(verts [V,3] float32, tris [T,3] int32)`."""
    with open(stl_path, "rb") as fp:
        raw = fp.read()

    if len(raw) >= 84:
        tri_count = struct.unpack("<I", raw[80:84])[0]
        if len(raw) == 84 + 50 * tri_count and tri_count > 0:
            dtype = np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("attr", "<u2")])
            arr = np.frombuffer(raw, dtype=dtype, offset=84, count=tri_count)
            all_v = np.ascontiguousarray(arr["v"].reshape(-1, 3), dtype=np.float32)
            return _dedupe_verts(all_v)

    # ASCII STL fallback
    verts_list: List[Tuple[float, float, float]] = []
    for line in raw.decode("utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            parts = s.split()
            verts_list.append((float(parts[1]), float(parts[2]), float(parts[3])))
    assert len(verts_list) >= 3 and len(verts_list) % 3 == 0, f"Invalid STL file: {stl_path}"
    all_v = np.asarray(verts_list, dtype=np.float32)
    return _dedupe_verts(all_v)


def _dedupe_verts(all_v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    q = np.round(all_v.astype(np.float64) * 10000.0).astype(np.int64)
    q_view = np.ascontiguousarray(q).view([("x", "<i8"), ("y", "<i8"), ("z", "<i8")]).ravel()
    _, first_idx, inv = np.unique(q_view, return_index=True, return_inverse=True)
    verts = all_v[first_idx]
    tris = inv.reshape(-1, 3).astype(np.int32)
    return verts, tris


def split_connected_shells(verts: np.ndarray, tris: np.ndarray) -> List[Tuple[np.ndarray, np.ndarray]]:
    """Split a multi-shell mesh into separate `(verts, tris)` islands via union-find."""
    n_v = len(verts)
    parent = list(range(n_v))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, c in tris.tolist():
        ra, rb, rc = find(a), find(b), find(c)
        r = min(ra, rb, rc)
        parent[ra] = parent[rb] = parent[rc] = r

    tri_groups: Dict[int, List[int]] = defaultdict(list)
    for ti, a in enumerate(tris[:, 0].tolist()):
        tri_groups[find(a)].append(ti)

    islands = []
    for t_idxs in tri_groups.values():
        sub_t = tris[np.asarray(t_idxs, dtype=np.int32)]
        used_v, inv = np.unique(sub_t.ravel(), return_inverse=True)
        sub_v = verts[used_v]
        islands.append((sub_v, inv.reshape(-1, 3).astype(np.int32)))

    # Deterministic spatial sort (by centroid Y desc, X asc, then triangle count desc)
    def _sort_key(item):
        v, t = item
        c = 0.5 * (v.min(axis=0) + v.max(axis=0))
        return (-round(float(c[1]), 1), round(float(c[0]), 1), -len(t))

    islands.sort(key=_sort_key)
    return islands


def rotate_verts_euler_xyz(verts: np.ndarray, rot_deg: Tuple[float, float, float]) -> np.ndarray:
    """Apply extrinsic Rx -> Ry -> Rz rotation (degrees) to `[V, 3]` vertices."""
    rx, ry, rz = [math.radians(a) for a in rot_deg]
    v = verts.astype(np.float64)
    if abs(rx) > 1e-9:
        c, s = math.cos(rx), math.sin(rx)
        mat = np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])
        v = v @ mat.T
    if abs(ry) > 1e-9:
        c, s = math.cos(ry), math.sin(ry)
        mat = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])
        v = v @ mat.T
    if abs(rz) > 1e-9:
        c, s = math.cos(rz), math.sin(rz)
        mat = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        v = v @ mat.T
    return v.astype(np.float32)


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
    """Bambu Studio PartPlateList N x N square grid origin."""
    cols = max(1, math.ceil(math.sqrt(num_plates)))
    col = (plate_id - 1) % cols
    row = (plate_id - 1) // cols
    return col * PLATE_STRIDE_MM, -row * PLATE_STRIDE_MM


def auto_shelf_layout(
    items: Sequence[Tuple[str, Tuple[float, float, float]]],
    bed_mm: float = BED_MM,
    margin_mm: float = 10.0,
    gap_mm: float = 8.0,
) -> List[Tuple[str, float, float]]:
    """Pack `(name, (dx, dy, dz))` entries into centered non-overlapping rows on a single A1 plate."""
    usable = bed_mm - 2.0 * margin_mm
    # Sort descending by Y then X for tight shelf packing
    indexed = sorted(enumerate(items), key=lambda kv: (-kv[1][1][1], -kv[1][1][0]))

    rows: List[List[Tuple[int, str, float, float]]] = []
    cur_row: List[Tuple[int, str, float, float]] = []
    cur_x = 0.0
    for orig_idx, (name, (dx, dy, _)) in indexed:
        add_w = dx if not cur_row else (gap_mm + dx)
        if cur_row and (cur_x + add_w > usable):
            rows.append(cur_row)
            cur_row = [(orig_idx, name, dx, dy)]
            cur_x = dx
        else:
            cur_row.append((orig_idx, name, dx, dy))
            cur_x += add_w
    if cur_row:
        rows.append(cur_row)

    row_heights = [max(it[3] for it in row) for row in rows]
    total_h = sum(row_heights) + gap_mm * max(0, len(rows) - 1)
    assert total_h <= usable + 1e-6, (
        f"Auto-layout overflow: total_h={total_h:.1f} mm exceeds usable bed {usable:.1f} mm"
    )

    placed: Dict[int, Tuple[str, float, float]] = {}
    y_cursor = 0.5 * (bed_mm + total_h)  # start at top of centered block
    for row, rh in zip(rows, row_heights):
        row_w = sum(it[2] for it in row) + gap_mm * max(0, len(row) - 1)
        x_cursor = 0.5 * (bed_mm - row_w)
        cy = y_cursor - 0.5 * rh
        for orig_idx, name, dx, dy in row:
            cx = x_cursor + 0.5 * dx
            placed[orig_idx] = (name, cx, cy)
            x_cursor += dx + gap_mm
        y_cursor -= rh + gap_mm

    return [placed[i] for i in range(len(items))]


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
        if len(macro) <= 50000:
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
            zn = np.maximum(
                np.maximum(zbuf[:-2, 1:-1], zbuf[2:, 1:-1]),
                np.maximum(zbuf[1:-1, :-2], zbuf[1:-1, 2:]),
            )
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
        fpath = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        )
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
    part_specs: List[Dict],
    plate_defs: List[Dict],
    parts_dir: str,
    out_3mf: str,
    out_sheet: Optional[str] = None,
    min_edge_margin_mm: float = 8.0,
    min_gap_mm: float = 6.0,
    project_settings_overrides: Optional[Dict[str, object]] = None,
    max_size_mib: float = 50.0,
) -> Dict[str, object]:
    """Pack watertight STLs into a verified multi-plate Bambu Studio `.3mf`.

    Each entry in `part_specs` is a dict:
      - `name` (str): unique clean part name
      - `stl` (str, optional): filename relative to `parts_dir` (or absolute path)
      - `verts`, `tris` (optional): raw numpy mesh arrays (overrides `stl`)
      - `source_file` (str, optional): metadata label (defaults to basename of `stl`)
      - `extruder` (int): 1-based index into `filaments`
      - `overrides` (dict, optional): Bambu Studio per-object metadata overrides
      - `rot_deg` (tuple[float,float,float], optional): Euler XYZ degrees applied before bed-seating
      - `transform_fn` (callable, optional): `fn(verts) -> verts` applied before bed-seating

    Each entry in `plate_defs` is a dict:
      - `plate_id` (int): 1-based plate index
      - `name` (str): Bambu Studio `plater_name`
      - `short_title` (str): contact-sheet panel heading
      - `subtitle` (str): contact-sheet panel caption
      - `items` (list): either explicit `[(part_name, local_x, local_y), ...]` OR
        `auto_items` (list[str]): list of part names (may repeat for multiple copies!)
        laid out automatically via `auto_shelf_layout`.
      - `margin_mm` (float, optional): per-plate edge margin override
      - `gap_mm` (float, optional): per-plate inter-part gap override
    """
    meshes: Dict[int, Dict] = {}
    oid_by_name: Dict[str, int] = {}

    for oid, spec in enumerate(part_specs, start=1):
        clean_name = spec["name"]
        if "verts" in spec and "tris" in spec:
            v_raw = np.asarray(spec["verts"], dtype=np.float32)
            tris = np.asarray(spec["tris"], dtype=np.int32)
            src_label = spec.get("source_file", f"{clean_name}.stl")
        else:
            stl_ref = spec["stl"]
            stl_path = stl_ref if os.path.isabs(stl_ref) else os.path.join(parts_dir, stl_ref)
            v_raw, tris = parse_stl(stl_path)
            src_label = spec.get("source_file", os.path.basename(stl_ref))

        if spec.get("rot_deg"):
            v_raw = rotate_verts_euler_xyz(v_raw, spec["rot_deg"])
        if spec.get("transform_fn"):
            v_raw = spec["transform_fn"](v_raw)

        cv, dims = center_mesh_local(v_raw)
        ext_id = int(spec.get("extruder", 1))
        ov = dict(spec.get("overrides", ZERO_SUPPORT))

        meshes[oid] = {
            "object_id": oid,
            "name": clean_name,
            "source_file": src_label,
            "verts": cv,
            "tris": tris,
            "dims": dims,
            "extruder": ext_id,
            "color_hex": filaments[ext_id - 1]["hex"],
            "overrides": ov,
            "obj_uuid": _det_uuid(namespace_tag, f"obj_{oid}_{clean_name}"),
            "part_uuid": _det_uuid(namespace_tag, f"part_{oid}_{clean_name}"),
            "comp_uuid": _det_uuid(namespace_tag, f"comp_{oid}_{clean_name}"),
        }
        assert clean_name not in oid_by_name, f"Duplicate part name: {clean_name}"
        oid_by_name[clean_name] = oid

    wrapper_offset = 1000 if len(meshes) >= 100 else 100

    plates: List[Dict] = []
    for pdef in plate_defs:
        p_margin = float(pdef.get("margin_mm", min_edge_margin_mm))
        p_gap = float(pdef.get("gap_mm", min_gap_mm))
        if "items" in pdef and pdef["items"] is not None:
            resolved_items = pdef["items"]
        else:
            names_list = pdef["auto_items"]
            resolved_items = auto_shelf_layout(
                [(n, meshes[oid_by_name[n]]["dims"]) for n in names_list],
                bed_mm=BED_MM,
                margin_mm=p_margin,
                gap_mm=p_gap,
            )

        insts = []
        for pname, lx, ly in resolved_items:
            oid = oid_by_name[pname]
            dz = meshes[oid]["dims"][2]
            insts.append({"object_id": oid, "local_x": float(lx), "local_y": float(ly), "local_z": 0.5 * dz})
        plates.append({
            "plate_id": int(pdef["plate_id"]),
            "name": pdef["name"],
            "short_title": pdef["short_title"],
            "subtitle": pdef["subtitle"],
            "instances": insts,
            "margin_mm": p_margin,
            "gap_mm": p_gap,
        })

    # Bed-bounds & inter-part gap verification
    min_global_gap = 999.0
    min_global_margin = 999.0
    for pl in plates:
        p_margin = pl["margin_mm"]
        p_gap = pl["gap_mm"]
        boxes = []
        for inst in pl["instances"]:
            m = meshes[inst["object_id"]]
            dx, dy, dz = m["dims"]
            x0, x1 = inst["local_x"] - 0.5 * dx, inst["local_x"] + 0.5 * dx
            y0, y1 = inst["local_y"] - 0.5 * dy, inst["local_y"] + 0.5 * dy
            edge_m = min(x0, BED_MM - x1, y0, BED_MM - y1)
            assert edge_m >= p_margin - 1e-3, (
                f"Bed margin violation on Plate {pl['plate_id']} ({m['name']}): "
                f"X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}] edge_margin={edge_m:.2f} < {p_margin}"
            )
            assert dz <= BED_MM - 2.0, (
                f"Height violation on Plate {pl['plate_id']} ({m['name']}): dz={dz:.1f} mm > {BED_MM - 2.0}"
            )
            min_global_margin = min(min_global_margin, edge_m)
            boxes.append((m["name"], x0, x1, y0, y1))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                na, ax0, ax1, ay0, ay1 = boxes[i]
                nb, bx0, bx1, by0, by1 = boxes[j]
                gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
                gy = max(0.0, max(ay0 - by1, by0 - ay1))
                gap = math.hypot(gx, gy) if (gx > 0 and gy > 0) else max(gx, gy)
                assert gap >= p_gap - 1e-3, (
                    f"Tight gap/collision on Plate {pl['plate_id']}: {na} vs {nb} = {gap:.2f} mm < {p_gap}!"
                )
                min_global_gap = min(min_global_gap, gap)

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
        f' <metadata name="Title">{_xml_escape(title)}</metadata>',
        ' <resources>',
    ]
    cfg_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']

    for oid in sorted(meshes):
        m = meshes[oid]
        wid = wrapper_offset + oid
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
        cfg_lines.append(f'  <metadata key="name" value="{_xml_escape(m["name"])}"/>')
        cfg_lines.append(f'  <metadata key="extruder" value="{m["extruder"]}"/>')
        for k_ov, v_ov in m["overrides"].items():
            cfg_lines.append(f'  <metadata key="{_xml_escape(str(k_ov))}" value="{_xml_escape(str(v_ov))}"/>')
        cfg_lines.append(f'  <part id="{oid}" subtype="normal_part">')
        cfg_lines.append(f'   <metadata key="name" value="{_xml_escape(m["name"])}"/>')
        cfg_lines.append('   <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        cfg_lines.append(f'   <metadata key="source_file" value="{_xml_escape(m["source_file"])}"/>')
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
        cfg_lines.append(f'  <metadata key="plater_name" value="{_xml_escape(pl["name"])}"/>')
        cfg_lines.append('  <metadata key="locked" value="false"/>')
        cfg_lines.append(f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>')

        for inst in pl["instances"]:
            oid = inst["object_id"]
            wid = wrapper_offset + oid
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

    n_fil = len(filaments)
    project_settings: Dict[str, object] = {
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
        "wall_loops": "2",
        "outer_wall_speed": "200",
        "sparse_infill_density": "10%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "filament_colour": [f["hex"] for f in filaments],
        "filament_type": [f.get("type", "PLA") for f in filaments],
        "filament_settings_id": [f.get("settings_id", "Generic PLA @BBL A1") for f in filaments],
        "filament_density": [f.get("density", "1.24") for f in filaments],
        "filament_diameter": ["1.75"] * n_fil,
        "nozzle_temperature": [f.get("nozzle_temp", "220") for f in filaments],
        "textured_plate_temp": [f.get("bed_temp", "65") for f in filaments],
        "version": "01.09.07.52",
    }
    if project_settings_overrides:
        project_settings.update(project_settings_overrides)

    fixed_dt = (2026, 12, 3, 0, 0, 0)

    def _write(zf: zipfile.ZipFile, name: str, data: bytes):
        zi = zipfile.ZipInfo(name, date_time=fixed_dt)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    os.makedirs(os.path.dirname(os.path.abspath(out_3mf)), exist_ok=True)
    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        _write(zf, "[Content_Types].xml", CONTENT_TYPES_XML.encode("utf-8"))
        _write(zf, "_rels/.rels", ROOT_RELS_XML.encode("utf-8"))
        _write(zf, "3D/_rels/3dmodel.model.rels", ("\n".join(rels_lines) + "\n").encode("utf-8"))
        for oid in sorted(meshes):
            m = meshes[oid]
            _write(
                zf,
                f"3D/Objects/object_{oid}.model",
                serialize_object_model_xml(oid, m["verts"], m["tris"], m["obj_uuid"]),
            )
        _write(zf, "3D/3dmodel.model", ("\n".join(model_lines) + "\n").encode("utf-8"))
        _write(zf, "Metadata/model_settings.config", ("\n".join(cfg_lines) + "\n").encode("utf-8"))
        _write(zf, "Metadata/project_settings.config", json.dumps(project_settings, indent=2).encode("utf-8"))
        for pid, png_bytes in plate_thumbs.items():
            _write(zf, f"Metadata/plate_{pid}.png", png_bytes)

    # Round-trip ZIP / XML / ID / Transform / Z=0 verification
    exp_instances = sum(len(p["instances"]) for p in plates)
    with zipfile.ZipFile(out_3mf, "r") as zf:
        assert zf.testzip() is None, "Corrupt ZIP entry!"
        names = set(zf.namelist())
        assert not any(n.endswith(".gcode") for n in names), "Must not contain fake .gcode!"
        for req in (
            "[Content_Types].xml",
            "_rels/.rels",
            "3D/_rels/3dmodel.model.rels",
            "3D/3dmodel.model",
            "Metadata/model_settings.config",
            "Metadata/project_settings.config",
        ):
            assert req in names, f"Missing required 3MF member: {req}"

        root_m = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns = {"m": NS_3MF, "p": NS_PROD}
        assert root_m.attrib.get("requiredextensions") == "p"
        build_items = root_m.findall("./m:build/m:item", ns)
        assert len(build_items) == exp_instances

        seen_ids = set()
        wrapper_to_mesh = {}
        for w_obj in root_m.findall("./m:resources/m:object", ns):
            wid = int(w_obj.attrib["id"])
            assert wid not in seen_ids
            seen_ids.add(wid)
            comp = w_obj.find("./m:components/m:component", ns)
            c_path = comp.attrib[f"{{{NS_PROD}}}path"].lstrip("/")
            c_oid = int(comp.attrib["objectid"])
            sub_root = ET.fromstring(zf.read(c_path))
            sub_id = int(sub_root.find("./m:resources/m:object", ns).attrib["id"])
            assert sub_id == c_oid
            assert c_oid not in seen_ids
            seen_ids.add(c_oid)
            wrapper_to_mesh[wid] = c_oid
        assert len(seen_ids) == 2 * len(meshes)

        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
        assert len(cfg.findall("./plate")) == len(plates)
        # Verify build vs assemble transform parity & Z=0 seating
        asm_map = {}
        for ai in cfg.findall("./assemble/assemble_item"):
            key = (int(ai.attrib["object_id"]), int(ai.attrib["instance_id"]))
            vals = [float(x) for x in ai.attrib["transform"].split()]
            asm_map[key] = (vals[9], vals[10], vals[11])
        b_cnt: Dict[int, int] = defaultdict(int)
        for it in build_items:
            wid = int(it.attrib["objectid"])
            iid = b_cnt[wid]
            b_cnt[wid] += 1
            vals = [float(x) for x in it.attrib["transform"].split()]
            bx, by, bz = vals[9], vals[10], vals[11]
            ax, ay, az = asm_map[(wid, iid)]
            assert abs(bx - ax) < 1e-3 and abs(by - ay) < 1e-3 and abs(bz - az) < 1e-3
            dz = meshes[wrapper_to_mesh[wid]]["dims"][2]
            assert abs(bz - 0.5 * dz) < 1e-2, f"Part not seated on Z=0: bz={bz}, dz/2={0.5*dz}"

    size_mib = os.path.getsize(out_3mf) / (1024.0 * 1024.0)
    assert size_mib <= max_size_mib, f"3MF exceeds {max_size_mib:.1f} MiB limit: {size_mib:.2f} MiB!"

    gap_str = f"{min_global_gap:.1f} mm" if min_global_gap < 900 else "single-part/plate"
    print(
        f"  [3MF VERIFIED] {os.path.basename(out_3mf)} ({size_mib:.2f} MiB) | "
        f"{len(plates)} plates | {len(meshes)} unique meshes | {exp_instances} instances | "
        f"min margin {min_global_margin:.1f} mm | min gap {gap_str}"
    )
    if out_sheet:
        save_contact_sheet(out_3mf, plates, out_sheet, title, subtitle)

    return {
        "path": out_3mf,
        "size_mib": round(size_mib, 2),
        "plates": len(plates),
        "unique_meshes": len(meshes),
        "instances": exp_instances,
        "min_margin_mm": round(min_global_margin, 1),
        "min_gap_mm": None if min_global_gap >= 900 else round(min_global_gap, 1),
    }


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
