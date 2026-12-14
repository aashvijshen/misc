#!/usr/bin/env python3
"""Export native editable Bambu Lab A1 multi-plate `.3mf` project for Ratha Lamp.

Stage 1 Test Edition (`--mode test`) — 100% Single-Nozzle `0.40 mm` (Zero Nozzle Swap, Luxury 30% Gyroid):
  - Plate 1 (0.40 mm, 0.12 mm HQ): Timber Plinth Base + 4× Wheel Axle Pins + 4× Tower Lug Pins (Dark Walnut/Brown PLA)
  - Plate 2 (0.40 mm, 0.16 mm):    120-Rib Woven-Linen Drum Shade (optional) + Fluted Sanctum Diffuser Core (Warm Ivory/White PLA)
  - Plate 3 (0.40 mm, 0.12 mm HQ + Arachne): All 5 Stone Tiers (Upapitha w/ Side Maker's Mark, Carriage, Mandapa, Inverted Kapota, Vimana)
  - Plate 4 (0.40 mm, 0.08 mm Extra Fine + Arachne): 4× Flat Monolithic Lotus Wheels (+ 2× Sculpted Elephants & Front Stone Steps on `--variant elephants`!)

Stage 2 Hero Edition (`--mode hero`) — Optional Hybrid `0.40 mm` + `0.20 mm` (or All-`0.40 mm`) Multi-Plate Pack!

Run via:
  python3 projects/venera/ratha_lamp/export_3mf.py --mode test --variant standard
  python3 projects/venera/ratha_lamp/export_3mf.py --mode test --variant elephants
"""

import argparse
import os
import sys

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))


def _find_tools_dir(start_dir: str) -> str:
    cur = start_dir
    for _ in range(6):
        cand = os.path.join(cur, "tools")
        if os.path.isdir(cand):
            return cand
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(os.path.join(start_dir, "..", "..", "..", "tools"))


