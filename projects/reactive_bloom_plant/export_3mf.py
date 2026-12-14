#!/usr/bin/env python3
"""Export native Bambu Lab A1 multi-plate `.3mf` project for `reactive_bloom_plant` (BloomCore v2).

Plate 1 is a single-spool (~60-75 min, zero electronics) fast mechanism sanity test
covering the stem, flat pushrod, concealed leaf slider + 1 leaf, split stamen hub/crown,
and 1 inner + 1 outer petal so tolerances and C-clip snap-fits can be verified first.
Plates 2-7 contain the complete zero-AMS single-color production breakdown (all 22 unique
parts / 27 assembled instances).
"""

import math
import os
import sys
from collections import defaultdict

import numpy as np

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import (
    TREE_SLIM_PLATE_ONLY,
    ZERO_SUPPORT,
    pack_bambu_3mf,
    parse_stl,
)


def make_flat_back_aligner(stl_filename: str):
    """Compute an exact rotation matrix that places the largest planar face onto Z = 0 (-Z normal)."""
    verts, tris = parse_stl(os.path.join(PROJECT_DIR, stl_filename))
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    cr = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cr, axis=1)
    norms = cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-9)

    buckets = defaultdict(lambda: [0.0, np.zeros(3, dtype=np.float64)])
    for ni, ai in zip(norms, areas):
        key = tuple(np.round(ni, 2))
        buckets[key][0] += float(ai)
        buckets[key][1] += ni.astype(np.float64) * float(ai)

    best_area, weighted_n = max(buckets.values(), key=lambda item: item[0])
    n_src = weighted_n / np.linalg.norm(weighted_n)
    n_dst = np.array([0.0, 0.0, -1.0], dtype=np.float64)

    dot = float(np.clip(np.dot(n_src, n_dst), -1.0, 1.0))
    if dot > 0.999999:
        rot_mat = np.eye(3, dtype=np.float64)
    elif dot < -0.999999:
        rot_mat = np.diag([1.0, -1.0, -1.0])
    else:
        axis = np.cross(n_src, n_dst)
        axis /= np.linalg.norm(axis)
        angle = math.acos(dot)
        kx, ky, kz = axis
        K = np.array(
            [[0.0, -kz, ky], [kz, 0.0, -kx], [-ky, kx, 0.0]],
            dtype=np.float64,
        )
        rot_mat = np.eye(3) + math.sin(angle) * K + (1.0 - math.cos(angle)) * (K @ K)

    def _transform(v_in: np.ndarray) -> np.ndarray:
        v_rot = (v_in.astype(np.float64) @ rot_mat.T).astype(np.float32)
        # Sanity check: largest planar face sits flat at z_min
        z_min = float(v_rot[:, 2].min())
        flat_mask = np.abs(v_rot[:, 2] - z_min) < 0.05
        assert int(flat_mask.sum()) >= 12, (
            f"Expected flat bed seating on {stl_filename}, got only {int(flat_mask.sum())} base verts"
        )
        return v_rot

    return _transform


FILAMENTS = [
    {"id": 1, "name": "Matte Peach PLA (Pot & Eye Faceplate)", "hex": "#EFA991"},
    {"id": 2, "name": "Matte Espresso Brown PLA (Soil, Eye Slider & Mouth)", "hex": "#5C4033"},
    {"id": 3, "name": "Matte Cream PLA (Toadstool Spots & Stem)", "hex": "#F5EFE0"},
    {
        "id": 4,
        "name": "Tough PETG Charcoal (Sanity Plate & Internal Mechatronics)",
        "hex": "#3B424D",
        "type": "PETG",
        "settings_id": "Generic PETG @BBL A1",
        "nozzle_temp": "250",
        "bed_temp": "70",
    },
    {"id": 5, "name": "Matte Meadow Green PLA/PETG (Stem, Leaves, Sprout & Moss)", "hex": "#45A058"},
    {"id": 6, "name": "Sakura Pink PLA/PETG (Lotus Petals & Blush Cheeks)", "hex": "#F58CA8"},
    {"id": 7, "name": "Translucent Warm Gold PLA (Glowing Stamen Crown)", "hex": "#F5C43D"},
    {"id": 8, "name": "Berry Red PLA (Toadstool Cap)", "hex": "#D93832"},
]

BRIM_UPRIGHT = {
    **ZERO_SUPPORT,
    "brim_type": "outer_only",
    "brim_width": "4",
}

FINE_INLAY = {
    **ZERO_SUPPORT,
    "layer_height": "0.16",
    "wall_loops": "3",
}

PETAL_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "layer_height": "0.16",
    "wall_loops": "3",
    "brim_type": "outer_only",
    "brim_width": "5",
}

LEAF_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "layer_height": "0.16",
    "wall_loops": "3",
    "brim_type": "outer_only",
    "brim_width": "4",
}

STAMEN_CROWN_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "layer_height": "0.16",
    "wall_loops": "3",
    "sparse_infill_density": "10%",
    "brim_type": "outer_only",
    "brim_width": "4",
}

STEM_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "brim_type": "outer_only",
    "brim_width": "4",
}

