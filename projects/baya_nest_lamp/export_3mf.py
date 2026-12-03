#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `baya_nest_lamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Earth Brown PLA (Plinth & Arch Bough)", "hex": "#6E5A44"},
    {"id": 2, "name": "Hemp Rope PLA (Woven Nest & Cap)", "hex": "#B9996B"},
    {"id": 3, "name": "Pastel Mint PLA (Songbird Body)", "hex": "#A8E0C8"},
    {"id": 4, "name": "Matte Cream PLA (Bird Belly & Keepsake Plaque)", "hex": "#F2EAD8"},
    {"id": 5, "name": "Coral Red PLA (Bird Beak Sprue)", "hex": "#E26D5A"},
    {"id": 6, "name": "Charcoal Slate PLA (Bird Eye-Pin Sprue)", "hex": "#3A3F45"},
]

PART_SPECS = [
    {"name": "Acacia_Pebble_Plinth", "stl": "acacia_pebble_plinth.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Arch_Bough", "stl": "baya_arch_bough.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Woven_Nest", "stl": "baya_woven_nest.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Nest_Cap", "stl": "baya_nest_cap.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Bird_Body", "stl": "baya_bird_body.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Bird_Belly", "stl": "baya_bird_belly.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Custom_Plaque", "stl": "baya_custom_plaque.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Beak_Sprue_w_Spares", "stl": "baya_beak_cassette.stl", "extruder": 5, "overrides": ZERO_SUPPORT},
    {"name": "Baya_Eye_Pins_Sprue_w_Spares", "stl": "baya_eye_cassette.stl", "extruder": 6, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_EarthBrown_Plinth_and_Arch",
        "short_title": "Plate 1: Plinth & Arch Bough",
        "subtitle": "Earth Brown PLA | 0 Supports | 0 Brim",
        "auto_items": ["Acacia_Pebble_Plinth", "Baya_Arch_Bough"],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 2,
        "name": "P2_HempRope_Woven_Nest_and_Cap",
        "short_title": "Plate 2: Woven Nest & Cap",
        "subtitle": "Hemp Rope PLA | 0 Supports | 0 Brim",
        "auto_items": ["Baya_Woven_Nest", "Baya_Nest_Cap"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 3,
        "name": "P3_PastelMint_Songbird_Body",
        "short_title": "Plate 3: Songbird Body",
        "subtitle": "Pastel Mint PLA | 0 Supports",
        "auto_items": ["Baya_Bird_Body"],
    },
    {
        "plate_id": 4,
        "name": "P4_MatteCream_Belly_and_Plaque",
        "short_title": "Plate 4: Bird Belly & Plaque",
        "subtitle": "Matte Cream PLA | 0 Supports",
        "auto_items": ["Baya_Bird_Belly", "Baya_Custom_Plaque"],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 5,
        "name": "P5_CoralRed_Beak_Sprue",
        "short_title": "Plate 5: Bird Beak Sprue",
        "subtitle": "Coral Red PLA | 1.87g Bed-Safe Sprue w/ Spares | 0 Supports",
        "auto_items": ["Baya_Beak_Sprue_w_Spares"],
    },
    {
        "plate_id": 6,
        "name": "P6_Charcoal_Eye_Pins_Sprue",
        "short_title": "Plate 6: Bird Eye-Pin Sprue",
        "subtitle": "Charcoal Slate PLA | 0.98g 3-Rib Eye Pins w/ Spares | 0 Supports",
        "auto_items": ["Baya_Eye_Pins_Sprue_w_Spares"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="baya_nest_lamp.v73.single",
        title="Baya Weaver Nest Lantern & Songbird — Bambu Lab A1 Project (1 Unit)",
        subtitle="6 Zero-AMS Color Plates | Complete Single Lamp | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "baya_nest_lamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
