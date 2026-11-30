#!/usr/bin/env python3
"""Build, Verify & Render Seasonal Variant 1: Autumn Crimson Momiji Maple (`variants/autumn_maple`).

Architecture:
  - Pot Base   : 8-Faceted Chamfered Tokoname Tray + Bracket Feet + ~110 cm³ Internal Leaf Vault
  - Soil Lid   : Flush, Level Forest-Loam Bed (zero angling) + Poka-Yoke Key
  - Accent     : Large (~58 x 39 mm) Organic Shapeless Sky-Blue Rainwater Puddle with Dual Ripples
  - Trunk      : Sokan Twin-Trunk Maple (Mother + Pond-Leaning Daughter) + Woodgrain + Contoured Y-Forks
  - Canopy     : 7 Star-Scalloped Pagoda Maple Leaf Fans (16+14+14+15+15+13+13 = 100 sockets)
  - Daily Token: 100 Peg-Up 5-Pointed Momiji Maple Leaves with Raised Veins (Z=0 Support-Free)

Usage:
  python3 build_autumn_maple.py              # Full build, audit, STL/FCStd export & studio/ortho renders
  python3 build_autumn_maple.py --audit-only # Fast manifold, kinematic & boolean collision audit only
"""

import os
import sys

VARIANT_DIR = os.path.dirname(os.path.abspath(__file__))
VARIANTS_ROOT = os.path.dirname(VARIANT_DIR)
if VARIANTS_ROOT not in sys.path:
    sys.path.insert(0, VARIANTS_ROOT)

from seasonal_engine import run_variant_pipeline  # noqa: E402


if __name__ == "__main__":
    run_variant_pipeline(
        variant_id="autumn_maple",
        variant_dir=VARIANT_DIR,
        audit_only=("--audit-only" in sys.argv),
    )