SOIL_LID_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "brim_type": "outer_only",
    "brim_width": "5",
}

PLUNGER_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "brim_type": "outer_only",
    "brim_width": "4",
}

PUSHROD_FLAT_OV = {
    **ZERO_SUPPORT,
    "wall_loops": "4",
    "sparse_infill_density": "100%",
}

FAST_SANITY_BASE = {
    "layer_height": "0.20",
    "wall_loops": "2",
    "sparse_infill_density": "10%",
    "outer_wall_speed": "180",
    "inner_wall_speed": "250",
}

BABY_SPROUT_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "brim_type": "outer_only",
    "brim_width": "4",
}

TOADSTOOL_SPOTS_OV = {
    **TREE_SLIM_PLATE_ONLY,
    "layer_height": "0.16",
    "brim_type": "outer_only",
    "brim_width": "4",
}

align_cheek_flat = make_flat_back_aligner("blush_cheek.stl")

PART_SPECS = [
    # --- Plate 1: Single-Spool Fastest Sanity Test (0.20 mm, 180 mm/s outer wall, ~1h15-1h30) ---
    {"name": "Sanity_Flower_Stem", "stl": "flower_stem.stl", "extruder": 4, "overrides": {**STEM_OV, **FAST_SANITY_BASE}},
    {"name": "Sanity_Pushrod_Flat", "stl": "pushrod.stl", "extruder": 4, "rot_deg": (90.0, 0.0, 0.0), "overrides": {**PUSHROD_FLAT_OV, "outer_wall_speed": "180", "inner_wall_speed": "250"}},
    {"name": "Sanity_Leaf_Slider", "stl": "leaf_slider.stl", "extruder": 4, "overrides": {**ZERO_SUPPORT, **FAST_SANITY_BASE, "wall_loops": "3"}},
    {"name": "Sanity_Stem_Leaf", "stl": "stem_leaf.stl", "extruder": 4, "overrides": {**LEAF_OV, **FAST_SANITY_BASE}},
    {"name": "Sanity_Stamen_Hub", "stl": "stamen_hub.stl", "extruder": 4, "rot_deg": (180.0, 0.0, 0.0), "overrides": {**ZERO_SUPPORT, **FAST_SANITY_BASE}},
    {"name": "Sanity_Stamen_Crown", "stl": "stamen_crown.stl", "extruder": 4, "overrides": {**STAMEN_CROWN_OV, **FAST_SANITY_BASE}},
    {"name": "Sanity_Petal_Inner", "stl": "petal_inner.stl", "extruder": 4, "overrides": {**PETAL_OV, **FAST_SANITY_BASE}},
    {"name": "Sanity_Petal_Outer", "stl": "petal_outer.stl", "extruder": 4, "overrides": {**PETAL_OV, **FAST_SANITY_BASE}},
    # --- Plate 2: Matte Peach Pot Shell & Eye Mask (Extruder 1) ---
    {"name": "Pot_Base", "stl": "pot_base.stl", "extruder": 1, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    {"name": "Eye_Faceplate", "stl": "eye_faceplate.stl", "extruder": 1, "overrides": {**BRIM_UPRIGHT, "layer_height": "0.16"}},
    # --- Plate 3: Espresso Brown Soil, Eye Slider & Mouth (Extruder 2) ---
    {"name": "Soil_Lid", "stl": "soil_lid.stl", "extruder": 2, "overrides": SOIL_LID_OV},
    {"name": "Eye_Slider", "stl": "eye_slider.stl", "extruder": 2, "overrides": {**BRIM_UPRIGHT, "layer_height": "0.16"}},
    {"name": "Cat_Mouth_Flat", "stl": "cat_mouth.stl", "extruder": 2, "rot_deg": (-90.0, 0.0, 0.0), "overrides": FINE_INLAY},
    # --- Plate 4: Structural Mechatronics in Tough PETG (Extruder 4) ---
    {"name": "Core_Cartridge", "stl": "core_cartridge.stl", "extruder": 4, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    {"name": "Actuator_Sled_SG90", "stl": "actuator_sled_sg90.stl", "extruder": 4, "rot_deg": (90.0, 0.0, 0.0), "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Bottom_Plunger", "stl": "bottom_plunger.stl", "extruder": 4, "overrides": PLUNGER_OV},
    {"name": "Pushrod_Flat", "stl": "pushrod.stl", "extruder": 4, "rot_deg": (90.0, 0.0, 0.0), "overrides": PUSHROD_FLAT_OV},
    {"name": "Leaf_Slider", "stl": "leaf_slider.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Switch_Carrier", "stl": "switch_carrier.stl", "extruder": 4, "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Stamen_Hub", "stl": "stamen_hub.stl", "extruder": 4, "rot_deg": (180.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},
    # --- Plate 5: Botanical Greens (Extruder 5) ---
    {"name": "Flower_Stem", "stl": "flower_stem.stl", "extruder": 5, "overrides": STEM_OV},
    {"name": "Stem_Leaf", "stl": "stem_leaf.stl", "extruder": 5, "overrides": LEAF_OV},
    {"name": "Baby_Sprout_Flat", "stl": "baby_sprout.stl", "extruder": 5, "rot_deg": (90.0, 0.0, 0.0), "overrides": BABY_SPROUT_OV},
    {"name": "Moss_Inlay", "stl": "moss_inlay.stl", "extruder": 5, "overrides": ZERO_SUPPORT},
    # --- Plate 6: Sakura Pink Petals & Blush Cheeks (Extruder 6) ---
    {"name": "Petal_Inner", "stl": "petal_inner.stl", "extruder": 6, "overrides": PETAL_OV},
    {"name": "Petal_Outer", "stl": "petal_outer.stl", "extruder": 6, "overrides": PETAL_OV},
    {"name": "Blush_Cheek_Flat", "stl": "blush_cheek.stl", "extruder": 6, "transform_fn": align_cheek_flat, "overrides": FINE_INLAY},
    # --- Plate 7: Small Multi-Color Accents (Extruders 7, 8, 3) ---
    {"name": "Stamen_Crown", "stl": "stamen_crown.stl", "extruder": 7, "overrides": STAMEN_CROWN_OV},
    {"name": "Sensor_Toadstool", "stl": "sensor_toadstool.stl", "extruder": 8, "overrides": {**TREE_SLIM_PLATE_ONLY, "layer_height": "0.16"}},
    {"name": "Toadstool_Spots", "stl": "toadstool_spots.stl", "extruder": 3, "overrides": TOADSTOOL_SPOTS_OV},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_FAST_SANITY_TEST_PETG",
        "short_title": "Plate 1: Fast Sanity Test (0.20 mm, 180 mm/s)",
        "subtitle": "1 Spool PETG | Stem + Flat Rod + Closed Slider + Leaf + Stamen + 2 Petals",
        "auto_items": [
            "Sanity_Flower_Stem",
            "Sanity_Pushrod_Flat",
            "Sanity_Leaf_Slider",
            "Sanity_Stem_Leaf",
            "Sanity_Stamen_Hub",
            "Sanity_Stamen_Crown",
            "Sanity_Petal_Inner",
            "Sanity_Petal_Outer",
        ],
        "gap_mm": 14.0,
    },
    {
        "plate_id": 2,
        "name": "P2_MattePeach_Pot_and_EyeFaceplate",
        "short_title": "Plate 2: Kawaii Pot & Eye Mask",
        "subtitle": "Matte Peach PLA | 0 Supports | Crisp Inner Track",
        "auto_items": ["Pot_Base", "Eye_Faceplate"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 3,
        "name": "P3_EspressoBrown_Soil_EyeSlider_Mouth",
        "short_title": "Plate 3: Soil Lid, Eyes & Mouth",
        "subtitle": "Espresso Brown PLA | Tree Supports on Soil Lid Only",
        "auto_items": ["Soil_Lid", "Eye_Slider", "Cat_Mouth_Flat"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 4,
        "name": "P4_ToughPETG_Internal_Mechatronics",
        "short_title": "Plate 4: Internal Mechatronics",
        "subtitle": "Tough PETG | Core, Sled, Plunger, Flat Rod & Stamen Hub",
        "auto_items": [
            "Core_Cartridge",
            "Actuator_Sled_SG90",
            "Bottom_Plunger",
            "Pushrod_Flat",
            "Leaf_Slider",
            "Switch_Carrier",
            "Stamen_Hub",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 5,
        "name": "P5_MeadowGreen_Stem_Leaves_Sprout_Moss",
        "short_title": "Plate 5: Botanical Greens",
        "subtitle": "Meadow Green | Stem, 2x Leaves, Flat Sprout & Moss",
        "auto_items": [
            "Flower_Stem",
            "Stem_Leaf",
            "Stem_Leaf",
            "Baby_Sprout_Flat",
            "Moss_Inlay",
        ],
        "gap_mm": 14.0,
    },
    {
        "plate_id": 6,
        "name": "P6_SakuraPink_Petals_and_Cheeks",
        "short_title": "Plate 6: Lotus Petals & Cheeks",
        "subtitle": "Sakura Pink | 0.16 mm | 3x Inner, 3x Outer & 2x Flat Cheeks",
        "auto_items": [
            "Petal_Outer",
            "Petal_Outer",
            "Petal_Outer",
            "Petal_Inner",
            "Petal_Inner",
            "Petal_Inner",
            "Blush_Cheek_Flat",
            "Blush_Cheek_Flat",
        ],
        "gap_mm": 14.0,
    },
    {
        "plate_id": 7,
        "name": "P7_Small_Accents_Crown_Toadstool_Spots",
        "short_title": "Plate 7: Small Color Accents",
        "subtitle": "Gold Crown, Red Cap & Cream Spots | Print 1 Color / Object",
        "auto_items": ["Stamen_Crown", "Sensor_Toadstool", "Toadstool_Spots"],
        "gap_mm": 22.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="reactive_bloom_plant.v2",
        title="BloomCore v2 Reactive Blooming Plant — Bambu Lab A1 Project",
        subtitle="7 Plates (P1 Fast Sanity Test + P2-P7 Full Zero-AMS Kit) | 0.4 mm Nozzle",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "reactive_bloom_plant_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
