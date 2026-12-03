#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `bloomcore_slim_lotus`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import FUZZY_CERAMIC, TREE_SLIM_PLATE_ONLY, ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Bone Ceramic PLA (0.4 mm Vessel & Lid)", "hex": "#E6DEC8"},
    {"id": 2, "name": "Matte Charcoal PETG (0.4 mm Chassis & Calyx)", "hex": "#343A40", "type": "PETG", "settings_id": "Generic PETG @BBL A1", "nozzle_temp": "255", "bed_temp": "70"},
    {"id": 3, "name": "Translucent Ivory PETG (0.2 mm Petals & Dome)", "hex": "#F6F2E8", "type": "PETG", "settings_id": "Generic PETG @BBL A1", "nozzle_temp": "250", "bed_temp": "70"},
]

PETAL_02_OV = {
    **ZERO_SUPPORT,
    "layer_height": "0.10",
    "wall_loops": "3",
    "brim_type": "outer_only",
    "brim_width": "5",
}

PART_SPECS = [
    # Plate 1: Stoneware (0.4 mm)
    {"name": "Vessel_Atelier", "stl": "vessel_atelier.stl", "extruder": 1, "overrides": {**FUZZY_CERAMIC, "wall_loops": "4"}},
    {"name": "Pebble_Tray_Lid_Inverted", "stl": "pebble_tray_lid.stl", "extruder": 1, "rot_deg": (180.0, 0.0, 0.0), "overrides": {**TREE_SLIM_PLATE_ONLY, "fuzzy_skin": "contour", "fuzzy_skin_thickness": "0.12", "fuzzy_skin_point_distance": "0.35"}},
    # Plate 2: Internal Chassis (0.4 mm)
    {"name": "Puck1_USBC_Ballast", "stl": "puck1_usbc_ballast.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Puck2_Electronics_Tray", "stl": "puck2_electronics_tray.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Puck3_Mech_Cartridge", "stl": "puck3_mech_cartridge.stl", "extruder": 2, "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Sled_28BYJ48_Stepper", "stl": "sled_28byj48.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Cam_28BYJ48_Inverted", "stl": "cam_28byj48.stl", "extruder": 2, "rot_deg": (180.0, 0.0, 0.0), "overrides": {**ZERO_SUPPORT, "wall_loops": "4"}},
    {"name": "Push_Carriage_FlatSide", "stl": "push_carriage.stl", "extruder": 2, "rot_deg": (0.0, 90.0, 0.0), "overrides": TREE_SLIM_PLATE_ONLY},
    # Plate 3: 0.2 mm Nozzle Botanical Batch
    {"name": "Petal_Inner", "stl": "petal_inner.stl", "extruder": 3, "overrides": PETAL_02_OV},
    {"name": "Petal_Outer", "stl": "petal_outer.stl", "extruder": 3, "overrides": PETAL_02_OV},
    {"name": "Diffuser_Dome", "stl": "diffuser_dome.stl", "extruder": 3, "overrides": {**TREE_SLIM_PLATE_ONLY, "layer_height": "0.10", "brim_type": "outer_only", "brim_width": "4"}},
    {"name": "Calyx_Chalice", "stl": "calyx_chalice.stl", "extruder": 2, "overrides": {**TREE_SLIM_PLATE_ONLY, "layer_height": "0.10", "brim_type": "outer_only", "brim_width": "4"}},
    {"name": "LED_Piston_Inverted", "stl": "led_piston.stl", "extruder": 2, "rot_deg": (180.0, 0.0, 0.0), "overrides": {**ZERO_SUPPORT, "layer_height": "0.10"}},
    {"name": "Stem_Leaf_Accent_Optional", "stl": "stem_leaf_accent.stl", "extruder": 2, "overrides": {**TREE_SLIM_PLATE_ONLY, "layer_height": "0.10", "brim_type": "outer_only", "brim_width": "4"}},
    # Plate 4: Optional Alternate Power/Actuator Variants (0.4 mm)
    {"name": "Alt_Puck1_Battery_LiPo", "stl": "puck1_battery_lipo.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Alt_Sled_MG90S_Servo", "stl": "sled_mg90s.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_04mm_Stoneware_Vessel_and_Tray",
        "short_title": "Plate 1: Stoneware (0.4 mm)",
        "subtitle": "Matte Bone PLA | Fuzzy Skin | Vessel + Inverted Pebble Tray",
        "auto_items": ["Vessel_Atelier", "Pebble_Tray_Lid_Inverted"],
        "gap_mm": 18.0,
    },
    {
        "plate_id": 2,
        "name": "P2_04mm_Internal_Chassis_PETG",
        "short_title": "Plate 2: Internal Chassis (0.4 mm)",
        "subtitle": "Charcoal PETG | Pucks 1-3 + 28BYJ-48 Sled/Cam + Carriage",
        "auto_items": [
            "Puck1_USBC_Ballast",
            "Puck2_Electronics_Tray",
            "Puck3_Mech_Cartridge",
            "Sled_28BYJ48_Stepper",
            "Push_Carriage_FlatSide",
            "Cam_28BYJ48_Inverted",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 3,
        "name": "P3_02mm_Nozzle_Petals_Calyx_and_Dome",
        "short_title": "Plate 3: Petals & Calyx (0.2 mm)",
        "subtitle": "Switch to 0.2 mm Nozzle | 3x Inner + 3x Outer Petals + Dome/Calyx",
        "auto_items": [
            "Petal_Outer", "Petal_Outer", "Petal_Outer",
            "Petal_Inner", "Petal_Inner", "Petal_Inner",
            "Calyx_Chalice", "Diffuser_Dome", "LED_Piston_Inverted", "Stem_Leaf_Accent_Optional",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 4,
        "name": "P4_04mm_Optional_LiPo_and_MG90S_Variants",
        "short_title": "Plate 4: Optional Hardware Variants",
        "subtitle": "Cordless LiPo Puck1 + MG90S Servo Sled (Skip for USB-C/Stepper)",
        "auto_items": ["Alt_Puck1_Battery_LiPo", "Alt_Sled_MG90S_Servo"],
        "gap_mm": 16.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="bloomcore_slim_lotus.v3",
        title="BloomCore v3 Atelier Slim Lotus — Bambu Lab A1 Project",
        subtitle="4 Plates | 16 Unique Parts (20 Instances) | 0.4 mm + 0.2 mm Workflow",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "bloomcore_slim_lotus_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
