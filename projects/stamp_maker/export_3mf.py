#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `stamp_maker`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Rigid PLA+ (Main Press Chassis & Pins)", "hex": "#2D5A7B"},
    {"id": 2, "name": "PLA+ / PETG (Precision Shear & Springs)", "hex": "#D97736"},
]

MAIN_OV = {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "25%"}
FINE_SHEAR_OV = {**ZERO_SUPPORT, "layer_height": "0.16", "wall_loops": "4", "wall_generator": "arachne", "sparse_infill_density": "100%"}
SPRING_OV = {**ZERO_SUPPORT, "wall_loops": "3", "sparse_infill_density": "100%"}

PART_SPECS = [
    {"name": "Base_Frame", "stl": "parts/base_frame.stl", "extruder": 1, "overrides": MAIN_OV},
    {"name": "Lever_Handle", "stl": "parts/lever_handle.stl", "extruder": 1, "overrides": MAIN_OV},
    {"name": "Punch_Ram", "stl": "parts/punch_ram.stl", "extruder": 1, "overrides": MAIN_OV},
    {"name": "Chad_Drawer", "stl": "parts/chad_drawer.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Stripper_Bridge", "stl": "parts/stripper_bridge.stl", "extruder": 1, "overrides": MAIN_OV},
    {"name": "Size_Fence", "stl": "parts/size_fence.stl", "extruder": 1, "overrides": MAIN_OV},
    {"name": "Pivot_Pin", "stl": "parts/pivot_pin.stl", "extruder": 1, "overrides": {**MAIN_OV, "sparse_infill_density": "100%"}},
    {"name": "Cam_Pin", "stl": "parts/cam_pin.stl", "extruder": 1, "overrides": {**MAIN_OV, "sparse_infill_density": "100%"}},
    {"name": "Die_Plate", "stl": "parts/die_plate.stl", "extruder": 2, "overrides": FINE_SHEAR_OV},
    {"name": "Punch_Comb", "stl": "parts/punch_comb.stl", "extruder": 2, "overrides": FINE_SHEAR_OV},
    {"name": "Bow_Spring_L", "stl": "parts/bow_spring_L.stl", "extruder": 2, "overrides": SPRING_OV},
    {"name": "Bow_Spring_R", "stl": "parts/bow_spring_R.stl", "extruder": 2, "overrides": SPRING_OV},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Press_Frame_Lever_Ram_and_Pins",
        "short_title": "Plate 1: Main Press (8 Parts)",
        "subtitle": "0.20 mm PLA+ | 4 Walls | 0 Supports",
        "auto_items": [
            "Base_Frame",
            "Lever_Handle",
            "Chad_Drawer",
            "Punch_Ram",
            "Pivot_Pin",
            "Stripper_Bridge",
            "Cam_Pin",
            "Size_Fence",
        ],
        "gap_mm": 10.0,
    },
    {
        "plate_id": 2,
        "name": "P2_Precision_Die_Comb_and_Springs",
        "short_title": "Plate 2: Shear Die, Comb & Springs",
        "subtitle": "0.16 mm Arachne (Die/Comb) + PETG/PLA+ Springs | 0 Supports",
        "auto_items": ["Die_Plate", "Punch_Comb", "Bow_Spring_L", "Bow_Spring_R"],
        "gap_mm": 12.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="stamp_maker.v1",
        title="Variable-Size Postage Stamp Perforator — Bambu Lab A1 Project",
        subtitle="2 Plates | All 12 Printable Parts (Excl. Assembly Ref) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "stamp_maker_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
