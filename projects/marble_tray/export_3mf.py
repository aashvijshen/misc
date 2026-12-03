#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `marble_tray`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Warm Bone-Ivory PLA (Top Deck)", "hex": "#EAE3D2"},
    {"id": 2, "name": "Matte Dark Walnut PLA (Base Plinth)", "hex": "#4E3B31"},
    {"id": 3, "name": "Optional Test Marbles PLA", "hex": "#7D8590"},
]

PART_SPECS = [
    {
        "name": "Top_Deck_FaceDown",
        "stl": "top_deck.stl",
        "extruder": 1,
        "overrides": {
            **ZERO_SUPPORT,
            "wall_loops": "3",
            "wall_generator": "arachne",
            "bottom_shell_layers": "3",
        },
    },
    {
        "name": "Base_Plinth",
        "stl": "base_plinth.stl",
        "extruder": 2,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "3"},
    },
    {
        "name": "Optional_Test_Presence_Marbles",
        "stl": "presence_marbles.stl",
        "extruder": 3,
        "overrides": {**ZERO_SUPPORT, "layer_height": "0.12"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Warm_Ivory_Top_Deck_FaceDown",
        "short_title": "Plate 1: Top Deck (Face-Down)",
        "subtitle": "Warm Ivory PLA | 0.40 mm Halo Windows | Arachne | 0 Supports",
        "auto_items": ["Top_Deck_FaceDown"],
    },
    {
        "plate_id": 2,
        "name": "P2_Dark_Walnut_Base_Plinth",
        "short_title": "Plate 2: Base Plinth",
        "subtitle": "Dark Walnut PLA | Hall + WS2812B + ESP32-C3 | 0 Supports",
        "auto_items": ["Base_Plinth"],
    },
    {
        "plate_id": 3,
        "name": "P3_Optional_Printed_Test_Marbles",
        "short_title": "Plate 3: Optional Test Marbles",
        "subtitle": "Skip if using 22 mm steel balls | 0.12 mm Fine | 0 Supports",
        "auto_items": ["Optional_Test_Presence_Marbles"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="marble_tray.v32",
        title="Paired Long-Distance Presence Tray — Bambu Lab A1 Project",
        subtitle="3 Plates (Ivory Top Deck + Walnut Plinth + Optional Test Spheres) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "marble_tray_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
