# Venera — Bambu Lab A1 Print Settings, Filament Quirks & Quality Playbook

> Shared reference for the **Venera** architectural monument lighting line, capturing every Bambu Lab A1 bed-slinger quirk, filament behavior, and Bambu Studio slicer setting discovered while printing and iterating on **Ratha Lamp** (`0.40 mm` single-nozzle Stage 1 & optional `0.40 / 0.20 mm` Stage 2 Hero). Keep this open alongside Bambu Studio when slicing!

---

## 1. Quick-Reference Plate Strategy (Stage 1 — All `0.40 mm` Nozzle, Zero Swaps!)

Open [`ratha_test_130mm_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_a1_plates.3mf) (or [`ratha_test_130mm_elephants_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/ratha_test_130mm_elephants_a1_plates.3mf)). Grouping the 5 architectural tiers onto Plate 3 (`0.12 mm High Quality`) and isolating the **`4×` flat Lotus Wheels** (plus `2×` Elephants & Steps on V2) onto Plate 4 (`0.08 mm Extra Fine`) gives you near-resin detail in only ~1.5–2.5 hrs without slowing down the large heavy tiers.

| Plate | Objects | Filament | Bambu Studio Preset | Wall Loops & Generator | Infill | Outer Wall Speed | Key Extra Settings |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Plate 1** | `Timber_Plinth_Base` + `4× Wheel_Axle_Pin` | Matte Brown / Walnut / Any PLA | `0.12mm High Quality @BBL A1` | Plinth: `4` · Pins: **`6`** | Plinth: **`30%` Gyroid**<br>Pins: **`100%`** | `55` / `45 mm/s` | **Top Surface Ironing: `Top Surfaces`** (Plinth only); optional `3 mm` brim on tiny pins if PEI isn't freshly washed |
| **Plate 2** | `Linen_Drum_Shade` *(optional)* + `Sanctum_Diffuser_Core` | Warm Ivory / White PLA | `0.16mm Optimal @BBL A1` | **`3`** (`1.26 mm` solid translucent wall) | `100%` *(walls solid)* | **`45 mm/s`** | Seam: **`Aligned`** + **Scarf Joint Seam: `Contour`** (hides backlit seam!); delete `Linen_Drum_Shade` if using a real fabric shade |
| **Plate 3** | `Upapitha`, `Carriage`, `Mandapa`, **Inverted `Kapota`**, `Vimana` | Desert Tan / Sandstone Matte PLA | **`0.12mm High Quality @BBL A1`** | **`3`** + **`Arachne`** | **`30%` Gyroid** *(heavy stone feel)* | **`45 mm/s`** | **Wall order: `Inner/Outer`** · **No cooling first: `1` layer** · Seam: **`Back`** · Supports **OFF** · Fuzzy Skin **OFF** |
| **Plate 4** | **`4× Lotus_Wheel`** *(FLAT face-up!)* | Desert Tan / Sandstone Matte PLA | **`0.08mm Extra Fine @BBL A1`** | **`3`** + **`Arachne`** | **`30%` Gyroid** | **`45 mm/s`** | **`7–8` Top Shell Layers** · Seam: **`Back`** · Supports **OFF** · Fuzzy Skin **OFF** *(~1.5–2 hrs total!)* |

---

## 2. High-Impact Slicer Quirks & Settings That Elevate Print Quality

### A. Overhangs & First-Layer Curling (Learned From `Kapota` Iteration 1.1 → 1.2!)
- **The Bambu A1 Hot-Bed + Fan-Off Trap:** By default, Bambu Studio's PLA filament profile sets **`No cooling for the first: 3 layers`** over a **`65°C` Textured PEI plate**. Any flared overhang starting near Layer 1 stays rubbery and curls upward—ruining the first ~10 layers before recovering higher up.
- **Two-Layer Fix (CAD + Slicer):**
  1. **CAD (`Iteration 1.2`):** `kapota_eaves_cornice.stl` now begins with a **`1.0 mm` strictly vertical `0.0°` collar** (Layers 1–8) before flaring across two crisp Hampi stone terraces at **`39.5°`** and **`42.6°`** (`0.00 mm²` overhang above `45°` across the entire height, Z=0 included!).
  2. **Slicer (`Filament Settings → Cooling`):** Change **`No cooling for the first`** from `3` → **`1` layer** (Layer 1 stays hot & sticky on PEI; full part cooling turns ON immediately at Layer 2!).
