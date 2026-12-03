# VanaShila — Bambu Lab A1 Print Profile, Fuzzy Skin Setup & BOM

This guide documents the **exact Bambu Studio settings** (including manual **Fuzzy Skin** setup since Bambu Studio may override or ignore imported `.3mf` fuzzy-skin tags depending on your active system preset), **watertight tray settings**, **hardware BOM**, and **assembly checklist** for the Compact Shelf Edition (`~162 × 153 mm` outer jagged basalt slab footprint; `143 × 133 mm` inner water basin).

---

## 1. Bambu Lab A1 Print Profile (Zero AMS, Zero Supports)

- **Printer:** Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, Textured PEI Plate)
- **Global Base Preset:** `0.20mm Standard @BBL A1` (or `0.16mm Optimal` on Plate 3 if you want extra-crisp carved arch detail)
- **Supports:** **OFF (`0%`)** across every plate and every part — all overhangs are engineered `≤ 45°`.
- **Brim:** **OFF (`no_brim`)** across all plates (every pillar and arch has a wide flat bed contact footprint).

### Plate-by-Plate Slicer Matrix & Manual Fuzzy Skin Checklist

> [!IMPORTANT]
> **Manual Fuzzy Skin Verification in Bambu Studio:**
> When you open `*_a1_plates.3mf` in Bambu Studio, switch the left sidebar from **Global** to **Objects** and verify the **Others → Special Mode → Fuzzy skin** setting on **Plate 2** and **Plate 3** before slicing. Bambu Studio sometimes resets per-object `fuzzy_skin` metadata when switching printer/process presets.

