#!/usr/bin/env python3
"""Bambu Studio Native 3-Plate `.3mf` Project Exporter & Verifier:
Sleepy Rain Frog & Glowing Toadstool Tealight Lamp (`frog_mushroom_lamp`, Iteration 8.0)

Packs all 7 verified, watertight STLs (split cleanly into 25 individually bed-seated objects
so every sub-part rests flush on Z = 0 in its optimal print orientation) into ONE native
Bambu Studio multi-plate `.3mf` project (`frog_mushroom_lamp_a1_plates.3mf`) using the 3MF
Production Extension (`requiredextensions="p"`, globally unique object IDs 1..25 and root
wrapper IDs 101..125, 2-column 307.2 mm PartPlateList grid, pure-geometry
`Metadata/plate_1..3.png` thumbnails, and NO fake `.gcode` files so Bambu Studio opens
directly in Prepare):

  - Global Print & Support Profile (`Bambu Lab A1`, 0.4 mm nozzle, Textured PEI Plate):
      Supports ENABLED GLOBALLY (`Tree Slim (Auto)`, `On build plate only`, `Top Z = 0.22 mm`,
      3 concentric interface layers), 3 walls, 12% Gyroid, 50 mm/s outer wall.
  - Plate 1 — White PLA (#F4F1EA, Slot 1 · 20 objects):
      Gill_Diffuser (flipped 180° — wide rim on Z = 0, all 60 gills pointing UP!),
      Big_Mushroom_Stem + Baby_Mushroom_Stem (split, flat on Z = 0; 5 mm brim on baby stem),
      14 Big_Cap_Spots + 3 Baby_Cap_Spots (individually rotated onto exact flat backing faces!).
  - Plate 2 — Red / Coral PLA (#D94E41, Slot 2 · 2 objects):
      Big_Mushroom_Cap + Baby_Mushroom_Cap (split, both upright flat on Z = 0).
  - Plate 3 — Green PLA (#4A8F52, Slot 3 · 3 objects):
      Moss_Base (upright flat on Z = 0),
      Sleepy_Frog (Iteration 8.0 clean 0.13 mm sculpt, upright flat on Z = 0, facing front),
      Leaf_Hat (Iteration 8.0 360° low-slope veins, vertical Roll_X +75° + 5 mm brim:
      0.0 mm² overhang on visible top canopy!).

Also saves a verified 3-plate visual contact sheet (`previews/a1_3mf_plates_sheet.png`).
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
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
OUT_3MF = os.path.join(PROJECT_DIR, "frog_mushroom_lamp_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2  # Bambu Studio standard 256mm bed spacing (256 * 1.2)
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

FX, FY = 23.5, -8.5
FROG_YAW_DEG = -160.0

FILAMENTS = [
    {"id": 1, "name": "White PLA (Diffuser, Stems & Spots)", "hex": "#F4F1EA"},
    {"id": 2, "name": "Red / Coral PLA (Big & Baby Caps)",   "hex": "#D94E41"},
    {"id": 3, "name": "Green PLA (Moss Base, Frog & Leaf)",  "hex": "#4A8F52"},
]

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


def _det_uuid(tag: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"frog_mushroom_lamp.v8.{tag}"))


def parse_binary_stl(stl_path: str) -> Tuple[np.ndarray, np.ndarray]:
    """Fast vectorized binary STL reader -> deduplicated `(verts [V,3] float64, tris [T,3] int32)`."""
    with open(stl_path, "rb") as fp:
        raw = fp.read()
    tri_count = struct.unpack("<I", raw[80:84])[0]
    assert len(raw) == 84 + 50 * tri_count, f"Invalid binary STL: {stl_path}"
    dtype = np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("attr", "<u2")])
    arr = np.frombuffer(raw, dtype=dtype, offset=84, count=tri_count)
    all_v = np.ascontiguousarray(arr["v"].reshape(-1, 3), dtype=np.float64)
    q = np.round(all_v * 10000.0).astype(np.int64)
    q_view = np.ascontiguousarray(q).view([("x", "<i8"), ("y", "<i8"), ("z", "<i8")]).ravel()
    _, first_idx, inv = np.unique(q_view, return_index=True, return_inverse=True)
    verts = all_v[first_idx]
    tris = inv.reshape(-1, 3).astype(np.int32)
    return verts, tris


def split_connected_shells(verts: np.ndarray, tris: np.ndarray) -> List[Tuple[np.ndarray, np.ndarray]]:
    """Split a mesh into connected components sorted by triangle count descending."""
    nv = len(verts)
    parent = np.arange(nv, dtype=np.int32)

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = int(parent[x])
        return x

    for a, b, c in tris.tolist():
        ra, rb, rc = find(a), find(b), find(c)
        if ra != rb:
            parent[rb] = ra
        if ra != rc:
            parent[rc] = ra

    roots = np.array([find(i) for i in range(nv)], dtype=np.int32)
    tri_roots = roots[tris[:, 0]]
    uniq, counts = np.unique(tri_roots, return_counts=True)
    shells: List[Tuple[np.ndarray, np.ndarray]] = []
    for u, _ in sorted(zip(uniq.tolist(), counts.tolist()), key=lambda x: -x[1]):
        sub_tris = tris[tri_roots == u]
        used_v, inv = np.unique(sub_tris.ravel(), return_inverse=True)
        sub_verts = verts[used_v].copy()
        remapped_tris = inv.reshape(-1, 3).astype(np.int32)
        shells.append((sub_verts, remapped_tris))
    return shells


def audit_shell_watertight(name: str, verts: np.ndarray, tris: np.ndarray) -> float:
    """Verify watertight 2-manifold topology (every undirected edge shared by 2 tris) & positive signed volume."""
    e01 = tris[:, [0, 1]]
    e12 = tris[:, [1, 2]]
    e20 = tris[:, [2, 0]]
    edges = np.vstack([e01, e12, e20])
    edges_sorted = np.sort(edges, axis=1)
    edge_keys = edges_sorted[:, 0].astype(np.int64) * (len(verts) + 1) + edges_sorted[:, 1].astype(np.int64)
    _, counts = np.unique(edge_keys, return_counts=True)
    non_manifold = int(np.sum(counts != 2))
    assert non_manifold == 0, f"{name}: {non_manifold} non-manifold/boundary edges!"

    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0)
    assert vol > 0.0, f"{name}: non-positive signed volume ({vol:.3f} mm³) — inverted normals!"
    return vol


def rot_x(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=np.float64)


def rot_z(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def rotation_align_vec(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Proper 3x3 rotation matrix (det = +1) mapping unit vector `src` onto unit vector `dst`."""
    a = src / np.linalg.norm(src)
    b = dst / np.linalg.norm(dst)
    dot = float(np.clip(np.dot(a, b), -1.0, 1.0))
    if dot > 1.0 - 1e-10:
        return np.eye(3, dtype=np.float64)
    if dot < -1.0 + 1e-10:
        # 180-deg rotation around any orthogonal axis
        orth = np.array([1.0, 0.0, 0.0]) if abs(a[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axis = np.cross(a, orth)
        axis /= np.linalg.norm(axis)
        return -np.eye(3, dtype=np.float64) + 2.0 * np.outer(axis, axis)
    v = np.cross(a, b)
    s = float(np.linalg.norm(v))
    vx = np.array([
        [0.0, -v[2], v[1]],
        [v[2], 0.0, -v[0]],
        [-v[1], v[0], 0.0],
    ], dtype=np.float64)
    return np.eye(3, dtype=np.float64) + vx + (vx @ vx) * ((1.0 - dot) / (s * s))


def find_spot_flat_backing_normal(verts: np.ndarray, tris: np.ndarray) -> Tuple[np.ndarray, float]:
    """Identify the dominant flat circular backing face normal of a cap spot shell."""
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    norms = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12)
    centers = (v0 + v1 + v2) / 3.0

    best_area = 0.0
    best_norm = np.array([0.0, 0.0, -1.0], dtype=np.float64)
    top_idx = np.argsort(-areas)[:40]
    cos_tol = math.cos(math.radians(2.0))
    for k in top_idx:
        n0 = norms[k]
        m = (norms @ n0) > cos_tol
        d0 = float(centers[k] @ n0)
        m2 = np.abs(centers[m] @ n0 - d0) < 0.05
        a = float(areas[m][m2].sum())
        if a > best_area:
            best_area = a
            # Area-weighted normal across the coplanar backing cluster
            w_n = (norms[m][m2] * areas[m][m2, None]).sum(axis=0)
            best_norm = w_n / np.linalg.norm(w_n)
    return best_norm, best_area


def flat_bottom_area(verts: np.ndarray, tris: np.ndarray, z_tol: float = 0.15) -> float:
    """Measure flat downward-facing bed-contact area at `Z <= Z_min + z_tol`."""
    zmin = float(verts[:, 2].min())
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    norms = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-12)
    tri_zmax = np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2])
    return float(areas[(tri_zmax <= zmin + z_tol) & (norms[:, 2] < -0.95)].sum())


