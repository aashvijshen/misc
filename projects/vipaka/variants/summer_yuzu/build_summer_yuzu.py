#!/usr/bin/env python3
"""Build, Verify & Render Seasonal Variant 2: Summer Golden Yuzu Citrus Grove (`variants/summer_yuzu`).

Architecture:
  - Pot Base   : 16-Flute Scalloped Mediterranean Cotto Planter + Corded Waist + ~110 cm³ Internal Vault
  - Soil Lid   : Flush, Level Raked Karesansui Zen Sand-Wave Lid (concentric raked rings, zero angling)
  - Accent     : Connected 5-Stone Curved Slate Stepping Path over Sub-Sand Plinth
  - Trunk      : Hokidachi Center-Goblet Citrus Trunk + Spirally-Twisted Orchard Woodgrain + Y-Forks
  - Canopy     : 5 Clustered 16-Rosette Topiary Orchard Domes (20+20+19+19+22 = 100 sockets)
  - Daily Token: 100 Peg-Up Plump 8-Fluted Golden Yuzu Citrus Orbs with Blossom Dimple (Z=0 Support-Free)

Usage:
  python3 build_summer_yuzu.py              # Full build, audit, STL/FCStd export & studio/ortho renders
  python3 build_summer_yuzu.py --audit-only # Fast manifold, kinematic & boolean collision audit only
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
        variant_id="summer_yuzu",
        variant_dir=VARIANT_DIR,
        audit_only=("--audit-only" in sys.argv),
    )
