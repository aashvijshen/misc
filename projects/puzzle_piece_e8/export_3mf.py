#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `puzzle_piece_e8`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Slate PLA", "hex": "#4A5568"},
]

PART_SPECS = [
    {
        "name": "Puzzle_Piece_E8",
        "stl": "model.stl",
        "extruder": 1,
        "overrides": {
            **ZERO_SUPPORT,
            "layer_height": "0.10",
            "wall_loops": "4",
            "sparse_infill_density": "100%",
            "sparse_infill_pattern": "monotonic",
        },
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Puzzle_Piece_E8_010mm",
        "short_title": "Plate 1: Puzzle Piece E8",
        "subtitle": "0.10 mm High Quality | 4 Walls / 100% Infill | 0 Supports",
        "auto_items": ["Puzzle_Piece_E8"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="puzzle_piece_e8.v1",
        title="Replacement Puzzle Piece E8 — Bambu Lab A1 Project",
        subtitle="1 Plate | 19.4 x 17.5 x 2.5 mm | 0.10 mm Layer Height | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "puzzle_piece_e8_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
        project_settings_overrides={
            "print_settings_id": "0.10mm High Quality @BBL A1",
            "layer_height": "0.10",
            "initial_layer_print_height": "0.10",
            "wall_loops": "4",
            "sparse_infill_density": "100%",
        },
    )


if __name__ == "__main__":
    main()
