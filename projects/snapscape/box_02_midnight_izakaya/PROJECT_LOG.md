# Project: Snapscape — Box 02: Midnight Izakaya Alley

## 1. Goal & Requirements
- **Purpose**: Boutique evening collector edition of the **Snapscape** modular magnetic micro-world line — 4 architectural Tokyo alleyway miniatures (`~3.5–6.5 cm`) matching the craftsmanship of the Midnight Izakaya lookbook with **2 genuinely glowing warm-white lights** powered by a **unified zero-solder `CR1632 + 5 mm` Warm-White LED full-leg-isolation Window-Blade linear slide switch** (1 battery SKU for the entire box, zero helical cams, zero wire origami, zero soldering, switches 100% hidden from front/3/4 views).
- **Target Printer**: Bambu Lab A1 (`0.4 mm` nozzle, `0.42 mm` line width, `0.20 mm` layer height, Textured PEI plate, **100% support-free across all 5 plates**)
- **Target Material**: Matte + Warm Translucent PLA (`~70 g` PLA total across 5 plates, `90.6 cm³` solid volume; Blue & Warm Ivory spools shared directly with Box 01!)
- **Maker's Mark (`tools/maker_mark.py`)**: `subtractive` deboss (`0.40 mm` deep) centered on the flat `Z = 0` Charcoal rear mounting face of all 4 hero assemblies (applied *before* OpenCASCADE collision checks):
  - `roof_eave_back`: `14.0 mm` wide centered at `(0, 14.6)` between the 2 magnets
  - `noren_door_back`: `14.0 mm` wide centered at `(0, 0)` between the 2 vertical magnets
  - `shoji_frame_back`: `15.0 mm` wide centered at `(0, 0)` between the 2 horizontal magnets
  - `vending_back_charcoal`: `14.0 mm` wide centered at `(0, -3.5)` in the solid middle band

---

## 2. Exact Box 02 v2.1 Measurement Chart *(Mounted Orientation: Width × Height × Depth off Wall)*

| Item | Width (`X`) | Height (`Y`) | Depth (`Z`) | Key Fit & Hardware Specs | Est. PLA |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **Concave *Kawara* Roof Eave + Equatorial-Split *Nagachochin*** *(Charcoal + Hinoki + Vermilion + Ivory)* | **64.0 mm** *(Lantern `Ø20.0`)* | **56.5 mm** *(Eave `21.5` + Lantern `32.7`)* | **35.4 mm** *(Hook @ `23.4 mm`)* | 5 stepped rows × 8 scalloped *kawara* tiles + 3-tier *mune* ridge + hollow triangular Hinoki corbels · symmetric 16-rib elongated *nagachochin* w/ matching petite `Ø10.9 × 2.0 mm` top/bottom caps, 100% flush crimson center band, translucent Ivory core, `CR1632` + rear-exit straight slide switch (`100%` invisible from front) · `±15°` swing clear (ON & OFF) · `2× 8×3 mm` magnets | ~16 g |
| **Fine Hinoki *Koushi* Doorway + Draped *Noren*** *(Hinoki + Charcoal + Indigo)* | **45.8 mm** *(Lintel)* | **64.2 mm** | **14.6 mm** *(w/ *chichi* loops)* | Stepped casing + projecting lintel/sill · 9 ultra-fine `1.26 mm` *koushi* slats over pitch-dark `0.60 mm` Charcoal shadow liner · separate round `Ø2.6 mm` Hinoki pole gleaming through 6 open Indigo *chichi* loops · sculpted billowing 3-panel *Noren* (`2.3 mm` note gap) · `2× 8×3 mm` magnets | ~15 g |
| **Double-Grid *Kumiko* *Shoji* Mini Photo Frame** *(Hinoki + Charcoal + Ivory)* | **52.0 mm** | **62.0 mm** | **8.4 mm** | Authentic `1.26 mm` Kyoto double-grid *kumiko* lattice with **100% open glowing translucent corners** (hidden outer-rim snap, zero corner pins!) · matches Box 01 **`35 × 45 mm`** rectangular photo standard (`30 × 40 mm` window) · `2× 8×3 mm` magnets | ~12 g |
| **Boutique Retro Japanese Street Vending Machine** *(Ivory + Vermilion + Charcoal + Hinoki + Indigo)* | **38.0 mm** | **58.0 mm** | **21.0 mm** | Seamless sharp-corner two-tone split · deep `5.65 mm` backlit showcase w/ **3 multi-color shelves holding 15 true-3D sculpted cans & necked bottles** · dark Charcoal LCD bill-validator, coin dial & pickup flap · dual-zone lower tea/note cubby · `CR1632` + flush-hidden full-leg rear-right switch · `2× 8×3 mm` magnets | ~22 g |
| **7-Min Unified `CR1632` LED Switch Test Kit** *(Print-Prep Only)* | **22.0 mm** | **19.0 mm** | **15.0 mm** | Standalone `CR1632` + `5 mm` LED full-leg-isolation window-blade test jig + alignment cap + test blade + universal **`11.0 mm`** leg snip-gauge notch | ~4 g |

