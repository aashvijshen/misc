# VanaShila SKU 02 — Colosseum: Production, Filament, Painting, Setup & Shipping Guide

Complete maker-to-customer handbook for **VanaShila SKU 02 — Colosseum (`v3.0`)**: exact Bambu Lab A1 filament pairings, slicer settings, optional 2-minute museum-patina paint wash, zero-tweezer 4-wick customer setup, retail kit BOM, and damage-proof dry-shipping packaging.

---

## 1. Best Filament Colors (Zero-Paint Production vs. Paintable Base)

The single biggest factor separating a *"plastic 3D print"* from a *"₹3,500 museum desk object"* is filament selection. **Avoid glossy PLA, bright pure white, and saturated traffic red** unless you plan to paint every unit.

### Recommended Retail Palette (Zero Painting Required!)

| Plate | Architectural Role | Ideal Finish & Hex | Top Filament Picks (Global & India-Available) | Why It Works |
| :---: | :--- | :--- | :--- | :--- |
| **Plate 1** | Shared Jagged Basalt *Suiban* Tray + `3×` Capillary Baskets | Deep Matte Charcoal / Wet Basalt (`#26292E`) | • **Bambu PLA Matte Charcoal** *(or PETG HF Black/Dark Grey)*<br>• **Polymaker PolyTerra Charcoal Black**<br>• **Numakers Matte Charcoal / Graphite** *(India)* | Dark matte interior absorbs light so still water turns into a **black mirror pool** that doubles the Colosseum's reflection. |
| **Plate 2** | Arena Plinth, Exposed Roman Red-Brick Lower Flanks & Upper Brick Cores | Desaturated Aged Terracotta / Clay Brick (`#924C39`) | • **Bambu PLA Matte Terracotta** *(#B15533 — #1 pick!)*<br>• **Polymaker PolyTerra Terracotta** or **Army Red**<br>• **eSUN ePLA-Matte Brick Red / Almond Terracotta**<br>• **Numakers Matte Terracotta** *(India)* | Reads as sun-baked 2,000-year-old Roman clay (*opus latericium*), never neon tomato/traffic red. |
| **Plate 3** | Outer Colosseum Shell, Inner Arcade & Shattered Front Colonnade | Warm Speckled Roman Travertine / Limestone (`#D6C8B2`) | • **Bambu PLA Marble (White/Beige Marble)** *(top no-paint pick!)*<br>• **Polymaker PolyTerra Marble Limestone / Sandstone**<br>• **Bambu PLA Matte Desert Tan / Bone White / Latte Brown**<br>• **eSUN ePLA-Matte Bone / Sand** | **Micro-speckled Marble/Sandstone PLA** mimics real Roman travertine pores AND disguises FDM layer lines completely out of the printer—zero paint needed! |

> [!TIP]
> **If you already own "too white" PLA or "too red" Traffic Red PLA:** Print with them anyway and use the **2-Minute Artisan Patina Wash** in Section 3 below! In fact, painting matte white PLA with a warm travertine wash gives *even deeper* crevice shading than speckled filament alone.

---

## 2. Bambu Lab A1 Slicer Settings (`colosseum_a1_plates.3mf`)

Open [`colosseum_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/vanashila/sku_02_colosseum/colosseum_a1_plates.3mf) in Bambu Studio (`0.40 mm` nozzle, Textured PEI Plate, **0 Supports**, **Zero AMS**). See the dedicated 1-page **[PRINT_SETTINGS.md](file:///usr/local/google/home/aashvij/playground/3d/projects/vanashila/sku_02_colosseum/PRINT_SETTINGS.md)** for the quick manual **Fuzzy Skin** checklist.

> [!IMPORTANT]
> **Manual Fuzzy Skin Check:** Switch Bambu Studio's left sidebar from **Global → Objects** and verify **Others → Special Mode → Fuzzy skin** before slicing Plates 2 & 3 (Bambu Studio frequently ignores/resets imported `.3mf` per-object fuzzy settings).

| Plate | Layer Height | Objects | Walls / Infill / Speed / Brim | Fuzzy Skin (**Objects → Others**) | Est. Filament |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **Plate 1** | **`0.20 mm Standard`** *(or `0.24 mm` for baskets solo)* | `Suiban_Slate_Tray` *(skip if reusing SKU 01 tray!)*, `Arena_Moss_Basket`, `Gallery_Basket_Left`, `Gallery_Basket_Right` | **Tray:** `6` walls, `6` bottom, `5` top, **`10%` Gyroid** *(verified leak-free)*, **Ironing OFF**, **`150 mm/s`**<br>**Baskets:** `2` walls, `5%` Grid, **`200 mm/s`** | **OFF (`None`) on ALL Plate 1 parts** | ~60 g *(tray)* + ~6 g *(3 baskets)* |
| **Plate 2** | **`0.20 mm Standard`** *(or **`0.24 mm` Draft** w/ `0.20 mm` first layer)* | `Colosseum_Arena_Plinth`, `Brick_Core_Left_Upper`, `Brick_Core_Right_Upper` | **`2` walls**, `3` bottom, `4` top, **`5%` Gyroid**, **`150 mm/s`** plinth / **`120 mm/s`** cores<br>**`4 mm` Outer Brim ON** for both `Brick_Core_*_Upper` (`34.2 mm²` tall base) | **ON:** `Contour`, Point Distance `0.35 mm`, Thickness **`0.12 mm`**, First Layer `OFF` | ~27 g |
| **Plate 3** | **`0.20 mm Standard`** *(drop to `0.16 mm` only if Fuzzy OFF)* | `Colosseum_Outer_Shell`, `Colosseum_Inner_Arcade`, `Shattered_Front_Colonnade` | **`2` walls**, `3` bottom, `4` top, **`8%` Gyroid** (shell/arcade) / **`5%` Gyroid** (front), **`120–140 mm/s`**, **0 Supports** *(max bridge `<= 5.7 mm`)* | **ON:** `Contour`, Point Distance `0.35 mm`, First Layer `OFF`:<br>• `Outer_Shell` & `Inner_Arcade`: **`0.10 mm`** *(keeps pilasters, archivolts & corbels razor-sharp!)*<br>• `Front_Colonnade`: **`0.12 mm`** | ~28 g |

- **Total Filament:** **~115–125 g** full kit (**~58–65 g** as a **"Ruin Refill Pack"** reusing an existing VanaShila *Suiban* tray!).

---

## 3. Artisan 2-Minute Painting & Patina Finishing Guide (100% Plant-Safe)

Want a **boutique ₹3,500–₹4,500 museum finish** (especially if printing in plain white or bright red PLA)? Use matte water-based **acrylic paints** (Fevicryl / Liquitex / Vallejo / Citadel — zero toxic fumes, completely inert once cured).

### Why Painting Doesn't Hurt Your Plants
Because VanaShila grows all moss, creeping fig, and chia **inside the 3 charcoal baskets fed exclusively by braided cotton wicks** (never directly on bare PLA), painting the exterior travertine & brick stonework has **zero negative effect on plant growth**.

### Recipe A — Aging "Too White" PLA into Roman Travertine (Plate 3)
1. **Base Warm Stone Tint *(skip if already Bone/Sand/Marble PLA)*:** Mix **Warm Buff / Unbleached Titanium (`70%`) + Raw Sienna (`20%`) + Touch of Yellow Ochre (`10%`)**, thin `1:1` with water, and brush quickly over all 3 Plate 3 parts. Let dry 15 min.
2. **The Magic Crevice Wash (60 seconds):** Mix **Raw Umber (`60%`) + Burnt Umber (`30%`) + Black (`10%`)** and dilute heavily with water (`1 part paint : 5 parts water` + 1 tiny drop of dish soap so it flows straight into every mortar line, pilaster shadow, archivolt, and velarium corbel!).
3. **Wipe-Back:** Brush the dark wash generously over the entire piece, wait **20 seconds**, then dab/wipe the raised surfaces (columns, cornices, outer wall faces) gently with a **damp lint-free microfiber cloth or sponge**. Dark aging stays locked deep in every carved recess!
4. **Optional Sun-Bleached Dry-Brush (30 seconds):** Dip a dry flat brush into **Warm Ivory / Cream**, wipe 95% off onto paper towel, and lightly flick downward across the top cornices, broken V-breach, and pilaster edges.

### Recipe B — Taming Bright Red PLA into Ancient Roman Brick (Plate 2)
1. **Brick Wash:** Mix **Burnt Sienna (`55%`) + Crimson/Oxide Red (`25%`) + Burnt Umber (`20%`)** thinned `1:2` with water and coat the exposed brick flanks and upper brick cores (this instantly kills traffic-red brightness!).
2. **Ancient Mortar Dusting:** Once dry, rub a tiny amount of diluted **Warm Grey + Raw Umber** wash into the horizontal brick mortar seams and wipe the raised brick faces clean with a damp thumb/cloth.

### Recipe C — Subtle Waterline Moss Patina *(Optional Pro Touch)*
- Lightly stipple a faint wash of **Olive Green + Raw Umber** onto the lowest `8 mm` of the front broken piers and brick flanks right where they emerge from the mirror pool.

### Sealing & Plant-Safety Rules (CRITICAL)
- **Cure 24 hours** before putting painted parts into water.
- **Seal submerged stonework:** Spray **2 light coats of clear matte acrylic varnish** (or brush matte Mod Podge / Rust-Oleum Matte Clear) onto `colosseum_arena_plinth` and `shattered_front_colonnade` (the parts sitting in the water pool) so pigments never leach into the standing water.
- **NEVER paint or seal:**
  - The **inside of `suiban_slate_tray`** (already dark matte & watertight).
  - The **3 dark capillary baskets** or the **cotton wicks**.

---

## 4. Consumer Setup & 4-Wick Assembly Instructions (Zero Glue, Zero Tweezers)

*Everything below can be condensed onto a single folded kraft insert card inside the retail box.*

### What's Inside the Box
- **1×** Jagged Basalt *Suiban* Mirror Tray + **4×** Ø10 mm Black Silicone Desk Feet
- **1×** Roman Brick Arena Plinth + **2×** Upper Attic Brick Cores *(Left / Right)*
- **3×** Roman Travertine Ruin Pieces *(Outer Shell, Inner Arcade, Shattered Front Colonnade)*
- **3×** Removable Charcoal Capillary Baskets *(1 Oval Arena + 2 Curved 2nd-Story Galleries)*
- **4×** Pre-Cut `Ø4.0–4.5 mm` 100% Unbleached Braided Cotton Wicks *(2× 100 mm Arena, 2× 140 mm Elevated Gallery)*
- **1×** Compressed Sphagnum Moss Puck + **1×** Starter Seed Sachet *(5 g Chia / Micro-Clover)*

### 5-Minute Tool-Free Setup
1. **Stick Silicone Feet:** Press the `4×` silicone bumper pads into the four recessed corner circles on the underside of the basalt *Suiban* tray (framing the debossed Maker's Mark).
2. **Pre-Soak All 4 Cotton Wicks (Important!):** Submerge all 4 cotton wicks in a cup of warm water for **2 minutes** and gently squeeze out trapped air bubbles so capillary wicking starts immediately.
3. **Thread the 2 Arena Wicks & 2 Gallery Wicks:**
   - **Plinth:** Push the 2 shorter wicks (`100 mm`) up through the **2 central arena holes (`Ø6.6 mm`)**, leaving `~30 mm` tucked flat inside the underside intake channels.
   - Push the 2 longer wicks (`140 mm`) up through the **2 rear-side gallery holes (`45°` Right & `135°` Left)**, leaving `~30 mm` in the underside channels and `~90 mm` standing up above the plinth.
   - Lower the plinth onto the twin locating lugs inside the *Suiban* tray.
4. **Stack the Colosseum Stonework (Dry Press-Fit, Zero Glue):**
   - Feed the 2 standing gallery wicks straight up through the **flared `Ø9.0 mm` bottom entry funnels** inside `Colosseum_Outer_Shell` (drops straight through with bare fingers!) and seat the shell onto its 3 tapered plinth pegs.
   - Snap `Brick_Core_Left_Upper` and `Brick_Core_Right_Upper` onto the two upper Attic bosses.
   - Seat `Colosseum_Inner_Arcade` onto its 2 inner plinth pegs and `Shattered_Front_Colonnade` onto its 2 front submerged pegs.
5. **Seat the 3 Capillary Baskets & Plant:**
   - Pull the 2 arena wick ends through the bottom holes of `Arena_Moss_Basket`, **fray/fan the wet cotton flat across the basket floor**, and drop it into the sunken oval arena.
   - Pull each gallery wick through the single central hole of `Gallery_Basket_Left` and `Gallery_Basket_Right`, **lay the wick end all the way along the curved basket floor** (so moisture reaches both ends of each gallery wing!), and tuck both baskets behind the inner arcade parapet.
   - **Option 1 — Instant 4-Day Greenery (Included Chia/Micro-Clover):** Line all 3 baskets with dampened sphagnum (or folded damp cotton gauze) pressed firmly onto the fanned cotton wicks, spread pre-soaked Chia gel (`1 tsp seeds : 4 tsp water`, soaked 20 min) **only inside the 3 wicked baskets** (seeds on bare plastic will dry out and won't sprout!), and mist lightly on Days 1–2.
   - **Option 2 — Permanent Living Desk Ruin *(Recommended Upgrade)*:** Pack damp sphagnum + pinch of fine charcoal into all 3 baskets, tuck **Cushion Moss (*Leucobryum*)** or **Baby's Tears (*Soleirolia*)** into the oval arena, and plant small rooted cuttings of **Miniature Creeping Fig (*Ficus pumila 'Quercifolia'*)** or **Trailing Moss** in the two elevated 2nd-story gallery baskets so vines naturally cascade over the inner arcade!
6. **Fill the Reflecting Pool:** Pour **RO / filtered / rainwater** gently into the front moat up to the carved inner **`MAX` step line** (`~125 mL`). Top up once every **7–10 days**. Keep in **bright indirect indoor light** (no harsh direct noon sun, which heats the water and triggers algae).

---

## 5. Retail BOM, Unit Cost & Flat-Pack Shipping Guide

### Per-Unit Cost Estimate (India Small-Batch Production)

| Line Item | Spec / Quantity | Est. Cost (INR) | Est. Cost (USD) |
| :--- | :--- | ---: | ---: |
| 3D-Printed Parts (Full Kit, ~120 g PLA) | Bambu Matte/Marble PLA @ ₹1,400–₹1,800/kg | ₹175–₹220 | $2.15–$2.70 |
| `4×` Braided Cotton Wicks (`Ø4.5 mm`) | `480 mm` total 100% cotton cord | ₹8 | $0.10 |
| `4×` Silicone Bumper Feet (`Ø10 × 2 mm`) | Self-adhesive matte black | ₹5 | $0.06 |
| Compressed Sphagnum Puck + `5 g` Chia Sachet | Kraft mini zip pouches | ₹20 | $0.25 |
| Kraft Gift Box + Die-Cut Dividers + Care Card | `190 × 180 × 105 mm` 3-ply E-flute box | ₹65–₹90 | $0.80–$1.10 |
| Optional Artisan Patina Wash *(2 min labor)* | Acrylic wash + matte clear coat | ₹15 | $0.20 |
| **Total COGS (Full Kit)** | **Target Retail: ₹2,999–₹4,499 ($45–$65)** | **~₹290–₹360** | **~$3.55–$4.40** |
| **Total COGS (Ruin Refill Pack — No Tray)** | **Target Retail: ₹1,999–₹2,699 ($29–$39)** | **~₹190–₹230** | **~$2.30–$2.80** |

### Damage-Proof Dry-Shipping & Flat-Pack Nesting Strategy
Never ship the Colosseum pre-stacked upright—tall freestanding arches can crack if dropped in transit. Because all 10 parts are modular dry-fit, they nest into an ultra-compact, bomb-proof brick inside a **`190 × 180 × 105 mm`** rigid kraft box:

1. **Bottom Layer (Tray Cradle):** Place `Suiban_Slate_Tray` flat at the bottom of the box on a `5 mm` corrugated pad (underside Maker's Mark protected).
2. **Nested Core Inside the Tray Basin:**
   - Wrap `Colosseum_Arena_Plinth` in tissue/honeycomb kraft paper and seat it directly inside the *Suiban* tray basin.
   - Nest the `3×` charcoal baskets (`Arena` + `Left/Right Galleries`), the `4×` cotton wicks, silicone feet strip, sphagnum puck, and Chia seed pouch **right inside the hollow oval arena recess**!
3. **Protected Upper Tray Layer (Cardboard Divider Sheet):**
   - Lay a flat `175 × 165 mm` corrugated divider sheet across the top of the *Suiban* tray rim.
   - Lay `Colosseum_Outer_Shell` **flat on its convex back** (or nested upright in a U-shaped honeycomb paper cradle with `Colosseum_Inner_Arcade` and `Shattered_Front_Colonnade` nested concentrically inside its hollow curve, separated by folded honeycomb kraft sleeves!).
   - Tuck the two tiny `Brick_Core_Left/Right_Upper` pieces into a labeled mini paper envelope taped to the inside of the box lid so customers never accidentally throw them away with packing paper!
4. **Top Presentation:** Lay the illustrated **VanaShila Care & Setup Card** right on top so opening the lid feels intentional, clean, and boutique.

### Pre-Shipment QC Checklist (60 Seconds Per Unit)
- [ ] **24-Hour Watertight Spot Check:** Confirm batch tray settings (`6` walls, `6` bottom, `5` top, `10%` Gyroid) pass overnight dry paper-towel test with zero seepage.
- [ ] **Dry-Fit Pin & Funnel Check:** Confirm `Outer_Shell`, `Inner_Arcade`, `Front_Colonnade`, and `2× Upper Brick Cores` slip smoothly onto their pegs/bosses with Fuzzy Skin enabled, and a `Ø4.5 mm` cotton wick drops straight through both gallery funnels freely.
- [ ] **Clean Bridge Trim:** Inspect the undersides of the Story-2 semicircular arches and Attic square windows; snip any stray filament wisp cleanly with flush cutters.
- [ ] **Underside Marks Crisp:** Confirm both debossed underside Maker's Marks (`Suiban_Slate_Tray` & `Colosseum_Arena_Plinth`) read sharply.