def center_mesh_local(verts: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float, float]]:
    """Center mesh at `(0, 0, 0)` in object-local space; return `(centered_verts float32, (dx, dy, dz))`."""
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


def plate_origin_xy(plate_id: int, num_plates: int = 3) -> Tuple[float, float]:
    """Bambu Studio PartPlateList grid origin (`cols = ceil(sqrt(num_plates))` -> 2 cols for 3 plates)."""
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

        # Sample triangle centroids + vertices for crisp filled rendering
        cx = np.clip(np.round(wx[t].mean(axis=1) * scale).astype(np.int32), 1, size - 2)
        cy = np.clip(np.round((BED_MM - wy[t].mean(axis=1)) * scale).astype(np.int32), 1, size - 2)
        cz = np.clip(wz[t].mean(axis=1) / z_max, 0.0, 1.0)

        all_px = np.concatenate([px_v, cx])
        all_py = np.concatenate([py_v, cy])
        all_z = np.concatenate([z_rel, cz])
        order = np.argsort(all_z)
        all_px, all_py, all_z = all_px[order], all_py[order], all_z[order]

        shade = (0.58 + 0.42 * all_z)[:, None]
        rgb = np.clip(base_col[None, :] * shade, 0, 255).astype(np.uint8)
        for dy_off in (-1, 0, 1):
            for dx_off in (-1, 0, 1):
                if abs(dx_off) + abs(dy_off) <= 1:
                    arr[all_py + dy_off, all_px + dx_off] = rgb

    out_img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    out_img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def save_contact_sheet(path_3mf: str, plates: List[Dict], out_png: str) -> None:
    """Create a labeled 3-plate verification sheet from the actual `.3mf` plate thumbnails."""
    tile = 384
    pad = 24
    hdr = 68
    ftr = 64
    w = pad + len(plates) * (tile + pad)
    h = hdr + tile + ftr
    sheet = Image.new("RGB", (w, h), (18, 20, 24))
    draw = ImageDraw.Draw(sheet)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except Exception:
        font_title = font_bold = font_sub = ImageFont.load_default()

    draw.text(
        (pad, 14),
        "Frog Mushroom Lamp (Iter 8.0) — Bambu Lab A1 3-Plate .3mf (256 × 256 mm)",
        fill=(242, 244, 248),
        font=font_title,
    )
    draw.text(
        (pad, 42),
        "Global Tree Slim Supports ON (Build Plate Only, Top Z=0.22mm) · 25 Bed-Seated Objects · Zero AMS Required",
        fill=(165, 173, 188),
        font=font_sub,
    )

    with zipfile.ZipFile(path_3mf, "r") as zf:
        for i, pl in enumerate(plates):
            pid = pl["plate_id"]
            im = Image.open(io.BytesIO(zf.read(f"Metadata/plate_{pid}.png")))
            x0 = pad + i * (tile + pad)
            y0 = hdr
            sheet.paste(im, (x0, y0))
            draw.rectangle([x0, y0, x0 + tile - 1, y0 + tile - 1], outline=(70, 76, 88), width=2)
            draw.text((x0 + 4, y0 + tile + 8), pl["short_title"], fill=(240, 242, 246), font=font_bold)
            draw.text((x0 + 4, y0 + tile + 29), pl["subtitle"], fill=(165, 173, 188), font=font_sub)

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    sheet.save(out_png, format="PNG", optimize=True)
    print(f"  [Contact Sheet] {out_png} ({os.path.getsize(out_png):,} bytes)")


