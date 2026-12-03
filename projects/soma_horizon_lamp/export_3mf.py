#!/usr/bin/env python3
"""Export single-unit Bambu Lab A1 `.3mf` plate project for `soma_horizon_lamp`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Bone-Alabaster PLA (Horizon Arch)", "hex": "#EDE8DC"},
    {"id": 2, "name": "Matte Charcoal PLA (Sensor Plinth & Optional Kapi Valet)", "hex": "#3A3F45"},
    {"id": 3, "name": "Silk Champagne-Gold PLA (Emblem Medallion Sprue)", "hex": "#D1B06B"},
]

PART_SPECS = [
    {"name": "Horizon_Arch", "stl": "horizon_arch.stl", "extruder": 1, "overrides": ZERO_SUPPORT},
    {"name": "Sensor_Plinth", "stl": "sensor_plinth.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
    {"name": "Co_Molded_Emblem_Sprue", "stl": "co_molded_emblem_cassette.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
    {"name": "Optional_Kapi_Cork_Valet", "stl": "kapi_cork_valet.stl", "extruder": 2, "overrides": ZERO_SUPPORT},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_BoneAlabaster_Horizon_Arch",
        "short_title": "Plate 1: Horizon Sunset Arch",
        "subtitle": "Bone-Alabaster PLA | 146 x 74 x 38 mm | 0 Supports",
        "auto_items": ["Horizon_Arch"],
    },
    {
        "plate_id": 2,
        "name": "P2_Charcoal_Sensor_Plinth",
        "short_title": "Plate 2: Magnetic Sensor Plinth",
        "subtitle": "Matte Charcoal PLA | 160 x 74.5 x 18.5 mm | 0 Supports",
        "auto_items": ["Sensor_Plinth"],
    },
    {
        "plate_id": 3,
        "name": "P3_SilkGold_Emblem_Sprue",
        "short_title": "Plate 3: Emblem Medallion Sprue",
        "subtitle": "Silk Champagne-Gold PLA | Bed-Safe Sprue w/ Spares | 0 Supports",
        "auto_items": ["Co_Molded_Emblem_Sprue"],
    },
    {
        "plate_id": 4,
        "name": "P4_Optional_Kapi_Cork_Coffee_Valet",
        "short_title": "Plate 4: Optional Kapi & Cork Valet",
        "subtitle": "Matte Charcoal PLA | Companion 3-Vial Coffee Valet | 0 Supports",
        "auto_items": ["Optional_Kapi_Cork_Valet"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="soma_horizon_lamp.v44.single",
        title="Soma-Horizon Rolling-Sphere Sunset Lamp v4.4 — Bambu Lab A1 Project (1 Unit)",
        subtitle="4 Plates (P1-P3 Soma-Horizon Lamp + P4 Optional Kapi Valet) | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "soma_horizon_lamp_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
