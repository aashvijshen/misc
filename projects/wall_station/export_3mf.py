#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `wall_station`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf, parse_stl, split_connected_shells

FILAMENTS = [
    {"id": 1, "name": "Matte Bone White / Ivory PLA (Main Shell)", "hex": "#ECE7DC"},
    {"id": 2, "name": "Vibrant Bambu Orange PLA (Accents)", "hex": "#F07228"},
]


def main() -> None:
    clip_shells = split_connected_shells(*parse_stl(os.path.join(PROJECT_DIR, "retainer_clips.stl")))
    accent_shells = split_connected_shells(*parse_stl(os.path.join(PROJECT_DIR, "accent_inserts.stl")))

    part_specs = [
        {"name": "Back_Plate_Chassis", "stl": "back_plate.stl", "extruder": 1, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
        {"name": "Front_Shell_Bezel_FaceDown", "stl": "front_shell.stl", "extruder": 1, "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    ]
    clip_names = []
    for i, (cv, ct) in enumerate(clip_shells, start=1):
        nm = f"Retainer_Clip_{i}"
        clip_names.append(nm)
        part_specs.append({
            "name": nm,
            "verts": cv,
            "tris": ct,
            "source_file": "retainer_clips.stl",
            "extruder": 1,
            "overrides": ZERO_SUPPORT,
        })

    accent_names = []
    for i, (av, at) in enumerate(accent_shells, start=1):
        nm = f"Accent_Insert_{i}"
        accent_names.append(nm)
        part_specs.append({
            "name": nm,
            "verts": av,
            "tris": at,
            "source_file": "accent_inserts.stl",
            "extruder": 2,
            "overrides": ZERO_SUPPORT,
        })

    plates = [
        {
            "plate_id": 1,
            "name": "P1_BoneWhite_Back_Plate",
            "short_title": "Plate 1: Back Plate Chassis",
            "subtitle": "Bone White PLA | 224 x 193 x 31 mm | 0 Supports",
            "auto_items": ["Back_Plate_Chassis"],
        },
        {
            "plate_id": 2,
            "name": "P2_BoneWhite_Front_Shell_FaceDown",
            "short_title": "Plate 2: Front Bezel (Face-Down)",
            "subtitle": "Bone White PLA | 224 x 193 x 14 mm | 0 Supports",
            "auto_items": ["Front_Shell_Bezel_FaceDown"],
        },
        {
            "plate_id": 3,
            "name": "P3_BoneWhite_Retainer_Clips",
            "short_title": "Plate 3: Internal Retainers (3x)",
            "subtitle": "Bone White PLA | SDS011 Lid + Display/Cam Clips | 0 Supports",
            "auto_items": clip_names,
            "gap_mm": 12.0,
        },
        {
            "plate_id": 4,
            "name": "P4_BambuOrange_Accent_Inserts",
            "short_title": "Plate 4: Orange Accents (3x)",
            "subtitle": "Bambu Orange PLA | Waist Bars + LED Binnacle | 0 Supports",
            "auto_items": accent_names,
            "gap_mm": 12.0,
        },
    ]

    pack_bambu_3mf(
        namespace_tag="wall_station.v1",
        title="Android Things & Omnia Smart Wall Station — Bambu Lab A1 Project",
        subtitle="4 Zero-AMS Plates (Bone White Chassis/Shell/Clips + Bambu Orange Accents)",
        filaments=FILAMENTS,
        part_specs=part_specs,
        plate_defs=plates,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "wall_station_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
