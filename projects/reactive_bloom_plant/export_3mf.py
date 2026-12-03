#!/usr/bin/env python3
"""Export Bambu Lab A1 `.3mf` plate project for `reactive_bloom_plant` (BloomCore v2)."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import TREE_SLIM_PLATE_ONLY, ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Peach PLA (Pot & Faceplate)", "hex": "#F2B89B"},
    {"id": 2, "name": "Espresso Brown PLA (Soil, Eyes & Smile)", "hex": "#4A3123"},
    {"id": 3, "name": "Meadow Spring Green PLA (Stem, Leaves & Moss)", "hex": "#4E9450"},
    {"id": 4, "name": "Structural PETG (Core, Plunger, Pushrod & Hub)", "hex": "#5C6773", "type": "PETG", "settings_id": "Generic PETG @BBL A1", "nozzle_temp": "255", "bed_temp": "70"},
    {"id": 5, "name": "Translucent Warm Gold / Cream PLA (Crown & Spots)", "hex": "#F2C94C"},
    {"id": 6, "name": "Blush Sakura Pink / Berry Red PLA (Petals & Toadstool)", "hex": "#F28BA8"},
]

BRIM_TREE = {**TREE_SLIM_PLATE_ONLY, "brim_type": "outer_only", "brim_width": "5"}

PART_SPECS = [
    # Plate 1: Matte Peach
    {"name": "Pot_Base", "stl": "pot_base.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Eye_Faceplate", "stl": "eye_faceplate.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    # Plate 2: Espresso Brown
    {"name": "Soil_Lid", "stl": "soil_lid.stl", "extruder": 2, "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Eye_Slider", "stl": "eye_slider.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Cat_Mouth_Flat", "stl": "cat_mouth.stl", "extruder": 2, "rot_deg": (-90.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},
    # Plate 3: Botanical Greens
    {"name": "Flower_Stem", "stl": "flower_stem.stl", "extruder": 3, "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Stem_Leaf_Oriented", "stl": "stem_leaf.stl", "extruder": 3, "rot_deg": (0.0, -90.0, 0.0), "overrides": BRIM_TREE},
    {"name": "Baby_Sprout", "stl": "baby_sprout.stl", "extruder": 3, "overrides": BRIM_TREE},
    {"name": "Moss_Inlay", "stl": "moss_inlay.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    # Plate 4: Structural PETG
    {"name": "Core_Cartridge", "stl": "core_cartridge.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Actuator_Sled_SG90", "stl": "actuator_sled_sg90.stl", "extruder": 4, "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Bottom_Plunger", "stl": "bottom_plunger.stl", "extruder": 4, "overrides": TREE_SLIM_PLATE_ONLY},
    {"name": "Pushrod_Flat_3_2mm_Side", "stl": "pushrod.stl", "extruder": 4, "rot_deg": (90.0, 0.0, 0.0), "overrides": {**ZERO_SUPPORT, "wall_loops": "4", "sparse_infill_density": "100%"}},
    {"name": "Leaf_Slider", "stl": "leaf_slider.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Switch_Carrier", "stl": "switch_carrier.stl", "extruder": 4, "overrides": ZERO_SUPPORT},
    {"name": "Stamen_Hub_Inverted", "stl": "stamen_hub.stl", "extruder": 4, "rot_deg": (180.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},
    # Plate 5: Translucent Gold & Cream
    {"name": "Stamen_Crown", "stl": "stamen_crown.stl", "extruder": 5, "overrides": ZERO_SUPPORT},
    {"name": "Toadstool_Spots", "stl": "toadstool_spots.stl", "extruder": 5, "overrides": ZERO_SUPPORT},
    # Plate 6: Blossom & Accents
    {"name": "Petal_Inner", "stl": "petal_inner.stl", "extruder": 6, "overrides": BRIM_TREE},
    {"name": "Petal_Outer", "stl": "petal_outer.stl", "extruder": 6, "overrides": BRIM_TREE},
    {"name": "Blush_Cheek", "stl": "blush_cheek.stl", "extruder": 6, "rot_deg": (180.0, 0.0, 0.0), "overrides": {**ZERO_SUPPORT, "brim_type": "outer_only", "brim_width": "4"}},
    {"name": "Sensor_Toadstool_Cap", "stl": "sensor_toadstool.stl", "extruder": 6, "overrides": TREE_SLIM_PLATE_ONLY},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_MattePeach_Pot_and_Faceplate",
        "short_title": "Plate 1: Pot & Faceplate",
        "subtitle": "Matte Peach PLA | 0 Supports",
        "auto_items": ["Pot_Base", "Eye_Faceplate"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 2,
        "name": "P2_Espresso_Soil_EyeSlider_Mouth",
        "short_title": "Plate 2: Soil, Eyes & Smile",
        "subtitle": "Espresso Brown PLA | Tree Slim on Soil Lid",
        "auto_items": ["Soil_Lid", "Eye_Slider", "Cat_Mouth_Flat"],
        "gap_mm": 14.0,
    },
    {
        "plate_id": 3,
        "name": "P3_Greens_Stem_2xLeaves_Sprout_Moss",
        "short_title": "Plate 3: Botanical Greens",
        "subtitle": "Spring Green PLA | Stem + 2x Leaves + Sprout + Moss",
        "auto_items": ["Flower_Stem", "Moss_Inlay", "Stem_Leaf_Oriented", "Stem_Leaf_Oriented", "Baby_Sprout"],
        "gap_mm": 14.0,
    },
    {
        "plate_id": 4,
        "name": "P4_Structural_PETG_Drive_Core",
        "short_title": "Plate 4: Structural PETG Core",
        "subtitle": "PETG | Pushrod Flat on Side + Cartridge, Sled, Plunger, Hub",
        "auto_items": [
            "Core_Cartridge",
            "Pushrod_Flat_3_2mm_Side",
            "Bottom_Plunger",
            "Actuator_Sled_SG90",
            "Switch_Carrier",
            "Leaf_Slider",
            "Stamen_Hub_Inverted",
        ],
        "gap_mm": 12.0,
    },
    {
        "plate_id": 5,
        "name": "P5_Gold_and_Cream_Crown_and_Spots",
        "short_title": "Plate 5: Crown & Toadstool Spots",
        "subtitle": "Translucent Gold / Cream PLA | 0 Supports",
        "auto_items": ["Stamen_Crown", "Toadstool_Spots"],
        "gap_mm": 16.0,
    },
    {
        "plate_id": 6,
        "name": "P6_Blossom_6xPetals_2xCheeks_Toadstool",
        "short_title": "Plate 6: Petals, Cheeks & Cap",
        "subtitle": "Blush Pink / Berry Red | 3x Inner + 3x Outer + 2x Cheeks + Cap",
        "auto_items": [
            "Petal_Outer", "Petal_Outer", "Petal_Outer",
            "Petal_Inner", "Petal_Inner", "Petal_Inner",
            "Sensor_Toadstool_Cap", "Blush_Cheek", "Blush_Cheek",
        ],
        "gap_mm": 12.0,
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="reactive_bloom_plant.v2",
        title="BloomCore v2 Modular Reactive Blooming Plant — Bambu Lab A1 Project",
        subtitle="6 Zero-AMS Color Plates | 22 Unique Parts (28 Instances)",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "reactive_bloom_plant_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
