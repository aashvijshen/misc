#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `zephyr_laptop_dock`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import TREE_SLIM_PLATE_ONLY, ZERO_SUPPORT, pack_bambu_3mf, parse_stl, split_connected_shells

FILAMENTS = [
    {"id": 1, "name": "Warm Travertine / Ivory PLA (Chassis & Dividers)", "hex": "#E5DCCB"},
    {"id": 2, "name": "Matte Terracotta Accent PLA (Vault Tub & Lid)", "hex": "#B86B4B"},
]


def main() -> None:
    div_shells = split_connected_shells(*parse_stl(os.path.join(PROJECT_DIR, "cable_dividers.stl")))

    part_specs = [
        {
            "name": "Zephyr_Dock_Base_Chassis",
            "stl": "zephyr_dock_base.stl",
            "extruder": 1,
            "overrides": {**TREE_SLIM_PLATE_ONLY, "wall_loops": "4"},
        },
        {
            "name": "Multi_Cable_Vault_Tub",
            "stl": "multi_cable_tub.stl",
            "extruder": 2,
            "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
        },
        {
            "name": "Multi_Cable_Valet_Lid",
            "stl": "multi_cable_lid.stl",
            "extruder": 2,
            "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
        },
    ]
    div_names = []
    for i, (dv, dt) in enumerate(div_shells, start=1):
        nm = f"Cable_Divider_{i}"
        div_names.append(nm)
        part_specs.append({
            "name": nm,
            "verts": dv,
            "tris": dt,
            "source_file": "cable_dividers.stl",
            "extruder": 1,
            "overrides": {**ZERO_SUPPORT, "wall_loops": "4"},
        })

    plates = [
        {
            "plate_id": 1,
            "name": "P1_Ivory_Zephyr_Dock_Chassis",
            "short_title": "Plate 1: Atelier Dock Chassis",
            "subtitle": "Warm Ivory PLA | 237 x 161 x 108 mm | Tree Slim Arch Feet",
            "auto_items": ["Zephyr_Dock_Base_Chassis"],
            "margin_mm": 8.0,
        },
        {
            "plate_id": 2,
            "name": "P2_Terracotta_Cable_Vault_and_Lid",
            "short_title": "Plate 2: Cable Vault Tub + Lid",
            "subtitle": "Terracotta Accent PLA | Captive 45° Hinge | 0 Supports",
            "auto_items": ["Multi_Cable_Vault_Tub", "Multi_Cable_Valet_Lid"],
            "gap_mm": 14.0,
        },
        {
            "plate_id": 3,
            "name": "P3_Ivory_SlideIn_Cable_Dividers",
            "short_title": "Plate 3: 3x Cable Dividers",
            "subtitle": "Warm Ivory PLA | Slide-In Vault Partitions | 0 Supports",
            "auto_items": div_names,
            "gap_mm": 12.0,
        },
    ]

    pack_bambu_3mf(
        namespace_tag="zephyr_laptop_dock.v30",
        title="Atelier Tambour & Arch 4-Zone Desk Organizer — Bambu Lab A1 Project",
        subtitle="3 Color-Grouped Plates | Chassis + Cable Vault + 3x Dividers",
        filaments=FILAMENTS,
        part_specs=part_specs,
        plate_defs=plates,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "zephyr_laptop_dock_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
