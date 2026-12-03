#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `mixtape_ribbon_lamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Charcoal Slate PLA (Plinth, Ribbon, Headband & Faceplate)", "hex": "#3A3F45"},
    {"id": 2, "name": "Matte Cream PLA (Walkman Shell, Glow Pane, Door & Plaque)", "hex": "#F2EAD8"},
    {"id": 3, "name": "Coral Red PLA (Play Keys & Headphone Earpads Sprue)", "hex": "#E26D5A"},
]

PART_SPECS = [
    {"name": "Acacia_Plinth_Cradle", "stl": "acacia_plinth_cradle.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Ribbon_Cantilever", "stl": "ribbon_cantilever.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Headphone_Arch", "stl": "headphone_arch.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Mixtape_Cassette_Faceplate", "stl": "mixtape_cassette_faceplate.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Mixtape_Body_Shell", "stl": "mixtape_body_shell.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Cassette_Glow_Window", "stl": "cassette_glow_window.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Bayonet_Puck_Door", "stl": "bayonet_puck_door.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Mixtape_Custom_Plaque", "stl": "mixtape_custom_plaque.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Mixtape_Coral_Keys_and_Earpads_Sprue", "stl": "mixtape_coral_cassette.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_CharcoalSlate_Plinth_Ribbon_Arch_Faceplate",
        "short_title": "Plate 1: Charcoal Structural Parts",
        "subtitle": "Charcoal Slate PLA | Plinth + Ribbon + Headband + Faceplate | 0 Supports",
        "auto_items": [
            "Acacia_Plinth_Cradle",
            "Ribbon_Cantilever",
            "Headphone_Arch",
            "Mixtape_Cassette_Faceplate",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 2,
        "name": "P2_MatteCream_Body_Window_Door_Plaque",
        "short_title": "Plate 2: Cream Body & Diffuser",
        "subtitle": "Matte Cream PLA | Shell + Glow Window + Rear Door + Plaque | 0 Supports",
        "auto_items": [
            "Mixtape_Body_Shell",
            "Bayonet_Puck_Door",
            "Cassette_Glow_Window",
            "Mixtape_Custom_Plaque",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 3,
        "name": "P3_CoralRed_Keys_and_Earpads_Sprue",
        "short_title": "Plate 3: Coral Keys & Earpads",
        "subtitle": "Coral Red PLA | Play Keys & Headphone Earpads Sprue | 0 Supports",
        "auto_items": ["Mixtape_Coral_Keys_and_Earpads_Sprue"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="mixtape_ribbon_lamp.v12.single",
        title="Floating Mixtape Cassette & Ribbon Lamp — Bambu Lab A1 Project (1 Unit)",
        subtitle="3 Zero-AMS Color Plates | 9 Parts | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "mixtape_ribbon_lamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
