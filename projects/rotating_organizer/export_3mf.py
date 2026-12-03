#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `rotating_organizer`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Sage Ceramic PLA", "hex": "#8BA08E"},
]

PART_SPECS = [
    {
        "name": "Botanical_Tray_250mm",
        "stl": "tray.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "6"},
    },
    {
        "name": "Spoked_Wheel_Base_200mm",
        "stl": "base.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "20%"},
    },
    {
        "name": "Fluted_Extension_Pipe",
        "stl": "pipe.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "20%"},
    },
    {
        "name": "Rosette_Retaining_Plug",
        "stl": "plug.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
    },
    {
        "name": "Lotus_Bud_Top_Cap",
        "stl": "top_cap.stl",
        "extruder": 1,
        "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
    },
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Botanical_Tray_Print_Per_Tier",
        "short_title": "Plate 1: Botanical Tray (250 mm)",
        "subtitle": "Print 1x per tier | 6 Walls | 3.05 mm bed margin | 0 Supports",
        "items": [("Botanical_Tray_250mm", 128.0, 128.0)],
        "margin_mm": 2.5,
    },
    {
        "plate_id": 2,
        "name": "P2_Weighted_Spoked_Base",
        "short_title": "Plate 2: 200 mm Spoked Base",
        "subtitle": "6-Petal Wheel Base | 4 Walls, 20% Gyroid | 0 Supports",
        "auto_items": ["Spoked_Wheel_Base_200mm"],
    },
    {
        "plate_id": 3,
        "name": "P3_Pipe_Plug_and_Top_Cap",
        "short_title": "Plate 3: Pipe + 2x Plugs + Cap",
        "subtitle": "215.6 mm Extension Pipe + 2x Rosette Plugs + Finial | 0 Supports",
        "auto_items": ["Fluted_Extension_Pipe", "Rosette_Retaining_Plug", "Rosette_Retaining_Plug", "Lotus_Bud_Top_Cap"],
        "gap_mm": 16.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="rotating_organizer.v21",
        title="Modular Rotating Botanical Organizer v2.1 — Bambu Lab A1 Project",
        subtitle="3 Plates (Print P1 2x for 2-Tier Tower) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "rotating_organizer_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
