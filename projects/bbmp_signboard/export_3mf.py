#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `bbmp_signboard`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf, parse_stl, split_connected_shells

FILAMENTS = [
    {"id": 1, "name": "Bright Yellow PLA (Arch & Feet)", "hex": "#F2C91D"},
    {"id": 2, "name": "Traffic Red PLA (Pillar Flutes)", "hex": "#D92B2B"},
]


def main() -> None:
    feet_shells = split_connected_shells(*parse_stl(os.path.join(PROJECT_DIR, "pedestal_feet.stl")))
    flute_shells = split_connected_shells(*parse_stl(os.path.join(PROJECT_DIR, "pillar_flutes_red.stl")))

    part_specs = [
        {
            "name": "Arch_Signboard_Bengaluru",
            "stl": "arch_signboard.stl",
            "extruder": 1,
            "overrides": {**ZERO_SUPPORT, "wall_loops": "3"},
        },
    ]
    feet_names = []
    for i, (fv, ft) in enumerate(feet_shells, start=1):
        nm = f"Pedestal_Foot_{i}"
        feet_names.append(nm)
        part_specs.append({
            "name": nm,
            "verts": fv,
            "tris": ft,
            "source_file": "pedestal_feet.stl",
            "extruder": 1,
            "overrides": ZERO_SUPPORT,
        })

    flute_names = []
    for i, (lv, lt) in enumerate(flute_shells, start=1):
        nm = f"Pillar_Flute_Red_{i}"
        flute_names.append(nm)
        part_specs.append({
            "name": nm,
            "verts": lv,
            "tris": lt,
            "source_file": "pillar_flutes_red.stl",
            "extruder": 2,
            "overrides": {**ZERO_SUPPORT, "wall_loops": "3"},
        })

    plates = [
        {
            "plate_id": 1,
            "name": "P1_Yellow_Arch_and_Pedestal_Feet",
            "short_title": "Plate 1: Yellow Arch + 2x Feet",
            "subtitle": "Bright Yellow PLA | 0 Supports | Color raised letters post-print",
            "auto_items": ["Arch_Signboard_Bengaluru", *feet_names],
            "gap_mm": 12.0,
        },
        {
            "plate_id": 2,
            "name": "P2_Red_Pillar_Flutes",
            "short_title": "Plate 2: Red Pillar Flutes (2x)",
            "subtitle": "Traffic Red PLA | 0 Supports | Press-in pillar inlays",
            "auto_items": flute_names,
            "gap_mm": 12.0,
        },
    ]

    pack_bambu_3mf(
        namespace_tag="bbmp_signboard.v3",
        title="Heritage BBMP Arch Signboard — Bambu Lab A1 Project",
        subtitle="2 Color Plates (Yellow Arch/Feet + Red Pillar Flutes) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=part_specs,
        plate_defs=plates,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "bbmp_signboard_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
