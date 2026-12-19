# Venera — Bambu Lab A1 Print Settings, Filament Quirks & Quality Playbook

> Shared reference for the **Venera** architectural monument lighting & decor line, capturing the **Venera Lean Quality-First Print Standard**, Bambu Lab A1 bed-slinger quirks, overnight plate-combining rules, and Matte PLA filament behavior.
>
> For monument-specific plate tables and overnight batch recipes, see each product's `PRINT_SETTINGS.md`:
> - **Monument #01 — Ratha Lamp**: [`ratha_lamp/PRINT_SETTINGS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/ratha_lamp/PRINT_SETTINGS.md)
> - **Monument #02 — Kyoto 5-Tier Pagoda**: [`kyoto_pagoda_lamp/PRINT_SETTINGS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/kyoto_pagoda_lamp/PRINT_SETTINGS.md)

---

## 1. The Venera Lean Quality-First Print Standard (Zero Wasted Time or Filament)

Every setting in a Venera `.3mf` must earn its keep. Never apply `30%` infill, `0.08–0.12 mm` layers, top ironing, or `40–45 mm/s` global speed caps to geometry that won't visibly benefit from them:

| Geometry Class | Target Layer Height (`0.40 mm` Nozzle) | Walls & Infill | Outer Wall Speed | Rationale |
| :--- | :---: | :---: | :---: | :--- |
| **Diffusers, Shades & Smooth Vertical Cylinders** | **`0.24 mm` Draft** | `3` walls (`1.26 mm` solid) · **`0%` infill** | **`120 mm/s`** | Pure vertical walls; `0.24 mm` cuts time ~60% and adds a crisp *Washi*/linen horizontal grain when backlit |
| **Plinths & Boxy Ashlar Stone Pedestals** | **`0.20 mm` Standard** | `3` walls · **`5–10%` Gyroid** | **`120 mm/s`** | Real heft comes from steel ballast wells, not `30%` plastic; ironing OFF on covered top decks; `3` walls block inner LED bleed through Maker's Mark & mortar grooves |
| **Vertical Carved Architecture (Colonnades, *Shoji* Stories, Bookends)** | **`0.16 mm` Optimal** | `3` walls · `Arachne` · **`10%` Gyroid** | **`100 mm/s`** | Vertical columns, square frames & `45°` teeth look identical to `0.12 mm` while running ~30–40% faster |
| **Shallow Curved Reliefs, Flat Medallions, Tiny Bells & `50–59°` Zero-Support Overhangs** | **`0.08 mm` Extra Fine** *(or `0.12 mm` for faster runs)* | `3` walls · `Arachne` · **`10%` Gyroid** · `5/7` shells | **`100 mm/s`** *(with **`30/25 mm/s` overhang slowdown**)* | Fine Z layers are spent *only* where shallow slopes, micro-reliefs, or `57–59°` overhangs physically require them; `10%` Gyroid keeps upper parts light (lower CG!) |
| **Tiny Load-Bearing Shear Pins** (`<2 g` total) | Match host plate (`0.16–0.20 mm`) | `4` walls · `100%` solid | `80 mm/s` | Negligible filament (`<1.5 g`) for unbreakable shear strength |

### Overnight Plate-Combining Rules (Single-Extruder Bambu A1, Zero AMS)
- **DO combine** same-filament plates that share the same (or adjacent) layer height when bed space allows (e.g., adding `Sorin_Spire` alongside `Lamp_Neck` on Pagoda Plate 2; combining Pagoda Plate 1 + Plate 3 for monochrome/paintable builds; batching `2–4×` copies of small parts; or pairing Warm Ivory diffusers across multiple Venera monuments).
- **DO NOT combine** `0.08 mm` hero plates with `0.20–0.24 mm` blocky/diffuser parts — Bambu Studio slices an entire plate at ONE layer height, causing a `2.5–3×` time penalty across the whole bed.
- **Always use `Print Sequence = By Layer`** (not `By Object`) on crowded overnight plates containing parts taller than `~28 mm` so the A1 gantry cannot collide with completed parts.

---

## 2. High-Impact Slicer Quirks & Settings That Elevate Print Quality

### A. Overhangs & First-Layer Curling (Learned From `Kapota` & Upright *Sori* Roofs!)
- **The Bambu A1 Hot-Bed + Fan-Off Trap:** By default, Bambu Studio's PLA filament profile sets **`No cooling for the first: 3 layers`** over a **`65°C` Textured PEI plate**. Any flared overhang starting near Layer 1 stays rubbery and curls upward—ruining the first ~10 layers before recovering higher up.
- **Two-Layer Fix (CAD + Slicer):**
  1. **CAD:** Every flared cornice or upright *Sori* roof begins with a vertical `0.0°` bed collar before flaring cleanly.
  2. **Slicer (`Filament Settings → Cooling`):** Change **`No cooling for the first`** from `3` → **`1` layer** (Layer 1 stays hot & sticky on PEI; full part cooling turns ON immediately at Layer 2!).
- **Wall Printing Order (`Quality → Wall printing order`):** Use **`Inner/Outer`** on overhanging architecture (Ratha Plate 3, Pagoda Plate 2). Printing the inner wall first builds a rigid anchor shelf before laying down each overhanging outer perimeter. *(Avoid `Outer/Inner` on overhanging architecture!)*
- **Slow Down for Overhangs (`Speed`):** Keep **`Slow down for overhangs`** checked (`ON`, `30 mm/s` / `25 mm/s`) so straight walls print fast at **`100–120 mm/s`** while *only* overhanging ledges and bridges slow down for cooling!

### B. Why `Wall Generator = Arachne` Is Mandatory on Carved Plates
- Classic wall generator drops or gaps thin micro-features smaller than `2 × 0.42 = 0.84 mm`.
- **`Arachne`** dynamically narrows/widens extrusion lines down to ~`0.30 mm` on a `0.40 mm` nozzle, keeping **48 outer wheel pearls**, **braided floral vine scrolls**, **multi-pane *Kumiko* bars**, and the **`cartouche` Maker's Mark** crisp with zero missing toolpaths.
- **Bambu Studio Quirk:** Switching the top-left Process preset (`0.20mm Standard` ↔ `0.16mm Optimal` ↔ `0.08mm Extra Fine`) applies **globally** and can reset per-object overrides! Always slice & send one layer-height group at a time, and confirm `Support = OFF` and `Arachne` before clicking Print.

### C. Fast Uniform Outer Walls (`100–120 mm/s`) Instead of Global `45 mm/s` Caps
- Matte PLA stays dead-matte and free of ringing on the Bambu A1 up to **`100–120 mm/s` outer wall** (unlike glossy PLA at `200 mm/s` where wild acceleration changes create sheen bands).
- Letting upright walls run at `100–120 mm/s` while relying on **`Slow down for overhangs`** (`25–30 mm/s`) cuts total print time by **~40–50%** with zero visible quality loss. *(If printing glossy silk/regular PLA on a hero face, drop outer wall to `70–80 mm/s`.)*

### D. Why Fuzzy Skin MUST Stay OFF on Venera Monuments
- Venera monuments feature `0.8–1.3 mm` architectural carvings (lotus petals, *Kawara* tiles, *Kumiko* grilles, Maker's Mark). Even `0.10 mm` Fuzzy Skin blurs these edges and tightens mating lug clearances. Leave **Fuzzy Skin OFF** and use the 15-minute burnt-umber wash + dry-brush in [`FINISHING_AND_HARDWARE_GUIDE.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/venera/FINISHING_AND_HARDWARE_GUIDE.md) for authentic carved-mineral texture!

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
