#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `matsya_koi_wave_lamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Charcoal Slate PLA (Slate Cradle, Bayonet Cap & Eye Pins)", "hex": "#3A3F45"},
    {"id": 2, "name": "Matte Cream PLA (Koi Sculpture & Hokusai Wave Diffuser)", "hex": "#F2EAD8"},
    {"id": 3, "name": "Coral Red PLA (Lotus Blossom & Kohaku Crown)", "hex": "#E26D5A"},
]

PART_SPECS = [
    {"name": "Matsya_Slate_Cradle", "stl": "matsya_slate_cradle.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Matsya_Light_Bayonet_Cap", "stl": "matsya_light_bayonet_cap.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Matsya_Eye_Pins_Pair", "stl": "matsya_eye_pins_cassette.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Matsya_Wave_Diffuser", "stl": "matsya_wave_diffuser.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Matsya_Koi_Sculpture", "stl": "matsya_koi_sculpture.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Matsya_Lotus_Blossom", "stl": "matsya_lotus_blossom.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    {"name": "Matsya_Kohaku_Crown", "stl": "matsya_kohaku_crown.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_CharcoalSlate_Cradle_Bayonet_Eyes",
        "short_title": "Plate 1: Slate Cradle, Cap & Eyes",
        "subtitle": "Charcoal Slate PLA | 0 Supports",
        "auto_items": ["Matsya_Slate_Cradle", "Matsya_Light_Bayonet_Cap", "Matsya_Eye_Pins_Pair"],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 2,
        "name": "P2_MatteCream_Koi_and_Wave_Diffuser",
        "short_title": "Plate 2: Porcelain Koi & Wave",
        "subtitle": "Matte Cream PLA | 0 Supports",
        "auto_items": ["Matsya_Wave_Diffuser", "Matsya_Koi_Sculpture"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 3,
        "name": "P3_CoralRed_Lotus_and_Kohaku_Crown",
        "short_title": "Plate 3: Lotus & Kohaku Crown",
        "subtitle": "Coral Red PLA | 0 Supports",
        "auto_items": ["Matsya_Lotus_Blossom", "Matsya_Kohaku_Crown"],
        "gap_mm": 12.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="matsya_koi_wave_lamp.v12.single",
        title="Matsya Porcelain Koi & Moonlight-Wave Lamp — Bambu Lab A1 Project (1 Unit)",
        subtitle="3 Zero-AMS Color Plates | 7 Single-Unit Parts | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "matsya_koi_wave_lamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