TOOLS_DIR = _find_tools_dir(PROJ_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import pack_bambu_3mf

# Luxury-heft Bambu A1 slicer overrides (0 supports across every plate!)
PLINTH_HEAVY_04 = {
    "enable_support": "0",
    "wall_loops": "4",
    "bottom_shell_layers": "5",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "ironing_type": "top",
    "outer_wall_speed": "55",
}

AXLE_PIN_SOLID_04 = {
    "enable_support": "0",
    "wall_loops": "6",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "100%",
    "outer_wall_speed": "45",
}

DIFFUSER_SHADE_04 = {
    "enable_support": "0",
    "wall_loops": "3",
    "bottom_shell_layers": "4",
    "top_shell_layers": "4",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "100%",
    "outer_wall_speed": "45",
    "seam_position": "aligned",
}

STONE_DETAIL_04 = {
    "enable_support": "0",
    "wall_loops": "3",
    "bottom_shell_layers": "5",
    "top_shell_layers": "5",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "45",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

WHEEL_FINE_04 = {
    "enable_support": "0",
    "wall_loops": "3",
    "bottom_shell_layers": "6",
    "top_shell_layers": "8",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "45",
    "wall_generator": "arachne",
    "wall_infill_order": "inner wall/outer wall/infill",
    "seam_position": "back",
}

STONE_DETAIL_02 = {
    "enable_support": "0",
    "wall_loops": "5",
    "bottom_shell_layers": "6",
    "top_shell_layers": "6",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "30%",
    "outer_wall_speed": "45",
    "wall_generator": "arachne",
    "seam_position": "back",
}

FILAMENTS_TEST = [
    {"id": 1, "name": "Matte Walnut / Earth Brown PLA (0.40 mm — Timber Plinth & Hex Axle Pins)", "hex": "#5C4028"},
    {"id": 2, "name": "Warm Ivory / Matte Bone White PLA (0.40 mm — Woven-Linen Drum Shade & Look-B Sanctum Diffuser)", "hex": "#F4ECD8"},
    {"id": 3, "name": "Desert Tan / Hampi Sandstone Matte PLA (0.40 mm + Arachne — Stone Chariot & Lotus Wheels)", "hex": "#C9A874"},
]

FILAMENTS_HERO = [
    {"id": 1, "name": "Matte Walnut / Earth Brown PLA (0.40 mm — Timber Plinth & Hex Axle Pins)", "hex": "#5C4028"},
    {"id": 2, "name": "Warm Ivory / Matte Bone White PLA (0.40 mm — Woven-Linen Drum Shade & Look-B Sanctum Diffuser)", "hex": "#F4ECD8"},
    {"id": 3, "name": "Desert Tan / Hampi Sandstone Matte PLA (0.40/0.20 mm Hybrid — Stone Chariot & Lotus Wheels)", "hex": "#C9A874"},
]


def export_for_mode(mode: str = "test", variant: str = "standard") -> None:
    mode_sfx = "" if mode == "test" else "_hero"
    var_sfx = "" if variant == "standard" else "_elephants"
    suffix = f"{mode_sfx}{var_sfx}"
    parts_dir = os.path.join(PROJ_DIR, f"parts{suffix}")
    previews_dir = os.path.join(PROJ_DIR, f"previews{suffix}")
    os.makedirs(previews_dir, exist_ok=True)

    stone_ov = STONE_DETAIL_04 if mode == "test" else STONE_DETAIL_02
    wheel_ov = WHEEL_FINE_04 if mode == "test" else STONE_DETAIL_02
    filaments = FILAMENTS_TEST if mode == "test" else FILAMENTS_HERO

    part_specs = [
        # Plate 1: Plinth, 4x Wheel Axle Pins & 4x Tower Alignment Lug Pins (0.40 mm)
        {"name": "Timber_Plinth_Base", "stl": "timber_plinth_base.stl", "extruder": 1, "overrides": PLINTH_HEAVY_04},
        {"name": "Wheel_Axle_Pin_1",   "stl": "wheel_axle_pin.stl",     "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Wheel_Axle_Pin_2",   "stl": "wheel_axle_pin.stl",     "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Wheel_Axle_Pin_3",   "stl": "wheel_axle_pin.stl",     "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Wheel_Axle_Pin_4",   "stl": "wheel_axle_pin.stl",     "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Tower_Lug_Pin_1",    "stl": "tower_lug_pin.stl",      "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Tower_Lug_Pin_2",    "stl": "tower_lug_pin.stl",      "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Tower_Lug_Pin_3",    "stl": "tower_lug_pin.stl",      "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        {"name": "Tower_Lug_Pin_4",    "stl": "tower_lug_pin.stl",      "extruder": 1, "overrides": AXLE_PIN_SOLID_04},
        # Plate 2: Translucent Drum Shade & Look-B Sanctum Diffuser (0.40 mm)
        {"name": "Linen_Drum_Shade",      "stl": "linen_drum_shade.stl",      "extruder": 2, "overrides": DIFFUSER_SHADE_04},
        {"name": "Sanctum_Diffuser_Core", "stl": "sanctum_diffuser_core.stl", "extruder": 2, "overrides": DIFFUSER_SHADE_04},
        # Stone Chariot Tiers & 4x Flat Lotus Wheels
        {"name": "Upapitha_Stone_Pedestal", "stl": "upapitha_stone_pedestal.stl", "extruder": 3, "overrides": STONE_DETAIL_04},
        {"name": "Carriage_Adhishthana",    "stl": "carriage_adhishthana.stl",    "extruder": 3, "overrides": STONE_DETAIL_04},
        {"name": "Lotus_Wheel_FL",          "stl": "lotus_wheel.stl",             "extruder": 3, "overrides": wheel_ov},
        {"name": "Lotus_Wheel_FR",          "stl": "lotus_wheel.stl",             "extruder": 3, "overrides": wheel_ov},
        {"name": "Lotus_Wheel_BL",          "stl": "lotus_wheel.stl",             "extruder": 3, "overrides": wheel_ov},
        {"name": "Lotus_Wheel_BR",          "stl": "lotus_wheel.stl",             "extruder": 3, "overrides": wheel_ov},
        {"name": "Mandapa_Colonnade",    "stl": "mandapa_colonnade.stl",    "extruder": 3, "overrides": stone_ov},
        {"name": "Kapota_Eaves_Cornice", "stl": "kapota_eaves_cornice.stl", "extruder": 3, "overrides": stone_ov},
        {"name": "Vimana_Temple_Tower",  "stl": "vimana_temple_tower.stl",  "extruder": 3, "overrides": stone_ov},
    ]

    if variant == "elephants":
        part_specs.extend([
            {"name": "Elephant_Left",     "stl": "elephant_left.stl",     "extruder": 3, "overrides": wheel_ov},
            {"name": "Elephant_Right",    "stl": "elephant_right.stl",    "extruder": 3, "overrides": wheel_ov},
            {"name": "Front_Stone_Steps", "stl": "front_stone_steps.stl", "extruder": 3, "overrides": wheel_ov},
        ])

    p1_items = [
        "Timber_Plinth_Base",
        "Wheel_Axle_Pin_1", "Wheel_Axle_Pin_2", "Wheel_Axle_Pin_3", "Wheel_Axle_Pin_4",
        "Tower_Lug_Pin_1", "Tower_Lug_Pin_2", "Tower_Lug_Pin_3", "Tower_Lug_Pin_4",
    ]
    p4_items = ["Lotus_Wheel_FL", "Lotus_Wheel_FR", "Lotus_Wheel_BL", "Lotus_Wheel_BR"]
    if variant == "elephants":
        p4_items.extend(["Elephant_Left", "Elephant_Right", "Front_Stone_Steps"])

    if mode == "test":
        plates = [
            {
                "plate_id": 1,
                "name": "P1_04mm_TimberPlinth_Axle_and_TowerPins",
                "short_title": "Plate 1 (0.40 mm, 0.12 HQ): Plinth & 8× Pins",
                "subtitle": "Walnut/Brown PLA | 30% Gyroid + Ballast Wells | 4× Axle + 4× Tower Lug Pins | 0 Supports",
                "auto_items": p1_items,
                "gap_mm": 10.0,
            },
            {
                "plate_id": 2,
                "name": "P2_04mm_LinenShade_and_SanctumDiffuser",
                "short_title": "Plate 2 (0.40 mm, 0.16): Shade & Diffuser",
                "subtitle": "Warm Ivory/White PLA | 3 Solid Walls (1.26 mm) | Skip Shade if Real Linen",
                "auto_items": ["Linen_Drum_Shade", "Sanctum_Diffuser_Core"],
                "gap_mm": 14.0,
            },
            {
                "plate_id": 3,
                "name": "P3_04mm_All5_StoneChariotTiers",
                "short_title": "Plate 3 (0.40 mm, 0.12 HQ): All 5 Stone Tiers",
                "subtitle": "Desert Tan Matte PLA | Arachne + Inner/Outer | Full Tier Lugs | 30% Gyroid | 0 Supports",
                "auto_items": ["Upapitha_Stone_Pedestal", "Carriage_Adhishthana", "Kapota_Eaves_Cornice", "Mandapa_Colonnade", "Vimana_Temple_Tower"],
                "gap_mm": 8.0,
            },
            {
                "plate_id": 4,
                "name": "P4_04mm_008ExtraFine_Wheels_Elephants" if variant == "elephants" else "P4_04mm_008ExtraFine_4xLotusWheels",
                "short_title": "Plate 4 (0.40 mm, 0.08 Fine): Wheels, Elephants & Steps" if variant == "elephants" else "Plate 4 (0.40 mm, 0.08 Extra Fine): 4× Wheels",
                "subtitle": "Desert Tan Matte PLA | 0.08 mm Extra Fine + Arachne | 8 Top Layers | 0 Supports",
                "auto_items": p4_items,
                "gap_mm": 10.0,
            },
        ]
        out_name = "ratha_test_130mm_elephants_a1_plates.3mf" if variant == "elephants" else "ratha_test_130mm_a1_plates.3mf"
        out_3mf = os.path.join(PROJ_DIR, out_name)
        var_lbl = " — Front Elephants Edition" if variant == "elephants" else ""
        title = f"Ratha Lamp{var_lbl} — Stage 1 Test Edition (130 mm Stone Chariot / All-0.40 mm)"
        sub = "All-0.40 mm Single-Nozzle Plates | Full Tier Lugs | 30% Gyroid Luxury Heft | Look-B Sanctum Glow | 0 Supports"
    else:
        # Hero 235mm scale splits cleanly across plates so every big piece fits 256x256 mm comfortably!
        plates = [
            {
                "plate_id": 1,
                "name": "P1_04mm_Hero_TimberPlinth_and_Pins",
                "short_title": "Plate 1 (0.40 mm): Hero Plinth & 8× Pins",
                "subtitle": "Walnut PLA | 0.12 mm HQ | 30% Gyroid | 0 Supports",
                "auto_items": p1_items,
                "gap_mm": 10.0,
            },
            {
                "plate_id": 2,
                "name": "P2_04mm_Hero_LinenDrumShade",
                "short_title": "Plate 2 (0.40 mm): Hero Ø240 mm Drum Shade",
                "subtitle": "Warm Ivory PLA | 0.16 mm | 3 Solid Walls | 0 Supports",
                "auto_items": ["Linen_Drum_Shade"],
                "gap_mm": 8.0,
            },
            {
                "plate_id": 3,
                "name": "P3_04mm_Hero_Upapitha_and_Diffuser",
                "short_title": "Plate 3 (0.40 mm): Hero Upapitha & Diffuser",
                "subtitle": "Sandstone Matte PLA (or split Diffuser) | 0.12 mm | 0 Supports",
                "auto_items": ["Upapitha_Stone_Pedestal", "Sanctum_Diffuser_Core"],
                "gap_mm": 10.0,
            },
            {
                "plate_id": 4,
                "name": "P4_04mm_Hero_Carriage_Adhishthana",
                "short_title": "Plate 4 (0.40 mm): Hero Carriage Base",
                "subtitle": "Sandstone Matte PLA | 0.12 mm HQ | 30% Gyroid | 0 Supports",
                "auto_items": ["Carriage_Adhishthana"],
                "gap_mm": 10.0,
            },
            {
                "plate_id": 5,
                "name": "P5_02mm_Hero_4xLotusWheels_and_Vimana",
                "short_title": "Plate 5 (0.20 mm): Hero 4× Wheels & Vimana",
                "subtitle": "Sandstone Matte PLA | 0.08 mm Fine + Arachne | 0 Supports",
                "auto_items": p4_items + ["Vimana_Temple_Tower"],
                "gap_mm": 10.0,
            },
            {
                "plate_id": 6,
                "name": "P6_02mm_Hero_Mandapa_and_Kapota",
                "short_title": "Plate 6 (0.20 mm): Hero Mandapa & Kapota",
                "subtitle": "Sandstone Matte PLA | 0.08 mm Fine + Arachne | 0 Supports",
                "auto_items": ["Mandapa_Colonnade", "Kapota_Eaves_Cornice"],
                "gap_mm": 10.0,
            },
        ]
        out_name = "ratha_hero_235mm_elephants_a1_plates.3mf" if variant == "elephants" else "ratha_hero_235mm_a1_plates.3mf"
        out_3mf = os.path.join(PROJ_DIR, out_name)
        var_lbl = " — Front Elephants Edition" if variant == "elephants" else ""
        title = f"Ratha Lamp{var_lbl} — Stage 2 Hero Edition (230 mm Stone Chariot / 395 mm Lamp)"
        sub = "Hybrid 0.40/0.20 mm Zero-AMS Plates | Full Tier Lugs | 30% Gyroid Luxury Heft | Look-B Sanctum Glow | 0 Supports"

    pack_bambu_3mf(
        namespace_tag=f"ratha_lamp.{mode}.{variant}.v2",
        title=title,
        subtitle=sub,
        filaments=filaments,
        part_specs=part_specs,
        plate_defs=plates,
        parts_dir=parts_dir,
        out_3mf=out_3mf,
        out_sheet=os.path.join(previews_dir, "a1_3mf_plates_sheet.png"),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["test", "hero"], default="test")
    parser.add_argument("--variant", choices=["standard", "elephants"], default="standard")
    args = parser.parse_args()
    export_for_mode(args.mode, args.variant)


if __name__ == "__main__":
    main()