- **Wall Printing Order (`Quality → Wall printing order`):** Use **`Inner/Outer`** on Plates 3 & 4 (especially `Kapota` and `Carriage`). Printing the inner wall first builds a rigid anchor shelf before laying down each `40°` overhanging outer perimeter. *(Avoid `Outer/Inner` on overhanging architecture!)*
- **Slow Down for Overhangs (`Speed`):** Keep **`Slow down for overhangs`** checked (`ON`) so flared cornice ledges get extra cooling time without needing supports.

### B. `0.12mm High Quality` vs. `0.12mm Fine` — Always Pick `High Quality`!
- On a Bambu Lab A1, **`0.12mm High Quality`** drops outer-wall accelerations and jerk compared to `0.12mm Fine`. On intricate carved architecture (`16` freestanding pillars, `45°` diamond *kumuda* teeth, recessed frieze bays, and the Side Maker's Mark), that eliminates corner ringing ("ghosting") and keeps sharp architectural shadows razor-clean.

### C. Why `Wall Generator = Arachne` Is Mandatory on Plates 3 & 4
- Classic wall generator drops or gaps thin micro-features smaller than `2 × 0.42 = 0.84 mm`.
- **`Arachne`** dynamically narrows/widens extrusion lines down to ~`0.30 mm` on a `0.40 mm` nozzle, letting the **48 outer wheel pearls**, **braided floral vine scroll**, **reed flutes**, and **Side Maker's Mark cartouche** print crisply with zero missing toolpaths.
- **Bambu Studio Quirk:** Switching the top-left Process preset (`0.12mm High Quality` ↔ `0.08mm Extra Fine`) applies **globally** and can silently reset per-object overrides! Always:
  1. Slice & send **Plate 3** at `0.12mm High Quality` first.
  2. Switch preset to **`0.08mm Extra Fine`**, then check **Quality → `Wall Generator = Arachne`**, **Support → `OFF`**, and **Strength → `30%` Gyroid** before slicing **Plate 4 (the 4 wheels)**.

### D. Constant Outer-Wall Speed (`45 mm/s`) = Zero Gloss/Matte Horizontal Bands
- Bambu's default `200 mm/s` outer wall accelerates on straight sections and slows down around carved doorways/windows—creating ugly horizontal sheen stripes across the facade.
- Locking **`Outer Wall Speed = 45 mm/s`** (while leaving inner walls & infill fast!) adds only ~10–15 minutes per plate and produces a dead-uniform matte mineral finish from base to crown.

### E. Why Fuzzy Skin MUST Stay OFF on Ratha Lamp
- Unlike big organic planters or coarse boulder lamps, Venera monument lamps have `0.9–1.3 mm` architectural carvings (lotus petals, pearl rings, dentils, Maker's Mark). Even `0.10 mm` Fuzzy Skin blurs these edges and tightens mating tolerances. Leave **Fuzzy Skin OFF** and use the 15-minute burnt-umber wash + dry-brush in [`FINISHING_AND_HARDWARE_GUIDE.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/FINISHING_AND_HARDWARE_GUIDE.md) for authentic chiseled granite texture!

---

## 3. Bambu Lab A1 Hardware & Bed-Slinger Quirks

1. **Dish-Soap Wash Beats IPA on Textured PEI:**
   - The A1 slings the bed along Y—any fingerprint oil under `Mandapa_Colonnade` (`16` tall pillars) or the `4` tiny `Wheel_Axle_Pin`s risks a mid-print knockover. Wash the Textured PEI plate with **warm water + 1 drop of Vim/Pril dish soap**, rinse thoroughly, and air/microfiber dry before Plates 3 & 4.
2. **Keep Z-Hop ON (`0.4 mm` Spiral / Auto):**
   - Prevents the nozzle from clipping the tops of the 16 freestanding *Mandapa* pillars during travel moves across Plate 3.
3. **Never Pull Wide Flat Stone Tiers Hot:**
   - Let the PEI plate cool below **`35°C`** before lifting `Timber_Plinth_Base`, `Upapitha_Stone_Pedestal`, and `Kapota_Eaves_Cornice`—pulling them warm can bow the flat bottom face by `0.3–0.5 mm`, creating visible horizontal gaps when stacked!
4. **Seam Placement:**
   - **`Back`** on Plates 3 & 4 hides vertical Z-seams cleanly away from the Front (`-Y`) lotus wheels and the Right (`+X`) Side Maker's Mark.
   - **`Aligned` + Scarf Joint `Contour`** on Plate 2 (`Linen_Drum_Shade` & `Sanctum_Diffuser_Core`) prevents a dark vertical shadow line when backlit by the warm LEDs.

---

## 4. Filament Quirks (Bangalore Climate + Matte PLA + Nozzle Safety)

- **Premium Matte PLA (`Bambu PLA Matte Desert Tan`, `eSUN ePLA-Matte Almond Yellow/Beige`, `Polymaker PolyTerra`, `Numakers Matte`):**
  - *Slightly lower layer adhesion than glossy PLA+:* Print at **`215–220°C`** nozzle / **`65°C`** bed and `45 mm/s` outer wall so thin pillars stay resilient.
  - *Moisture sensitivity in Bangalore humidity:* Matte PLA absorbs ambient moisture faster than regular PLA. If you see fine wispy hairs between the 16 *Mandapa* pillars or tiny surface zits, dry the spool (`50°C` for `4 hours` in a dryer, or on the A1 bed at `55°C` under a poked cardboard filament box).
  - *Finishing cheat code:* Warm *Desert Tan / Beige* Matte PLA lets you skip White Gesso + base painting and go straight to a 15-minute Burnt Umber wash + Cream dry-brush + Water-Based Matte Varnish!
- **Regular Glossy PLA (Great for Testing!):**
  - Strongest layer-to-layer bond and least stringing on thin pillars. Simply stipple 2 thin coats of **White Acrylic Gesso** with a cosmetic foam sponge before painting (zero sanding needed!).
- **Strict `0.20 mm` Nozzle Rule (For Future Stage 2 Hero Prints):**
  - **NEVER** print *Marble PLA* (contains black speck particles) or *Wood-Fill PLA* through a `0.20 mm` nozzle—they will clog immediately. Use only pure unfilled **Matte PLA** or **Regular PLA** on `0.20 mm` nozzles.

---

## 5. Orientation, Luxury Weighting & Assembly Reminders

- **`Kapota_Eaves_Cornice` Prints INVERTED:** Flat narrower roof deck sits on `Z = 0`; scalloped balustrade faces UP while printing. **Flip it `180°` right-side-up** before seating over the *Mandapa* pillars!
- **Luxury Weight Trick (Zero Extra Print Time):** Fill the **3 concealed top-fill ballast wells** inside `Timber_Plinth_Base` with steel M8/M10 nuts, washers, coins, or dry plaster before seating `Upapitha_Stone_Pedestal` (`+80–150 g` low-CG heirloom stone feel!).
- **Keying Clocking:**
  - `Sanctum_Diffuser_Core` outer vertical rib points **BACK (`+Y`)** into the notches of `Carriage`, `Mandapa`, `Kapota`, and `Vimana`.
  - `Wheel_Axle_Pin` (`×4`) sharp peaked ridge points **UP (`+Z`)** when pressing into `Carriage` and `Lotus_Wheel`.
  - `Upapitha_Stone_Pedestal` Maker's Mark cartouche faces **RIGHT (`+X`)**; `Timber_Plinth_Base` wire slot faces **BACK (`+Y`)**.