---

## 3. Bambu A1 5-Plate Map & Hardware BOM *(33 Watertight Parts · 5 Staple Spools · 0 Supports)*

| Plate | Filament | Parts Included | Slicer Profile |
| :---: | :--- | :--- | :--- |
| **Plate 1** | Matte Charcoal Slate (`#2C3038`) | `Roof_Eave_Tiles`, `Roof_Eave_Back`, `Noren_Door_Back`, `Noren_Shadow_Liner`, `Shoji_Frame_Back`, `Vending_Back_Charcoal`, `Vending_UI_Upper`, `Vending_Coin_Dial`, `Vending_Chute_Flap`, `3× Switch_Blades` | 0 supports · fine detail (`38 mm/s` outer) on tiles & UI |
| **Plate 2** | Matte Hinoki Wood (`#C99A63`) | `Shoji_Frame_Front`, `Noren_Door_Front`, `Noren_Rod_Hinoki`, `Roof_Corbel_Hinoki`, `Vending_Shelf_Top` *(5× amber/gold 3D bottles)* | 0 supports · fine detail (`38 mm/s` outer) |
| **Plate 3** | Matte Vermilion Red (`#C63C2C`) | `Vending_Lower_Red`, `Chochin_Red_Band` *(flush C-split)*, `Chochin_Top_Cap`, `Chochin_Bot_Cap`, `Vending_Shelf_Mid` *(5× crimson 3D cans/bottles)* | 0 supports · fine detail on caps, band & drinks |
| **Plate 4** | Warm Ivory Translucent (`#F6EFE2`) | `Chochin_Lower_Shell`, `Chochin_Upper_Shell`, `Chochin_Ivory_Core`, `Chochin_LED_Bridge`, `Shoji_Diffuser_Liner`, `Vending_Upper_Ivory`, `Vending_Diffuser_Plate`, `LED_Switch_Test_Jig`, `LED_Switch_Test_Cap` | 0 supports · `2` walls (`0.84 mm`) on glowing diffusers |
| **Plate 5** | Deep Indigo / Cobalt Blue (`#24355B`) | `Noren_Curtain_Indigo` *(draped folds + 6 chichi loops)*, `Vending_Shelf_Bot` *(5× indigo 3D soda bottles)* *(reuses Box 01 Cobalt spool!)* | 0 supports · fine detail (`38 mm/s` outer) |

### Hardware BOM (Per Box 02 Kit — Single Battery SKU, Zero Soldering, Zero Silicone Dots, Zero Print Pauses!)
- **`8×` `8.0 × 3.0 mm` N52 Neodymium Disc Magnets** (`2` per hero assembly behind `0.40 mm` integral rear PLA skin — exact same standard as Box 01).
- **`2×` `CR1632` (`3.0 V` Lithium) Coin Cells** (`Ø16.0 × 3.2 mm`, ~`25 hr` continuous / `50–100` evenings of mood glow; exact same `3.2 mm` clothespin thickness as `CR2032`, 1 SKU for both lights!).
- **`2×` `5 mm` Warm-White Diffused LEDs** (`3.0 V`, `2.54 mm` pitch).

