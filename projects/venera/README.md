# VENERA — Heritage Monument Architectural Lighting Line

**Venera** is a collectible series of museum-detail, zero-support 3D-printed architectural heritage lamps engineered for single-extruder production on the **Bambu Lab A1** (`256 × 256 × 256 mm` Textured PEI plate, zero AMS, zero supports). Every monument pairs carved matte-mineral architecture with warm **Look-B subtle interior sanctum bleeding light** (`2200K`) and raking overhead downlight (`2700K`).

---

## Universal Venera Product Line Standards

| Standard | Specification | Rationale |
| :--- | :--- | :--- |
| **Lighting (Stage 1 Compact / Desk)** | Dual standard `Ø37.5 mm` warm LED tealights (`Ø39.8 mm` slip-fit wells + `Ø26 mm` underside switch port) | Zero soldering, instant swap, warm *diya*-like interior bleed + top shade downlight |
| **Lighting (Stage 2 Hero / Table)** | `5V` USB Dual-Zone Dimmer (COB ring + warm sanctum LED) or `3W–7W` `2700K` LED bulb via built-in `Ø10.8 mm` M10 conduit | Cool-running `<38°C` for PLA, stepless dimming, swappable onto a real timber slab plinth |
| **Plinth & Weighting** | Chamfered wood-swap plinth w/ concealed top-fill ballast wells + `30%` Gyroid structural infill | Heavy stone-like tabletop feel (`+80–150 g` ballast) with 4-corner dowel registration |
| **Material & Patina** | Matte PLA (*Desert Tan* / *Almond Yellow* / *Savannah Yellow*) + burnt-umber acrylic wash + cream dry-brush + matte water-based varnish | Authentic chiseled stone depth with zero sanding and zero toxic fumes; see [FINISHING_AND_HARDWARE_GUIDE.md](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/FINISHING_AND_HARDWARE_GUIDE.md) |
| **Print Profile (Bambu Lab A1)** | Single-nozzle `0.40 mm` (`0.12 mm High Quality` + `Arachne` + `Inner/Outer` + `No cooling first 1 layer` for architectural tiers; `0.08 mm Extra Fine` for hero detail plates), Fuzzy Skin OFF | Eliminates Layer-1 overhang curling and preserves sub-millimeter carved reliefs; see [BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md) |
| **Maker's Mark** | Flush recessed `cartouche` emblem (`tools/maker_mark.py`) on a dedicated clean vertical plinth/pedestal bay, applied before manifold & collision audits | Tactile, unobstructed brand signature that never disturbs `Z = 0` bed adhesion or sculptural facades |
| **CAD Verification Gate** | `nm = 0`, `bd = 0`, `floating_islands = 0`, and `0.000000 mm³` EXACT Boolean collision check across every mating interface | Guarantees zero-support slicing and crisp dry-fit assembly across every monument |

---

## Shared Guides
- **[BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/BAMBU_A1_PRINT_SETTINGS_AND_QUIRKS.md)** — Bambu Lab A1 bed-slinger quirks, cooling fan ramp, `Arachne` + `Inner/Outer` rules, and plate preset checklist.
- **[FINISHING_AND_HARDWARE_GUIDE.md](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/FINISHING_AND_HARDWARE_GUIDE.md)** — Beginner Matte/Regular PLA sandstone wash + dry-brush workflow, Bangalore filament/hardware BOM, and `0.40 mm` vs `0.20 mm` cost/time breakdown.

---

## Monument Catalog

- **[`ratha_lamp/`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/PROJECT_LOG.md)** — *Monument #01: Hampi Vitthala Temple Stone Chariot* (`Iter 1.4`) — Modular `124 mm` Stone Chariot (`236 mm` full lamp w/ shade) with `288 × 96` polar-sculpted lotus wheels, 16 freestanding Vijayanagara pillars, Look-B *Garbhagriha* bleeding glow, full positive tier lugs + `Tower_Lug_Pin`s, and two standalone 4-plate `.3mf` editions:
  - **V1 Standard**: [ratha_test_130mm_a1_plates.3mf](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_a1_plates.3mf)
  - **V2 Hampi Front Elephants Edition**: [ratha_test_130mm_elephants_a1_plates.3mf](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_elephants_a1_plates.3mf)
