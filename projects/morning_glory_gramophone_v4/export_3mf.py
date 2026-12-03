#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `morning_glory_gramophone_v4`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Cream PLA (Cabinet Drum)", "hex": "#F2EAD8"},
    {"id": 2, "name": "Silk Antique Brass / Hemp PLA (Swan Neck, Tonearm & Classic Horn)", "hex": "#C9A050"},
    {"id": 3, "name": "Matte Black PLA (Record Platter)", "hex": "#1E1E20"},
    {"id": 4, "name": "Sakura Pink / Botanical Sage PLA (Optional Ipomoea Horn & Leaf)", "hex": "#F4B4C4"},
]

PART_SPECS = [
    {"name": "Cabinet_Drum", "stl": "cabinet_drum.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Swan_Neck_8mm_Brim", "stl": "swan_neck.stl", "extruder": 2, "overrides": {**ZERO_SUPPORT, "brim_type": "outer_only", "brim_width": "8"}},
    {"name": "Tonearm", "stl": "tonearm.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Record_Platter", "stl": "record_platter.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    {"name": "Classic_Morning_Glory_Bloom_Horn", "stl": "morning_glory_bloom.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Optional_Ipomoea_Bloom_Horn", "stl": "ipomoea_bloom.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Optional_Heart_Leaf_Clip", "stl": "heart_leaf_clip.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Cream_Cabinet_Drum",
        "short_title": "Plate 1: Cabinet Drum",
        "subtitle": "Matte Cream PLA | 93.6 x 93.6 x 25.0 mm | 0 Supports",
        "auto_items": ["Cabinet_Drum"],
    },
    {
        "plate_id": 2,
        "name": "P2_Brass_SwanNeck_and_Tonearm",
        "short_title": "Plate 2: Swan Neck & Tonearm",
        "subtitle": "Brass / Hemp PLA | 8 mm Brim on Swan Neck | 0 Supports",
        "auto_items": ["Swan_Neck_8mm_Brim", "Tonearm"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 3,
        "name": "P3_Black_Record_Platter",
        "short_title": "Plate 3: Vinyl Record Platter",
        "subtitle": "Matte Black PLA | 48.0 x 48.0 x 9.1 mm | 0 Supports",
        "auto_items": ["Record_Platter"],
    },
    {
        "plate_id": 4,
        "name": "P4_Classic_Morning_Glory_Horn",
        "short_title": "Plate 4: Classic Bloom Horn",
        "subtitle": "Silk Brass PLA | Print P4 (Classic) OR P5 (Ipomoea) | 0 Supports",
        "auto_items": ["Classic_Morning_Glory_Bloom_Horn"],
    },
    {
        "plate_id": 5,
        "name": "P5_Optional_Ipomoea_Horn_and_Leaf",
        "short_title": "Plate 5: Ipomoea Edition Horn + Leaf",
        "subtitle": "Optional Alt Edition (Pink Horn + Heart-Leaf Clip) | 0 Supports",
        "auto_items": ["Optional_Ipomoea_Bloom_Horn", "Optional_Heart_Leaf_Clip"],
        "gap_mm": 14.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="morning_glory_gramophone_v4.single",
        title="Morning-Glory Gramophone v4.4b — Bambu Lab A1 Project (1 Unit)",
        subtitle="5 Plates (P1-P3 Core + P4 Classic Horn OR P5 Ipomoea Horn & Leaf) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "morning_glory_gramophone_v4_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