| Plate | Recommended Matte Filament | Objects on Plate | Walls / Infill | **Fuzzy Skin (Set Manually in Bambu Studio → Objects → Others)** | Special Notes |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **Plate 1** | **Matte Charcoal / Basalt PETG or PLA** (`#2B2E33`) | `Suiban_Slate_Tray`, `Moss_Basket_Left`, `Moss_Basket_Right`, `Moss_Basket_Rear` | **Tray:** `6` wall loops (`2.52 mm`), `6` bottom layers, `20%` Gyroid<br>**Baskets:** `3` walls | **OFF (`None`) on ALL Plate 1 parts!** *(The tray's fractured slate texture is sculpted directly into the 3D mesh so the interior basin and locator lugs stay 100% smooth and watertight.)* | Enable **Top Surface Ironing (`All top surfaces` or `Topmost surface`)** on `Suiban_Slate_Tray` and optionally bump flow ratio by `+2%` (e.g. `0.98 → 1.00`) for a guaranteed leak-proof basin. |
| **Plate 2** | **Aged Terracotta / Matte Brick Red PLA** (`#9C523E`) | `Laterite_Terrace_Base`, `Arch_Brick_Crest` | `3` wall loops (`1.26 mm`), `15%` Gyroid, `55 mm/s` outer wall | **ON — Set on Plate 2 objects:**<br>• **Fuzzy skin:** `Contour` *(outer walls only — keeps top ledges smooth/readable)*<br>• **Fuzzy skin point distance:** `0.35 mm`<br>• **Fuzzy skin thickness:** `0.12 mm`<br>• **Fuzzy skin on first layer:** `OFF` (`unchecked`) | If `Laterite_Terrace_Base` sockets feel tight with Fuzzy Skin enabled, keep `thickness ≤ 0.12 mm` (all mating sockets have `0.22–0.25 mm` built-in radial clearance specifically to absorb `0.12 mm` Fuzzy Skin!). |
| **Plate 3** | **Weathered Buff Granite / Matte Bone-Sandstone PLA** (`#D4C6AF`) | `Vijay_Gateway_Arch`, `Pushkarini_Stair_Insert`, `Pillar_Left_Broken`, `Pillar_Right_Broken`, `Fallen_Column_Drum` | `3` wall loops (`1.26 mm`), `15%` Gyroid, `50 mm/s` outer wall *(optional `0.16 mm` layer height for extra-sharp arch carvings)* | **ON — Set on Plate 3 objects:**<br>• **Fuzzy skin:** `Contour`<br>• **Fuzzy skin point distance:** `0.35 mm`<br>• **Fuzzy skin thickness:** `0.10–0.12 mm`<br>• **Fuzzy skin on first layer:** `OFF` (`unchecked`) | **Arch Tip:** `Vijay_Gateway_Arch` prints **back-down** on the bed so its carved front relief faces straight UP with crisp overhangs; keep Fuzzy Skin thickness at **`0.10 mm`** on the arch so fine cusped lobes & spandrel lotus medallions stay razor-sharp! |

### Watertight Tray Verification Tip (Recommended Before Desk Use)
- **PETG** (e.g., Matte Charcoal PETG) seals layer lines more naturally than matte PLA, though **Matte PLA with `6` walls + `6` bottom layers + `220 °C` nozzle + `100%` bottom flow** is also reliably watertight on a Bambu A1.
- Always run a **24-hour paper-towel test** on the first print: fill the tray with water to the `MAX` step line and sit it on a dry paper towel overnight. If any micro-seep occurs in matte PLA, brush one thin coat of **clear matte acrylic sealer / food-safe polyurethane / melted beeswax** inside the dry water basin only.

---

## 2. Bill of Materials (Per Compact Shelf Unit)

### 3D-Printed Parts (~210–235 g Total Filament; 454.89 cm³ Solid CAD Volume)
- **Plate 1 — Charcoal / Basalt PETG or PLA (`149.09 cm³` solid):** `~105–115 g` (Watertight `6`-wall Jagged Split-Basalt *Suiban* Tray + `3×` Snap-In Capillary Moss Baskets)
- **Plate 2 — Aged Terracotta / Laterite Matte PLA (`206.97 cm³` solid):** `~68–78 g` (Weathered & Crumbled Masonry Terrace Plinth + Cascading Broken Brick Crest @ `3` walls, `15%` Gyroid)
- **Plate 3 — Buff Granite / Warm Sandstone Matte PLA (`98.83 cm³` solid):** `~38–46 g` (Cusped Gateway Arch w/ Twin Carved *Nandi* Bulls + Worn *Pushkarini* Stairs + `2×` Carved Broken Pillars + Fluted Fallen Drum)

### Off-the-Shelf Non-Plastic Hardware (~₹15–₹25 / unit)
| Qty | Component | Exact Spec | Purpose | Est. Cost |
| :---: | :--- | :--- | :--- | ---: |
| **5×** | **Braided Cotton Plant Wick Cord** | `Ø4.0–4.5 mm` diameter, `~120 mm` length each (100% unbleached cotton — **never polyester/nylon!**) | Passive capillary water risers from *Suiban* floor into Left (`2×`), Right (`2×`), and Rear (`1×`) planting baskets | ~₹10 |
| **4×** | **Silicone Bumper Feet** | `Ø10.0 × 2.0 mm` self-adhesive matte black pads | Snap into the `4× Ø10.4 × 0.40 mm` underside tray recesses (leaving `2.20 mm` solid watertight floor above each pocket); protects wooden desks & raises the Maker's Mark cleanly | ~₹5 |
| **1×** *(opt.)* | **Instant Ruin Seed Sachet** | `5 g` Chia (*Salvia hispanica*) or Indian *Sabja* seeds in mini kraft pouch | Dry-shippable retail starter kit (sprouts in 3–5 days; see [BOTANICAL_GUIDE.md](file:///usr/local/google/home/aashvij/playground/3d/projects/vanashila/BOTANICAL_GUIDE.md)) | ~₹5 |
| **1×** *(opt.)* | **Compressed Sphagnum Moss Puck** | `5–8 g` dried NZ/Chilean sphagnum + pinch of fine charcoal/lava grit | Lines the 3 capillary baskets for live moss / Baby's Tears / Creeping Fig / ferns | ~₹15 |

---

## 3. Step-by-Step Assembly & First Fill (Tool-Free, Zero Glue)

1. **Apply Silicone Feet:** Stick `4× Ø10 mm` black silicone bumpers into the four recessed corner pockets on the underside of `Suiban_Slate_Tray` (framing the debossed underside Maker's Mark).
2. **Pre-Soak Cotton Wicks:** Soak all 5 braided cotton cords in warm water for 2 minutes and gently squeeze out air bubbles (wet cotton primes capillary action instantly; dry new cotton resists water at first).
3. **Thread Wicks Through `Laterite_Terrace_Base`:**
   - Feed 1 wick up through each of the `5× Ø5.6 mm` vertical riser shafts (`2×` Left terrace, `2×` Right terrace, `1×` Rear portal fern trench).
   - Leave `~30 mm` tail coiled flat inside the `40°`-gabled underside intake channels (so it sits cleanly on the tray floor), and pull `~45 mm` up into each planting bay.
4. **Drop In Capillary Moss Baskets:** Thread the top wick ends through the bottom wick slots of the `3×` dark perforated baskets (`Left`, `Right`, `Rear`), coil the wick across the basket floor, and press each basket flush into its planting bay.
5. **Key In the Buff Granite & Brick-Crest Stonework (Dry Press-Fit):**
   - Press `Pushkarini_Stair_Insert` down into the central/left stepped stairwell seat on `Laterite_Terrace_Base`.
   - Key `Arch_Brick_Crest` (Terracotta) onto the top tenon of `Vijay_Gateway_Arch` (Buff Granite), then slide the gateway arch firmly down into the rear masonry mortise slot on `Laterite_Terrace_Base`.
   - Seat `Pillar_Left_Broken`, `Pillar_Right_Broken`, and `Fallen_Column_Drum` onto their tapered locating pegs.
6. **Seat Into the *Suiban* Tray & Fill:** Lower the complete ruin onto the keyed floor lugs inside `Suiban_Slate_Tray`. Pour filtered/RO water gently along the front moat up to the carved **`MAX` step line** (`~130 mL`), wait 10 minutes for the wicks to moisten the baskets, then apply soaked Chia/Sabja gel or tuck in live moss/ferns!