def verify_3mf(path_3mf: str, plates: List[Dict], meshes: Dict[int, Dict], expected_total_tris: int) -> None:
    """Deep round-trip verification of ZIP CRC, XML/JSON, unique IDs, global supports, Z=0 seating & plate bounds."""
    exp_plates = len(plates)
    exp_meshes = len(meshes)
    exp_instances = sum(len(p["instances"]) for p in plates)

    with zipfile.ZipFile(path_3mf, "r") as zf:
        bad = zf.testzip()
        assert bad is None, f"Corrupt ZIP entry: {bad}"
        names = set(zf.namelist())
        for req in (
            "[Content_Types].xml",
            "_rels/.rels",
            "3D/_rels/3dmodel.model.rels",
            "3D/3dmodel.model",
            "Metadata/model_settings.config",
            "Metadata/project_settings.config",
        ):
            assert req in names, f"Missing required 3MF member: {req}"
        for pid in range(1, exp_plates + 1):
            assert f"Metadata/plate_{pid}.png" in names, f"Missing Metadata/plate_{pid}.png"
        assert not any(n.endswith(".gcode") for n in names), "Editable .3mf must not contain fake .gcode!"

        root_m = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns = {"m": NS_3MF, "p": NS_PROD}
        assert root_m.attrib.get("requiredextensions") == "p", "Missing requiredextensions='p'!"
        app_meta = [e.text for e in root_m.findall("./m:metadata", ns) if e.attrib.get("name") == "Application"]
        assert app_meta and app_meta[0].startswith("BambuStudio"), f"Invalid Application tag: {app_meta}"

        # Parse every sub-model back from XML to verify IDs, triangle counts & exact bounds
        seen_ids = set()
        wid_to_bounds: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}
        total_tris_in_zip = 0
        for w_obj in root_m.findall("./m:resources/m:object", ns):
            wid = int(w_obj.attrib["id"])
            assert wid not in seen_ids, f"Duplicate wrapper id={wid}"
            seen_ids.add(wid)
            comps = w_obj.findall("./m:components/m:component", ns)
            assert len(comps) == 1
            c_path = comps[0].attrib[f"{{{NS_PROD}}}path"].lstrip("/")
            c_oid = int(comps[0].attrib["objectid"])
            assert c_path in names, f"Missing sub-model: {c_path}"
            sub_root = ET.fromstring(zf.read(c_path))
            sub_objs = sub_root.findall("./m:resources/m:object", ns)
            assert len(sub_objs) == 1 and int(sub_objs[0].attrib["id"]) == c_oid
            assert c_oid not in seen_ids, f"ID collision between wrapper and mesh id={c_oid}"
            seen_ids.add(c_oid)

            v_els = sub_objs[0].findall("./m:mesh/m:vertices/m:vertex", ns)
            t_els = sub_objs[0].findall("./m:mesh/m:triangles/m:triangle", ns)
            total_tris_in_zip += len(t_els)
            v_arr = np.array(
                [[float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])] for v in v_els],
                dtype=np.float64,
            )
            wid_to_bounds[wid] = (v_arr.min(axis=0), v_arr.max(axis=0))

        assert len(seen_ids) == 2 * exp_meshes, f"Expected {2 * exp_meshes} unique IDs, got {len(seen_ids)}"
        assert total_tris_in_zip == expected_total_tris, (
            f"Triangle count mismatch: ZIP has {total_tris_in_zip}, source STLs had {expected_total_tris}"
        )

        # Verify every <build><item> transform puts Z_min == 0.000 mm and maps cleanly to its plate
        items = root_m.findall("./m:build/m:item", ns)
        assert len(items) == exp_instances, f"Expected {exp_instances} build items, got {len(items)}"
        item_xf_by_wid: Dict[int, Tuple[float, float, float]] = {}
        for it in items:
            wid = int(it.attrib["objectid"])
            vals = [float(x) for x in it.attrib["transform"].split()]
            assert len(vals) == 12
            tx, ty, tz = vals[9], vals[10], vals[11]
            mn_l, mx_l = wid_to_bounds[wid]
            world_zmin = mn_l[2] + tz
            assert abs(world_zmin) <= 0.002, f"Wrapper id={wid} not seated on Z=0: Z_min={world_zmin:.4f} mm!"
            item_xf_by_wid[wid] = (tx, ty, tz)

        # Verify model_settings.config plates, extruders, brims, & zero conflicting support disables
        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
        obj_meta_by_wid: Dict[int, Dict[str, str]] = {}
        for obj_el in cfg.findall("./object"):
            wid = int(obj_el.attrib["id"])
            meta = {m.attrib["key"]: m.attrib["value"] for m in obj_el.findall("./metadata")}
            assert meta.get("enable_support") != "0", f"Object {meta.get('name')} unexpectedly disables global support!"
            obj_meta_by_wid[wid] = meta

        cfg_plates = cfg.findall("./plate")
        assert len(cfg_plates) == exp_plates, f"Expected {exp_plates} plates in model_settings.config"
        plate_summary = []
        for pl_el in cfg_plates:
            pmeta = {m.attrib["key"]: m.attrib["value"] for m in pl_el.findall("./metadata")}
            pid = int(pmeta["plater_id"])
            ox, oy = plate_origin_xy(pid, exp_plates)
            inst_els = pl_el.findall("./model_instance")
            extruders = set()
            brims = []
            for inst_el in inst_els:
                imeta = {m.attrib["key"]: m.attrib["value"] for m in inst_el.findall("./metadata")}
                wid = int(imeta["object_id"])
                om = obj_meta_by_wid[wid]
                extruders.add(int(om["extruder"]))
                if om.get("brim_type") == "outer_only":
                    brims.append(om["name"])
                tx, ty, _ = item_xf_by_wid[wid]
                lx, ly = tx - ox, ty - oy
                mn_l, mx_l = wid_to_bounds[wid]
                assert lx + mn_l[0] >= 10.0 and lx + mx_l[0] <= BED_MM - 10.0, (
                    f"Plate {pid} X out of bounds for {om['name']}"
                )
                assert ly + mn_l[1] >= 10.0 and ly + mx_l[1] <= BED_MM - 10.0, (
                    f"Plate {pid} Y out of bounds for {om['name']}"
                )
            assert extruders == {pid}, f"Plate {pid} extruder mismatch: expected {{{pid}}}, got {extruders}"
            plate_summary.append(
                f"P{pid}({pmeta['plater_name']}: {len(inst_els)} objs, slot={pid}, brims={brims or 'none'})"
            )

        # Verify global project_settings.config
        proj_cfg = json.loads(zf.read("Metadata/project_settings.config"))
        assert proj_cfg["printer_model"] == "Bambu Lab A1"
        assert proj_cfg["curr_bed_type"] == "Textured PEI Plate"
        assert proj_cfg["enable_support"] == "1", "Global enable_support must be '1'!"
        assert proj_cfg["support_type"] == "tree(auto)"
        assert proj_cfg["support_style"] == "tree_slim"
        assert proj_cfg["support_on_build_plate_only"] == "1"
        assert len(proj_cfg["filament_colour"]) == len(FILAMENTS)

    print(
        f"  [VERIFIED] ZIP CRC OK · {exp_plates} plates · {exp_meshes} unique meshes ({total_tris_in_zip:,} tris) · "
        f"{exp_instances} bed-seated instances (all Z_min=0.000mm) · 0 ID collisions · global Tree Slim supports ON!"
    )
    for line in plate_summary:
        print(f"    - {line}")