### Universal `11.0 mm` Zero-Solder LED Assembly Guide (Full-Leg-Isolation Window-Blade Switch)
1. **Snip ALL LED legs cleanly to `11.0 mm`** using the built-in `11.0 mm` groove on `LED_Switch_Test_Jig` (works identically for the Test Jig, *Nagachochin*, AND *Vending Machine*!). Keep both leads completely straight.
2. **Drop `CR1632` into the vertical cradle** (match `+` side to the longer LED anode leg).
3. **Slide the `0.60 mm` Window-Blade Slider** into its slot (`PUSH FLUSH IN = ON`, `PULL OUT 5.0 mm = OFF`).
4. **Drop the straight `5 mm` LED** straight down straddling both faces of the `CR1632` (`2.54 mm` pitch clamps the `3.2 mm` coin with ~`1.1 N` natural spring contact).
5. **Close the *Chochin*:** Slide `Chochin_Lower_Shell`, flush `Chochin_Red_Band`, and `Chochin_Upper_Shell` onto `Chochin_Ivory_Core`'s equatorial wings and snap on the petite matching top & bottom crimson caps! To swap the battery later, simply pull the halves apart at the equator.

---

## 4. Current Status
- **Current Phase**: **v2.1 Authentic Equatorial-Split *Nagachochin* Complete** — **139/139 OpenCASCADE collision & kinematic checks = `0.0000 mm³`**, 33/33 watertight STLs verified, 5-plate `.3mf` verified, visually audited against `07_izakaya_alley` concept art! Ready for first physical test print (start with the 7-minute `CR1632` `LED_Switch_Test_Jig` + `Cap` + `Blade`!).
- **Active Files**:
  - Step-by-Step Build & Lighting Setup Guide: [`ASSEMBLY_GUIDE.md`](ASSEMBLY_GUIDE.md)
  - Shared Hardware & `CR1632` Switch Primitives: [`../shared/snapscape_hardware.py`](../shared/snapscape_hardware.py)
  - Parametric Generator: [`build_box02.py`](build_box02.py)
  - Slicer Deliverable (Tracked in Git): [`box_02_midnight_izakaya_a1_plates.3mf`](box_02_midnight_izakaya_a1_plates.3mf) (`1.74 MiB`, 5 plates, 33 unique watertight meshes, `min gap = 8.1 mm`)
  - Previews (Local): `previews/box02_dusk_hero.png`, `previews/diagnostic_views.png`, `previews/a1_3mf_plates_sheet.png`

---

## 5. Iteration Log & Learnings

### Iteration 2.2 - 2026-12-03 *(Switch Grip Ergonomic Polish)*
- **Vending Machine Tactile Thumb-Catch (`vending_switch_blade.stl`):** Extended the rear-right grip tab `+1.4 mm` proud (`X = +20.4 mm`, `10.6 × 2.3 mm` ribbed tab inside an expanded `3.10 mm` clearance slot) — remains **100% invisible** from front/3/4 angles while allowing effortless one-thumb ON/OFF toggling on the fridge without fingernails.
- **Chochin Ergonomic Rear Pinch-Paddle (`chochin_switch_blade.stl`):** Upgraded the tiny `1.5 mm` rear stub into a **ribbed `3.2 × 5.0 × 2.4 mm` pinch paddle** positioned cleanly behind the crimson equatorial band (evaluated & rejected vertical bottom-tassel coin-elevator sliding so cut LED wire tips never catch head-on against a flat battery rim; preserves 100% perpendicular smooth-side glide, `> 4.9 mm` clear of fridge wall when OFF, `> 5.7 mm` clear at `±15°` swing, and 100% hidden from front/3/4 views).
- **Verification:** **139 / 139 OpenCASCADE checks = `0.0000 mm³`**, 33/33 watertight STLs, `box_02_midnight_izakaya_a1_plates.3mf` verified (`1.74 MiB`, `min gap = 8.1 mm`).

