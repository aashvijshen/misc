# Vanajhoola Woven-Bell Branch Sanctuary, Soma Horizon v2 & BlobGuard-PeelR230 (MCTS Nodes 92 / 94)

![Vanajhoola Studio Showcase (Daylight LED-OFF vs Bedtime Glow LED-ON)](previews/studio_render.png)

> **Diagnostic View (Vanajhoola + Soma Horizon v2 6-Up Sail + Split R=230mm Elastic PEI Wedges):** [`previews/diagnostic_views.png`](previews/diagnostic_views.png)  
> **Primary Generator:** [`build_vanajhoola_suite.py`](build_vanajhoola_suite.py) (`40 spp` + `24 spp` OpenImageDenoise Cycles)  
> **Track-2 Production Automation Suite:** [`blobguard_peel_suite.py`](blobguard_peel_suite.py) (`5/5` self-tests PASS in `0.001 s`)

---

## 1. Product Strategy & 3-Second Emotional / Commodity Hook

- **Daylight Unplugged Beauty (`LED-OFF`):** An organically cantilevered espresso-walnut bonsai branch rises out of a chamfered sage moss & tumbled river-stone courtyard holding a brushed solid brass yoke rod (`Ø6 × 100 mm`) capped by carved espresso acorns and suspending an heirloom diamond-rattan Bone-Ivory bell lantern directly above a sunken `Ø90 × 4 mm` natural cork watch/ring tray (`16–20 g` steel ball counterweight underneath so even bare lightweight pulls stay rock-steady).
- **Warm Ambient Sanctuary (`LED-ON`):** A removable `Ø30 × 18 mm` USB-C rechargeable 2200K warm LED puck hides seamlessly inside a twist-aligned walnut/bronze crown ferrule (`bell_puck_retainer`), bathing the cork jewelry valley and diamond-ribbed shade in soft amber candlelight with **zero exposed wiring or wall cords**.
- **Anti-Commodity Moat (`India Online Audit`):** Amazon.in / Flipkart / Blinkit / Meesho commodities (`₹350–₹900`) are saturated with injection-molded bunny/silicone squish lamps, bentwood triangle rests, and bare ribbed cylinders. No domestic commodity combines sculpted metaball riverstone + floating brass yoke rod + cantilevered vine lighting + sunken cork watch dock on an unmachined drop-in BOM.
- **Note on Standalone SKU vs Companion Bundle Parts (`stl_scanner.py` clarity):** This directory intentionally houses the complete Node 94 production package (`9` STLs). For per-SKU costing, the **6 Vanajhoola Hero STLs (`8` printed parts = `166.2 g` PLA)** are separated clearly below from the **Soma Horizon v2 6-Up Sail (`72.8 g` PLA)** and the **Track-2 R=230mm Split Elastic PEI Wedges (`48.0 g` PLA printed once per printer)**.

---

## 2. Bambu Lab A1 Verification (`dfm_audit.py` + `deep_audit.py` + `28/28` Exact Booleans)

Every STL in [`/usr/local/google/home/aashvij/playground/3d/projects/vanajhoola_branch_lantern/`](.) was built natively in Blender `5.0.1`, passed in-memory manifold & overhang checks, and was audited **post-export on actual `.stl` files** with both `dfm_audit.py` and `deep_audit.py` (all-face opposite-normal BVHTree thickness, `OH45.5` / `OH50`, `nm / bd / dg`).

