#!/usr/bin/env python3
"""Build, Verify & Render Seasonal Variant 3: Winter Windswept Alpine Pine (`variants/winter_pine`).

Architecture:
  - Pot Base   : 4-Lobed Japanese Mokko Quatrefoil Tray + Beveled Waist + ~110 cm³ Internal Vault
  - Soil Lid   : Flush, Level Pebbley-Gravel Alpine Bed (~160 river pebbles, zero angling)
  - Accent     : Front-Left Glacial Ice Outcrop (octagonal frozen pool plinth + 5 hexagonal crystal spires)
  - Trunk      : Fukinagashi Right-Anchored Windswept Pine + Plated Kuromatsu Bark Scales + Y-Forks
  - Canopy     : 5 Asymmetric Streamlined Windswept Wing Pads (22+17+19+20+22 = 100 sockets)
  - Daily Token: 100 Peg-Up 6-Pointed Dendritic Frost Snowflake Crystals (Z=0 Support-Free)

Usage:
  python3 build_winter_pine.py              # Full build, audit, STL/FCStd export & studio/ortho renders
  python3 build_winter_pine.py --audit-only # Fast manifold, kinematic & boolean collision audit only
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
        variant_id="winter_pine",
        variant_dir=VARIANT_DIR,
        audit_only=("--audit-only" in sys.argv),
    )