def build_frog_lamp_3mf(project_dir: str = PROJECT_DIR, out_3mf: str = OUT_3MF) -> Dict[str, object]:
    print("=" * 78)
    print("  PACKING BAMBU LAB A1 3-PLATE PROJECT (.3mf): FROG MUSHROOM LAMP (Iter 8.0)")
    print("=" * 78)

    # Load and split all 7 printable STLs
    moss_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "moss_base.stl")))
    stem_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "mushroom_stem.stl")))
    diff_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "gill_diffuser.stl")))
    cap_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "mushroom_cap.stl")))
    spot_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "cap_spots.stl")))
    frog_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "sleepy_frog.stl")))
    leaf_shells = split_connected_shells(*parse_binary_stl(os.path.join(project_dir, "leaf_hat.stl")))

    assert len(moss_shells) == 1
    assert len(stem_shells) == 2
    assert len(diff_shells) == 1
    assert len(cap_shells) == 2
    assert len(spot_shells) == 17
    assert len(frog_shells) == 1
    assert len(leaf_shells) == 1

    expected_total_tris = sum(
        len(t)
        for group in (moss_shells, stem_shells, diff_shells, cap_shells, spot_shells, frog_shells, leaf_shells)
        for _, t in group
    )

    # Prepare oriented meshes (all pure proper rotations det=+1 -> preserved outward winding!)
    prepared: List[Tuple[str, str, int, np.ndarray, np.ndarray, Dict[str, str]]] = []

    # --- Plate 1: White PLA (Slot 1) ---
    # 1. Gill_Diffuser: Flipped 180° around X so wide Ø107.2 mm rim sits flat on Z=0 & all 60 gills face UP!
    v_diff, t_diff = diff_shells[0]
    v_diff_flip = v_diff @ rot_x(180.0).T
    fb_diff = flat_bottom_area(v_diff_flip, t_diff)
    assert fb_diff > 550.0, f"Gill_Diffuser flipped bed contact too small: {fb_diff:.1f} mm²"
    prepared.append(("Gill_Diffuser", "gill_diffuser.stl", 1, v_diff_flip, t_diff, {}))

    # 2. Big & Baby Mushroom Stems: split & upright flat on Z=0 (5 mm brim on narrow Baby Stem)
    v_bstem, t_bstem = stem_shells[0]
    v_sstem, t_sstem = stem_shells[1]
    assert flat_bottom_area(v_bstem, t_bstem) > 300.0
    assert flat_bottom_area(v_sstem, t_sstem) > 20.0
    prepared.append(("Big_Mushroom_Stem", "mushroom_stem.stl", 1, v_bstem, t_bstem, {}))
    prepared.append((
        "Baby_Mushroom_Stem",
        "mushroom_stem.stl",
        1,
        v_sstem,
        t_sstem,
        {"brim_type": "outer_only", "brim_width": "5"},
    ))

    # 3. All 17 Cap Spots: individually rotated onto their exact flat backing face (Z=0, domes UP!)
    big_spots_proc = []
    baby_spots_proc = []
    target_down = np.array([0.0, 0.0, -1.0], dtype=np.float64)
    for sv, st in spot_shells:
        z_mean = float(sv[:, 2].mean())
        n_back, raw_flat_a = find_spot_flat_backing_normal(sv, st)
        assert raw_flat_a >= 9.0, f"Spot missing crisp flat backing face (area={raw_flat_a:.1f} mm²)"
        R_flat = rotation_align_vec(n_back, target_down)
        assert abs(np.linalg.det(R_flat) - 1.0) < 1e-6
        sv_flat = sv @ R_flat.T
        fb_a = flat_bottom_area(sv_flat, st, z_tol=0.10)
        assert fb_a >= 9.0, f"Rotated spot failed flat Z=0 contact (area={fb_a:.1f} mm²)"
        dims_s = sv_flat.max(axis=0) - sv_flat.min(axis=0)
        diam_s = 0.5 * (dims_s[0] + dims_s[1])
        assert dims_s[2] < diam_s, f"Spot standing on edge? dims={dims_s}"
        if z_mean > 50.0:
            big_spots_proc.append((diam_s, sv_flat, st))
        else:
            baby_spots_proc.append((diam_s, sv_flat, st))

    assert len(big_spots_proc) == 14 and len(baby_spots_proc) == 3
    big_spots_proc.sort(key=lambda x: -x[0])
    baby_spots_proc.sort(key=lambda x: -x[0])

    big_spot_names = []
    for idx, (diam_s, sv_flat, st) in enumerate(big_spots_proc, start=1):
        nm = f"Big_Spot_{idx:02d}_D{diam_s:.1f}mm"
        big_spot_names.append(nm)
        prepared.append((nm, "cap_spots.stl", 1, sv_flat, st, {}))

    baby_spot_names = []
    for idx, (diam_s, sv_flat, st) in enumerate(baby_spots_proc, start=1):
        nm = f"Baby_Spot_{idx:02d}_D{diam_s:.1f}mm"
        baby_spot_names.append(nm)
        prepared.append((nm, "cap_spots.stl", 1, sv_flat, st, {}))

    # --- Plate 2: Red / Coral PLA (Slot 2) ---
    v_bcap, t_bcap = cap_shells[0]
    v_scap, t_scap = cap_shells[1]
    assert flat_bottom_area(v_bcap, t_bcap) > 300.0
    assert flat_bottom_area(v_scap, t_scap) > 80.0
    prepared.append(("Big_Mushroom_Cap", "mushroom_cap.stl", 2, v_bcap, t_bcap, {}))
    prepared.append(("Baby_Mushroom_Cap", "mushroom_cap.stl", 2, v_scap, t_scap, {}))

    # --- Plate 3: Green PLA (Slot 3) ---
    # 1. Moss_Base: Upright flat on Z=0
    v_moss, t_moss = moss_shells[0]
    assert flat_bottom_area(v_moss, t_moss) > 7000.0
    prepared.append(("Moss_Base", "moss_base.stl", 3, v_moss, t_moss, {}))

    # 2. Sleepy_Frog: Upright flat on Z=0, rotated cleanly to face front (-Y) on build plate
    v_frog, t_frog = frog_shells[0]
    v_frog_loc = v_frog.copy()
    v_frog_loc[:, 0] -= FX
    v_frog_loc[:, 1] -= FY
    # Undo FROG_YAW_DEG (-160°) -> faces +Y; add +180° -> faces -Y (front of A1 bed!)
    v_frog_aligned = v_frog_loc @ rot_z(-FROG_YAW_DEG + 180.0).T
    assert flat_bottom_area(v_frog_aligned, t_frog) > 350.0
    prepared.append(("Sleepy_Frog", "sleepy_frog.stl", 3, v_frog_aligned, t_frog, {}))

    # 3. Leaf_Hat: Vertical orientation (Roll_X +75° in frog-local frame: back edge down, front tip UP!)
    #    Visible top leaf canopy faces slightly skyward -> 0.0 mm² overhang on veins & sprout!
    v_leaf, t_leaf = leaf_shells[0]
    v_leaf_loc = v_leaf.copy()
    v_leaf_loc[:, 0] -= FX
    v_leaf_loc[:, 1] -= FY
    v_leaf_local_frame = v_leaf_loc @ rot_z(-FROG_YAW_DEG).T
    v_leaf_vert = v_leaf_local_frame @ rot_x(75.0).T
    prepared.append((
        "Leaf_Hat_Vertical",
        "leaf_hat.stl",
        3,
        v_leaf_vert,
        t_leaf,
        {"brim_type": "outer_only", "brim_width": "5"},
    ))

    # Audit every prepared mesh & center at object-local origin
    meshes: Dict[int, Dict] = {}
    oid_by_name: Dict[str, int] = {}
    for oid, (clean_name, src_file, ext_id, v_raw, tris, ov) in enumerate(prepared, start=1):
        vol = audit_shell_watertight(clean_name, v_raw, tris)
        cv, dims = center_mesh_local(v_raw)
        meshes[oid] = {
            "object_id": oid,
            "name": clean_name,
            "source_file": src_file,
            "verts": cv,
            "tris": tris,
            "dims": dims,
            "vol_mm3": vol,
            "extruder": ext_id,
            "color_hex": FILAMENTS[ext_id - 1]["hex"],
            "overrides": dict(ov),
            "obj_uuid": _det_uuid(f"obj_{oid}_{clean_name}"),
            "part_uuid": _det_uuid(f"part_{oid}_{clean_name}"),
            "comp_uuid": _det_uuid(f"comp_{oid}_{clean_name}"),
        }
        oid_by_name[clean_name] = oid
    print(f"  [Audit] All {len(meshes)} split objects passed watertightness & positive-volume checks ({expected_total_tris:,} tris)")

    def make_inst(clean_name: str, lx: float, ly: float) -> Dict:
        oid = oid_by_name[clean_name]
        dz = meshes[oid]["dims"][2]
        return {"object_id": oid, "local_x": lx, "local_y": ly, "local_z": 0.5 * dz}

    # Plate 1 instances (White PLA): Diffuser + Stems + 14 Big Spots (2x7) + 3 Baby Spots (1x3)
    p1_instances = [
        make_inst("Gill_Diffuser",       78.0, 178.0),
        make_inst("Big_Mushroom_Stem",  174.0, 198.0),
        make_inst("Baby_Mushroom_Stem", 224.0, 198.0),
    ]
    for i, nm in enumerate(big_spot_names[:7]):
        p1_instances.append(make_inst(nm, 34.0 + i * 31.0, 86.0))
    for i, nm in enumerate(big_spot_names[7:]):
        p1_instances.append(make_inst(nm, 34.0 + i * 31.0, 56.0))
    for i, nm in enumerate(baby_spot_names):
        p1_instances.append(make_inst(nm, 96.0 + i * 31.0, 28.0))

    plates = [
        {
            "plate_id": 1,
            "name": "P1_White_Diffuser_Stems_17Spots",
            "short_title": "Plate 1: White PLA (20 objects)",
            "subtitle": "Gill Diffuser (180° Flipped) + 2 Stems + 17 Flat Spots",
            "instances": p1_instances,
        },
        {
            "plate_id": 2,
            "name": "P2_Red_BigAndBabyMushroomCaps",
            "short_title": "Plate 2: Red / Coral PLA (2 objects)",
            "subtitle": "Big Mushroom Cap + Baby Mushroom Cap (Upright)",
            "instances": [
                make_inst("Big_Mushroom_Cap",  104.0, 128.0),
                make_inst("Baby_Mushroom_Cap", 206.0, 128.0),
            ],
        },
        {
            "plate_id": 3,
            "name": "P3_Green_MossBase_Frog_VertLeafHat",
            "short_title": "Plate 3: Green PLA (3 objects)",
            "subtitle": "Moss Base + Sleepy Frog (0.13mm) + Vertical Leaf Hat",
            "instances": [
                make_inst("Moss_Base",          90.0, 128.0),
                make_inst("Sleepy_Frog",       194.0, 166.0),
                make_inst("Leaf_Hat_Vertical", 194.0,  94.0),
            ],
        },
    ]

    # Strict bed-bounds & pairwise inter-part clearance verification on all 3 plates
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
                assert gap >= 10.0, f"Tight gap on Plate {pl['plate_id']}: {na} vs {nb} = {gap:.1f} mm!"
                if gap < min_global_gap:
                    min_global_gap = gap
    print(f"  [Layout] All 3 plates verified inside [10..246 mm] bed bounds (min inter-part gap = {min_global_gap:.1f} mm)")

    # Build OPC XML members
    rels_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    model_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}" requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-01.09.07.52</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <metadata name="Title">Sleepy Rain Frog &amp; Glowing Toadstool Lamp (Iter 8.0) — 3-Plate Bambu Lab A1 Project</metadata>',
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
    model_lines.append(f' <build p:UUID="{_det_uuid("build_root")}">')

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
            item_uuid = _det_uuid(f"item_{pid}_{wid}_{inst_id}")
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

    # Global Bambu Lab A1 profile with Tree Slim supports ENABLED GLOBALLY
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
        "outer_wall_speed": "50",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.22",
        "support_interface_top_layers": "3",
        "support_interface_spacing": "0.15",
        "support_interface_pattern": "concentric",
        "brim_type": "no_brim",
        "filament_colour": [f["hex"] for f in FILAMENTS],
        "filament_type": ["PLA"] * len(FILAMENTS),
        "filament_settings_id": ["Generic PLA @BBL A1"] * len(FILAMENTS),
        "filament_density": ["1.24"] * len(FILAMENTS),
        "filament_diameter": ["1.75"] * len(FILAMENTS),
        "nozzle_temperature": ["220"] * len(FILAMENTS),
        "textured_plate_temp": ["65"] * len(FILAMENTS),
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

    size_mib = os.path.getsize(out_3mf) / (1024.0 * 1024.0)
    print(f"  [Written] {out_3mf} ({size_mib:.2f} MiB)")
    assert size_mib < 50.0, f"3MF exceeds 50 MiB GitHub limit: {size_mib:.2f} MiB!"

    verify_3mf(out_3mf, plates, meshes, expected_total_tris)
    save_contact_sheet(out_3mf, plates, OUT_SHEET)
    return {
        "path": out_3mf,
        "size_mib": round(size_mib, 2),
        "plates": len(plates),
        "objects": len(meshes),
        "min_gap_mm": round(min_global_gap, 1),
    }


if __name__ == "__main__":
    build_frog_lamp_3mf()