| STL File | Role / Qty per Set | BBox (`mm`) | `nm` / `bd` / `dg` | `OH45.5` / `OH50` (`mm²`) | `wall_p05` / `opp_p01` (`mm`) | Pack / A1 Plate | Est. PLA Mass |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: |
| `moss_pebble_valet.stl` | Vanajhoola stone cork base (`1×`) | `120.4 × 119.0 × 38.9` | `0` / `0` / `34` | `0.00` / `0.00` | `6.12` / `4.10` | `4 / pl` | `72.8 g` |
| `gnarled_vine_arch.stl` | Vanajhoola bonsai branch (`1×`, flat XY) | `211.0 × 120.2 × 16.0` | `0` / `0` / `44` | `0.00` / `0.00` | `6.38` / `3.57` | `2 / pl` | `27.0 g` |
| `woven_bell_shade.stl` | Vanajhoola diamond-rib bell (`1×`) | `95.8 × 95.8 × 98.0` | `0` / `0` / `14` | `0.00` / `0.00` | `1.70` / `1.60` | `4 / pl` | `50.1 g` |
| `bell_puck_retainer.stl` | Captive USB-C puck collar (`1×`) | `38.8 × 39.2 × 35.5` | `0` / `0` / `34` | `0.27` / `0.27` | `1.98` / `1.98` | `25 / pl` | `10.9 g` |
| `yoke_hanger_arm.stl` | Waisted brass yoke hanger (`2×`) | `28.4 × 14.6 × 5.8` | `0` / `0` / `53` | `0.00` / `0.00` | `3.11` / `1.38` | `91 / pl` | `1.4 g` × 2 |
| `acorn_endcap.stl` | Walnut rod acorn finial (`2×`) | `16.4 × 16.4 × 17.5` | `0` / `0` / `13` | `0.01` / `0.01` | `1.77` / `1.64` | `121 / pl` | `1.3 g` × 2 |
| `soma_v2_sail.stl` | **Companion** Soma v2 6-up sail | `118.4 × 68.4 × 68.0` | `0` / `0` / `74` | `0.00` / `0.00` | `2.98` / `1.49` | `6 / pl` | `72.8 g` |
| `peel_wedge_r230_left.stl` | **Track-2** PEI peel ramp (Left) | `46.0 × 88.0 × 25.0` | `0` / `0` / `35` | `0.00` / `0.00` | `2.87` / `2.84` | `10 / pl` | `24.0 g` |
| `peel_wedge_r230_right.stl` | **Track-2** PEI peel ramp (Right) | `46.0 × 88.0 × 25.0` | `0` / `0` / `35` | `0.00` / `0.00` | `2.86` / `2.84` | `10 / pl` | `24.0 g` |

- **Thin-Wall Tail Note (`deep_audit.py`):** `8/9` STLs record **`0` hits `< 1.20 mm`** (`opp_min >= 1.21 mm`). Only `moss_pebble_valet.stl` has `5–6` localized voxel-Boolean bevel/graze samples (`0.03–0.32 mm` around internal ballast-cavity/rim junctions; overall `opp_p01 = 4.10 mm`, `wall_p05 = 6.12 mm`).

- **Exact 3D Assembly Collision Audit (`28/28` pairs `== 0.000000 mm³`):**
  - Vanajhoola assembly (`22` pairs): `moss_pebble_valet ∩ gnarled_vine_arch_asm`, `cork_coaster_90x4mm`, `steel_ball_16mm_0/1`, `m4_cross_bolt`, `gnarled_vine_arch_asm ∩ brass_rod_6x100`, `yoke_arm_left/right`, `woven_bell_shade_asm`, `acorn_cap_left/right ∩ brass_rod_6x100`, `bell_puck_retainer_asm ∩ woven_bell_shade_asm`, `usb_puck_30x18`, `m3_cross_screw`, and cross-clearance checks — max intersection volume = **`0.000000 mm³`**.
  - Soma v2 Sail (`3` pairs): `20 mm` steel sphere seated cleanly in left/mid/right horizon detents = **`0.000000 mm³`**.
  - Track-2 Peel Wedges (`3` pairs): `peel_wedge_left/right_asm ∩ bambu_a1_257mm_pei_plate` + left-vs-right cross-check = **`0.000000 mm³`**.
- **Captive Gravity-Safe Bell Retention:** `bell_puck_retainer` (`Ø34.5 mm` upper barrel, `Ø38.8 mm` 35.6°-flared lower lip) drops UP from inside the `Ø90 mm` open bottom bell mouth so `woven_bell_shade` rests solidly in compression against the internal `Ø35.2 mm` neck shelf while opposing Y-keys prevent rotation inside `BellTopCleatSlot`.

---

## 3. Ready-Made Non-Plastic BOM & Unit Economics (`app.js` Parity, ₹2,199 MSRP)

### Non-Plastic Drop-In Hardware (Zero Cutting, Zero Drilling, Zero Gluing)

| Component | Exact Spec & Source | Weight | Retail Cost (Qty 1–5) | Batch Cost (MOQ 50+) |
| --- | --- | :---: | :---: | :---: |
| Natural cork disk | `Ø90 × 4 mm` adhesive-backed plain cork coaster | `15 g` | `₹38` | `₹16` |
| Brushed solid brass rod | `Ø6.0 × 100 mm` pre-cut dowel rod | `24 g` | `₹55` | `₹28` |
| Wireless LED puck | `Ø30 × 18 mm` USB-C rechargeable 2200K warm puck | `22 g` | `₹115` | `₹58` |
| Counterweight steel balls | `2× Ø16 mm` chrome bearing spheres (hidden under cork) | `33.4 g` | `₹22` | `₹12` |
| Fasteners | `1× M4×30mm` + `1× M3×28mm` hex bolts/nuts | `8 g` | `₹14` | `₹6` |
| **Total Hardware BOM** | **5 off-the-shelf drop-in SKUs** | **`102.4 g`** | **`₹244`** | **`₹120`** |