### Iteration 2.1 - 2026-12-03 *(Authentic Equatorial-Split `CR1632` *Nagachochin* Redesign)*
- **Why Redesigned**: User loved the v2 Vending Machine, *Shoji* Photo Frame, and *Noren* Doorway, but rightly flagged the v2 *Chochin* as inauthentic — loading a `Ø20 mm` `CR2032` up through the bottom neck had forced a bulky `Ø22.2 × 5.2 mm` base puck, pear-shaped lower belly, bulging center ring, and oversized `Ø26.5 × 42.2 mm` footprint.
- **v2.1 Breakthroughs**:
  - **Equatorial Split Hidden at the Crimson Band (`CR1632`, `Ø16.0 × 3.2 mm`)**: Split the lantern symmetrically into `Chochin_Lower_Shell` and `Chochin_Upper_Shell` (each printing flat on its equator at `≤ 33.8°` max slope — 100% support-free!), unlocking a true **`Ø20.0 × 32.7 mm` (`1.64:1`) symmetric elongated *nagachochin*** silhouette with **matching petite `Ø10.9 × 2.0 mm` top & bottom crimson caps** (`~44%` of doorway width — exact match to concept art!).
  - **100% Flush Silk-Painted Vermilion Center Band**: Aligned `Chochin_Red_Band` flush (`Ø19.9 mm` w/ `0.24 mm` valley bevels) to eliminate the rubber-tire flange bulge, with a clean `1.05 mm` rear C-slit facing the fridge wall for the invisible straight rear-exit window-blade switch.
  - **Translucent Warm Ivory Internal Skeleton Core**: Moved the coin cradle from opaque Vermilion to translucent Warm Ivory (`Chochin_Ivory_Core`, Plate 4) contoured `0.30 mm` inside the analytic shell envelope so both upper and lower halves glow evenly warm gold without dark internal shadows.
  - **Tighter Eave Hang & Unified Box 02 Battery SKU**: Compacted the left Hinoki hook (`X = -23.5, Z = 23.4 mm`) and miniature top bail so the lantern nestles closely beneath the wooden fascia, and unified the Vending Machine & 7-minute Test Jig onto **`CR1632`** (`11.0 mm` trim gauge) — eliminating the lower Vending Machine rear cradle cutout while keeping Box 02 a clean 1-battery-SKU kit!
- **Verification**: **139 / 139 OpenCASCADE Boolean & kinematic checks = `0.0000 mm³`**; **33/33 STLs** watertight manifold; `box_02_midnight_izakaya_a1_plates.3mf` verified (`1.74 MiB`, 5 plates, `min gap = 8.1 mm`, `~70 g` PLA total, 0 fake `.gcode`).

### Iteration 2.0 - 2026-12-03 *(Complete Boutique Architectural Overhaul)*
- Overhauled all 4 hero pieces from blocky v1 prototypes: 5×8 concave-sori scalloped *kawara* roof + hollow triangular Hinoki corbels, 9-slat Hinoki *koushi* doorway w/ pitch-dark Charcoal shadow liner + separate round wooden pole + billowing 3-panel Indigo *Noren*, double-grid `1.26 mm` *kumiko* *Shoji* frame w/ 100% open corners, and seamless two-tone retro Vending Machine w/ 15 true-3D multi-color bottles & dark Charcoal UI trim (`119/119` checks = `0.0000 mm³`).

### Iteration 1.0–1.1 - 2026-12-03 *(Initial Prototype)*
- Established zero-solder straight-leg coin-straddle + perpendicular `0.60 mm` Window-Blade linear slide switch architecture (replacing `projects/lamps/micro_light_puck`'s finicky twist-cam), superseded by Iteration 2.0/2.1.
