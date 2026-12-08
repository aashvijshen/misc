#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `zephyr_laptop_dock` (Iteration 3.0)."""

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

    # Fast, material-efficient Bambu A1 overrides for the large 237x161x108 mm dock base:
    # - 2 wall loops (1.68 mm combined shell across 3.2-3.5 mm vertical walls — stiff for a MacBook)
    # - 5% gyroid infill + 5 top shell layers (prevents pillowing on flat bookcase/cup floors)
    # - 160 mm/s outer wall speed (instead of throttled 55 mm/s) for ~5.5-7 hr / ~300-330g print!
    chassis_overrides = {
        **TREE_SLIM_PLATE_ONLY,
        "wall_loops": "2",
        "sparse_infill_pattern": "gyroid",
        "sparse_infill_density": "5%",
        "top_shell_layers": "5",
        "outer_wall_speed": "160",
    }

    # Crisp 3-wall overrides for the removable MacBook Charger Vault & Valet Lid (sharp Maker's Mark & 45° hinge)
    vault_overrides = {
        **ZERO_SUPPORT,
        "wall_loops": "3",
        "sparse_infill_pattern": "gyroid",
        "sparse_infill_density": "10%",
        "top_shell_layers": "4",
        "outer_wall_speed": "120",
    }

    divider_overrides = {
        **ZERO_SUPPORT,
        "wall_loops": "2",
        "sparse_infill_density": "15%",
        "outer_wall_speed": "150",
    }

    part_specs = [
        {
            "name": "Zephyr_Dock_Base_Chassis",
            "stl": "zephyr_dock_base.stl",
            "extruder": 1,
            "overrides": chassis_overrides,
        },
        {
            "name": "Multi_Cable_Vault_Tub",
            "stl": "multi_cable_tub.stl",
            "extruder": 2,
            "overrides": vault_overrides,
        },
        {
            "name": "Multi_Cable_Valet_Lid",
            "stl": "multi_cable_lid.stl",
            "extruder": 2,
            "overrides": vault_overrides,
        },
        {
            "name": "Retrofit_Snap_Catch_Post",
            "stl": "retrofit_catch_post.stl",
            "extruder": 2,
            "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "100%", "outer_wall_speed": "100"},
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
            "overrides": divider_overrides,
        })

    plates = [
        {
            "plate_id": 1,
            "name": "P1_Ivory_Zephyr_Dock_Chassis",
            "short_title": "Plate 1: Atelier Dock Chassis",
            "subtitle": "Warm Ivory PLA | 237x161x108 mm | 2 Walls, 5% Gyroid, Tree Slim Feet",
            "auto_items": ["Zephyr_Dock_Base_Chassis"],
            "margin_mm": 8.0,
        },
        {
            "plate_id": 2,
            "name": "P2_Terracotta_Cable_Vault_and_Lid",
            "short_title": "Plate 2: Cable Vault Tub + Snap-Latch Lid (+ Retrofit Post)",
            "subtitle": "Terracotta PLA | 1.75mm Filament Hinge + XY-Flex Snap-Latch | 0 Supports",
            "auto_items": ["Multi_Cable_Vault_Tub", "Multi_Cable_Valet_Lid", "Retrofit_Snap_Catch_Post"],
            "gap_mm": 12.0,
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

    project_overrides = {
        "print_settings_id": "0.24mm Draft @BBL A1",
        "layer_height": "0.24",
        "initial_layer_print_height": "0.24",
        "wall_loops": "2",
        "outer_wall_speed": "160",
        "sparse_infill_density": "5%",
        "sparse_infill_pattern": "gyroid",
        "top_shell_layers": "5",
    }

    pack_bambu_3mf(
        namespace_tag="zephyr_laptop_dock.v40",
        title="Atelier Tambour & Arch 4-Zone Desk Organizer — Bambu Lab A1 Project (v4.0)",
        subtitle="3 Color-Grouped Plates | 1.75mm Filament Hinge + XY-Flex Snap-Latch | 0.24mm Draft",
        filaments=FILAMENTS,
        part_specs=part_specs,
        plate_defs=plates,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "zephyr_laptop_dock_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
        project_settings_overrides=project_overrides,
    )


if __name__ == "__main__":
    main()