### Unit Economics (`app.js:95–122` Exact Baseline vs Automated Production)

- **Filament Rate:** `₹1,350 / kg` × `1.08` purge/support waste = `₹1.458 / g` × `166.2 g` = **`₹242.32`**
- **Print Cycle (`22 g/hr + 0.12 hr/file`):** `max(0.5, 166.2 / 22.0 + 6 × 0.12)` = **`8.27 hr`** -> Wear+Elec (`₹15/hr`) = **`₹124.05`**
- **Packaging & Logistics (`313.6 g` dead weight; knocked-down `22.0 × 12.3 × 10.1 cm = 2,733 cm³` -> `0.55 kg` volumetric Shiprocket slab):** `₹20` kraft box + `₹90` pan-India courier (`0.5–1.0 kg` volumetric tier) = **`₹110.00`**

| Metric | Retail Pilot (Qty 1–5) | Batch Production (MOQ 50+ & PeelR230 Auto) |
| --- | :---: | :---: |
| Printed PLA (`166.2 g` @ `₹1.458/g`) | `₹242.32` | `₹242.32` |
| Drop-in Hardware BOM | `₹244.00` | `₹120.00` |
| Machine Wear + Electricity (`8.27 hr`) | `₹124.05` | `₹124.05` |
| Fulfillment Labor (`₹450/hr`) | `₹90.00` (`12 min`) | `₹45.00` (`6 min`) |
| Kraft Pack + Shiprocket Courier | `₹110.00` | `₹110.00` |
| **Landed Cost (+8% Scrap/Damage Reserve)** | **`₹875.20`** | **`₹692.68`** |
| Marketplace / Payment Fee (`19%` on `₹2,199`) | `₹417.81` | `₹417.81` |
| **Net Profit per Unit (`₹2,199` MSRP)** | **`₹905.99` (`41.2%` margin)** | **`₹1,088.51` (`49.5%` margin)** |
| **Revenue Velocity per Printer-Hour** | **`₹109.55 / hr`** | **`₹131.62 / hr`** |

---

## 4. Track-2 Automation Verification (`blobguard_peel_suite.py`)

Verified with `python3 blobguard_peel_suite.py --self-test` -> **`5/5` unit tests PASS in `0.001 s`** (`SUITE_SELFTEST_JSON:{"tests_run": 5, "passed": true, "r230_f_bend_n": 5.37, "r230_sigma_mpa": 209.78, "branch_sigma_mpa": 0.042, "branch_deflection_mm": 0.0021}`):

1. **`R=230 mm` Split Elastic PEI Flex-Peel (`peel_wedge_r230_left/right.stl`):** Anchoring `0.5 mm` textured PEI steel sheet across `232.4 mm` chord over twin M4-mounted edge ramps delivers `R = 230 mm` gentle bending (`σ_peak = 209.8 MPa` on `850 MPa` spring steel = `4.1×` yield safety margin, `F_bend = 5.37 N` within Bambu A1 belt push capability) to pop flat-printed `gnarled_vine_arch` plates cleanly into a front catch bin.
2. **Structural Creep Verification on Flat-Printed Bonsai Branch:** Aligning PLA extrusion traces longitudinally on the XY bed yields `σ_max = 0.042 MPa` (`428×` below `18 MPa` PLA creep limit) and `0.0021 mm` vertical tip deflection under full bell + puck + brass rod payload (`82 g`).
3. **Closed-Loop BlobGuard Sentinel + MQTTS `:8883` Safety:** Dual-frame parked-nozzle blob detection (`blob` pause vs `ooze hair` ignore) + empty-bed vision gate before queued macro ejection.

---

## 5. Honest Pre-Print Caveats & Print-Floor Checkpoints

- **Physical Print Pending (`-12.0` pre-print calibration held back):** Physical Bambu Lab A1 `0.4 mm` test prints, Bangalore `30°C` ambient bed-cooldown cycle time, and `Ø6.0 mm` brass rod + `M3/M4` real tolerance squeeze checks remain unexecuted in plastic until hardware bench validation.
- **Courtyard Base Print Layout:** `moss_pebble_valet.stl` (`120.4 × 119.0 mm`) packs **4/plate** cleanly with **`0.0 mm² OH45`**. `deep_audit.py` flags 5 tiny `0.09–0.32 mm` sharp crease contacts where internal `BallBallast` floor meets the outer stone wall / cylinder bevel — all solid backing (`wall_p05 = 6.12 mm`, `opp_p01 = 4.10 mm`) slices cleanly at `0.2 mm` layer height.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `vanajhoola_branch_lantern_a1_plates.3mf` (3 single-unit color plates (6 unique lantern parts / 8 instances incl. 2x yokes & 2x acorns, 0 supports)).
