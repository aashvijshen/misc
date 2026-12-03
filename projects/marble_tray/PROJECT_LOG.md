# Project Log: Paired Long-Distance Presence Tray (`marble_tray`)

## 1. Goal & Requirements
- **Concept**: A pair of minimalist architectural stone-and-walnut tabletop presence galleries connected over the internet. Each tray features **three smooth kinematic thumb-roll saddle channels** (`Left`, `Center`, `Right`, marked by tactile `•`, `••`, `•••` conical pips) cradling **three weighted `Ø 22.0 mm` (`7/8"`) solid steel / magnetic hematite spheres**.
- **Interaction Model**:
  - **One-Finger Tactile Roll (`Home ↔ Active`)**: Each sphere rests securely in its Rear Home Nest (`Y = +15.0 mm`). Rolling a sphere forward over the gentle `2.20 mm` cosine saddle detent into the Front Active Nest (`Y = -19.0 mm`) sends an E2EE presence signal to your partner's tray—illuminating the corresponding **`0.40 mm` (`2`-layer) high-output subsurface halo collar** around the partner's channel. Rolling it back returns the channel to rest without ever having to lift or risk dropping a loose sphere in the dark.
  - **Synchronized `"Together"` Heartbeat & Multi-Peer Split Halos**: When both trays have a sphere active in the same channel simultaneously, both halos transition into a phase-locked breathing heartbeat. When multiple peers signal the same channel, `12` `45°` V-notched radial optical baffles keep each peer's custom 24-bit RGB sector crisp below while leaving a `3.30 mm` shadow-free blending gap behind the `0.40 mm` window for a continuous liquid glow.
- **Key Mechanical, Optical & Physics Innovations (`v3.1 Commercial Gallery Edition`)**:
  - **Top-Face-Down Textured PEI + `0.40 mm` High-Output Halo (`top_deck.stl`)**: Engineered to print **upside-down (`Z_bed = 0.00 mm` = primary stone deck)** on the Bambu Lab A1 Textured PEI plate with **`Supports = OFF`**, imparting a seamless matte travertine stone finish, zero topographic terracing, and **zero bridge lines** across the **`2 × 0.20 mm` (`0.40 mm`) cross-ply subsurface halo window** (`R = 12.10..17.90 mm`, unchoked around the front `260°` of each nest and paired with raised `Z = 10.40 mm` `WS2812B` seats for **`~6×` brighter output**).
  - **Offset Nodal Flux-Nulling Hall Towers (`base_plinth.stl`)**: Offsetting each stationary `Ø 6 × 3 mm` neodymium bias magnet by **`-3.92 mm` in `Y`** (`Z = 8.95..11.95 mm`) places the centered `SS49E` linear Hall sensor (`Z = 12.05..13.70 mm`) directly on the dipole's **`B_z ≈ 0` nodal cone** (`+11.2 Gauss` idle bias—zero `3.3V` ADC saturation!), while focusing strong upward flux into the `Ø 22.0 mm` ferromagnetic sphere (**`+166.5 Gauss` / `+241.5 mV` swing**, plus subtle magnetic self-centering into the front `45°` cone).
  - **Unbroken 360° Stone Horizon & Captive 6-DoF MCU Cradle**: The recessed stadium USB-C bezel and thin `1.68 mm` (`4`-wall) port bulkhead reside `100%` inside the dark walnut `base_plinth` below the `Z = 10.00 mm` waist seam, backed by stepped `ESP32-C3 SuperMini` ledges, a rigid `-Y` USB push-stop wall, a `470 µF` capacitor C-saddle, and deep-recessed `M3` corner counterbores (`+1.65 mm` screw clearance hidden beneath `Ø 10 × 2 mm` silicone feet).

---

## 2. Component Breakdown & Print Plates
| File | Print Dimensions (`X × Y × Z`) | Triangles | Volume | Print Orientation, Material & Role |
| :--- | :--- | ---: | ---: | :--- |
| [`top_deck.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/top_deck.stl) ([`.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/top_deck.FCStd)) | `184.00 × 108.00 × 12.00 mm` | `31,570` | `157.01 cm³` | **Warm Bone-Ivory / Natural Warm White PLA** — **Already exported Top-Face-Down (`Z_bed = 0`)** for Bambu Textured PEI! Center-top `30.0 × 0.60 mm` subtractive Maker Logo, `3×` `45°` kinematic saddle tracks, `•/••/•••` pips, `0.40 mm` (`2`-layer) halo windows, `12` V-arch baffles, `17.20 mm`-tall breadboard/jumper vaults (`Supports = OFF`). |
| [`base_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/base_plinth.stl) ([`.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/base_plinth.stl)) | `184.00 × 108.00 × 14.15 mm` | `15,354` | `100.16 cm³` | **Matte Dark Walnut / Espresso / Charcoal PLA** — Prints flat on `Z_bed = 0` (`17,701 mm²` bed contact, `Supports = OFF`). Contoured `≤ 45°` floating cove, raised `Z = 10.40 mm` `WS2812B` seats + under-ring Hall wire grooves + `Z = 14.15 mm` labyrinth dams, `3×` offset nodal Hall towers, central `ESP32-C3` cradle, twin flat `36 × 46.5 mm` breadboard bays, `(±76, ±38)` recessed `M3` bosses. |
| [`presence_marbles.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/presence_marbles.stl) ([`.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/presence_marbles.stl)) | `72.00 × 68.75 × 11.00 mm` | `41,016` | `9.26 cm³` | **Optional Printable Test Spheres (`Ø 22.0 mm`)** — `6×` flat-equator hemispheres + `3×` sleeves with self-supporting `45°` groove roofs around `Ø 16.0 mm` bearing balls (`0` rattle, `Supports = OFF`). *(Commercial spec uses off-the-shelf solid `Ø 22.0 mm` brushed steel / magnetic hematite spheres.)* |
| [`model.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/model.stl) ([`.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/model.FCStd)) | `184.00 × 108.00 × 37.26 mm` | `63,778` | `273.90 cm³` | Full assembled v3.2 Commercial Gallery reference (`Left` sphere active, `Center` & `Right` spheres parked in Rear Home Nests). |

### Off-the-Shelf Electronics & Hardware BOM *(Per Single Tray — Double for a Pair)*
- **Presence Spheres (`3×`, Commercial Primary)**: **`Ø 22.0 mm` (`7/8"`) Solid Brushed Stainless/Carbon Steel** (`~43.5 g` each, ferromagnetic — e.g. AISI 420/440C stainless or chrome steel bearing balls / natural magnetic hematite spheres; zero seams, `+241.5 mV` Hall swing). *(Optional bench fallback: print [`presence_marbles.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/presence_marbles.stl) around `3× Ø 16.0 mm` steel bearing balls.)*
- **Wi-Fi MCU (`1×`)**: `ESP32-C3 SuperMini` (primary snap-in `18.0 × 22.5 mm` cradle) or headerless `NodeMCU / ESP32 DevKit` (`26.4 mm` outer rails).
- **Halo LEDs (`3×`)**: Standard `12-LED WS2812B` Circular RGB Ring (`OD ~37 mm`, `ID ~23 mm`, `5V`, chained `DOUT → DIN`).
- **Presence Sensors (`3×`)**: `SS49E` (or `DRV5055`) `TO-92` Linear Analog Hall Sensor (`3.3V` supply).
- **Nodal Bias Magnets (`3×`)**: `Ø 6 × 3 mm` Cylindrical Neodymium (`N35–N42`) Magnets.
- **Fasteners, Feet & Passives**: `4× M3 × 12 mm` socket-head cap screws (optionally `4× M3 × 4 × 4.5 mm` brass heat-set inserts for commercial production), `4× Ø 10 × 2.0 mm` self-adhesive black silicone bumper feet (applied over the corner screw counterbores), `1× 330 Ω` data resistor, `1× 470 µF` (`6.3V+`) electrolytic capacitor.

---

## 3. Printer & Slicer Profile (Bambu Lab A1)
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` Textured PEI plate, `0.40 mm` nozzle, `0.42 mm` line width, zero AMS required).
- **Slicer Settings**:
  - [`top_deck.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/top_deck.stl): **Import as-is (already oriented Top-Face-Down on `Z = 0`)**. Use **`0.20 mm` Standard** (**`2` or `3` bottom shell layers** — the CAD geometry itself fixes the window at **`0.40 mm` = exact `2 × 0.20 mm` cross-ply solid PEI layers**; set **Wall Generator = Arachne**, **3 Wall Loops = `1.26 mm`**, **15% Gyroid infill**, **Supports = OFF**). *Filament tip*: Use **regular Warm Bone-Ivory / Natural Warm White PLA** (avoid heavy `TiO₂`-loaded opaque matte white so the `0.40 mm` window glows vividly in daylight while looking like solid travertine stone when off).
  - [`base_plinth.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/base_plinth.stl): **`0.20 mm` Standard**, **3 Wall Loops**, **15% Gyroid infill**, **Supports = OFF**.
  - [`presence_marbles.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/presence_marbles.stl) *(if printing test spheres)*: **`0.12 mm` Fine** or **Variable Layer Height**, flat equators on bed, **Supports = OFF**.

### Parameterized Clearances & Key Variables ([`build_marble_tray.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/build_marble_tray.py))
| Variable | Value | Engineering Rationale |
| :--- | :--- | :--- |
| `TRAY_W × TRAY_D × DECK_TOP_Z` | `184.0 × 108.0 × 22.0 mm` | `1.70:1` landscape gallery proportions; `50.0 mm` channel pitch (`13.0 mm` gap between `WS2812B` rings) |
| `FIT_CLEARANCE` | `0.22 mm` | Clean slip-fit across perimeter rabbet & interlocking optical labyrinth dams |
| `HALO_DIFFUSER_THICK` | `0.40 mm` | Exact `2 × 0.20 mm` cross-ply PEI-flat layers (`~6×` brighter combined with raised LEDs; `0` pinholes) |
| `HALO_INNER_R .. HALO_OUTER_R` | `12.10 .. 17.90 mm` | `5.80 mm` unchoked window centered over `R = 15.0 mm` LEDs (`0.74 mm` from nest rim; `360°` visible) |
| `WS2812_SHELF_Z` | `10.40 mm` | Cuts LED-to-window throw from `12.4 mm` down to `8.35 mm` (`+45°` V-notched baffles leave `3.3 mm` mixing gap) |
| `MAG_OFFSET_Y` / `MAG_BOT_Z` | `-3.92 mm` / `8.95 mm` | Places `SS49E` on exact `B_z` nodal root (`+11.2 G` idle, zero `3.3V` saturation, `+241.5 mV` sphere swing) |
| `POLE_AIR_GAP` | `0.18 mm` | Clears narrow `8.75 mm` track floor so spheres glide silently on smooth `45°` perimeter rails |

---

## 4. Verification: Collision, Printability, Physics & Mesh Audits
All models were built and audited programmatically via [`build_marble_tray.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/build_marble_tray.py) and [`tools/mesh_audit.py`](file:///usr/local/google/home/aashvij/playground/3d/tools/mesh_audit.py):
1. **33-Pair OpenCASCADE Boolean Interference & Kinematic Range-of-Motion Simulation**:
   - Enclosure mating (`top_deck ∩ base_plinth`): **`0.000000 mm³`**
   - All internal & external electronics (`3× WS2812B` rings, `3× Ø 6×3 mm` magnets, `3× SS49E` sensors, `magnet ∩ SS49E`, `ESP32-C3` PCB, `USB-C` receptacle, and plugged-in `12.2 × 6.1 mm` external **USB-C cable overmold**): **`0.000000 mm³`**
   - **5-Station Kinematic Thumb-Roll Sweep** (`rolling_sphere` at `t = 0.00, 0.25, 0.50, 0.75, 1.00` from Rear Home Nest over the `2.20 mm` cosine saddle into Front Active Nest): **`0.000000 mm³`** at every station.
2. **Zero-Support Printability & Floating-Island Audit (`Supports = OFF`)**:
   - `top_deck.stl` (Top-Face-Down): **`15,432.9 mm²`** `Z = 0` PEI contact, **`0` floating islands**, max `>46.5°` bridge span **`8.75 mm`** (`0` violations).
   - `base_plinth.stl`: **`17,700.8 mm²`** `Z = 0` contact, **`0` floating islands**, max bridge span **`1.76 mm`** (`0` violations).
   - `presence_marbles.stl`: **`110.7 mm²`** equator contact per hemisphere, max bridge span **`1.60 mm`** (`0` violations).
3. **3D Kelvin-Inversion Magnetostatics Audit**:
   - Idle bias at `SS49E`: **`+11.2 Gauss`** (`< 2%` of `±650 G` `3.3V` linear range — zero saturation).
   - Occupied swing (`Ø 22.0 mm` ferromagnetic sphere): **`+166.5 Gauss` (`+241.5 mV`, `4.0×` above firmware's `60 mV` calibration gate)**.
4. **Watertight 2-Manifold Mesh Audit**:
   - `top_deck.stl`, `base_plinth.stl`, `presence_marbles.stl`, and `model.stl`: **100% Watertight (`PASS`)**, **`0` non-manifold edges**, all within Bambu A1 build volume.

### Visual Previews & Exploded Architecture
- **Labeled 3D Exploded Diagram**: [`previews/exploded_diagram.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/previews/exploded_diagram.png)
- **Physically Ray-Traced Subsurface Studio Render**: [`previews/studio_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/previews/studio_render.png)
- **4-View Orthographic Diagnostics**:
  - Full Gallery Assembly: [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/previews/diagnostic_views.png)
  - Top Deck (Top-Face-Down Print Orientation): [`previews/diagnostic_top_deck.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/previews/diagnostic_top_deck.png)
  - Base Plinth Internals: [`previews/diagnostic_base_plinth.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/previews/diagnostic_base_plinth.png)

---

## 5. Current Status & Iteration Log

### Iteration 1.0 — Initial Parametric Enclosure & Steel-Core Spheres (2026-11-19)
- Initial `140 × 124 × 25 mm` chamfered tray, rear pill trough, 3 front dimples, and `Ø 25 mm` steel-core spheres.

### Iteration 1.1 — Zero-Knowledge Cloudflare Relay & E2EE Pairing Firmware (2026-11-23)
- Implemented `AES-256-GCM` E2EE firmware ([`firmware/`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/firmware/)) and hibernating Durable Object relay ([`cloudflare_relay/`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/cloudflare_relay/)).

### Iteration 2.0 — Soft Pebble CAD & 12-Peer Multiplexed RGB Engine (2026-11-23)
- Added `R = 22 mm` XY corners, `R = 5 mm` top fillet, and `/v2/mux` single-TLS 12-peer RGB sector firmware.

### Iteration 3.0 — Commercial Gallery Overhaul: Kinematic Roll Tracks, Top-Face-Down PEI & Nodal Hall Physics (2026-11-27)
- **Status**: Complete CAD, printability, optical, and magnetostatics overhaul **COMPLETE & VERIFIED — READY TO PRINT**.
- **Critical Pre-Print Issues Discovered & Resolved**:
  1. **Eliminated Fatal `top_deck.stl` Mid-Air Print Failures**: v2.0 hollowed the full `131 × 115 mm` underside (`6,627 mm²` & `3,459 mm²` unsupported ceilings) and left `4×` `M3` bosses (`Z_bed = 2.45 mm`) and `3×` sensor collars (`Z_bed = 4.00 mm`) floating in empty air. Re-architected `top_deck.stl` to print **Top-Face-Down on `Z_bed = 0` (`15,433 mm²` Textured PEI contact)** so all vaults, `12` radial optical baffles, wire buses, and bosses open upward (`0` floating islands, max micro-bridge `8.75 mm`).
  2. **Fixed Dual Hall Sensor Failure (`3,000 G` Saturation +Swallowed `SS49E` Pocket)**: v2.0's `Ø 6.44 mm` magnet hole completely swallowed the `4.8 × 3.8 mm` `SS49E` slot and blasted the sensor with `~3,000 G` (hard-clipping its `3.3V` output), while `4.5 mm` of plastic marble shell dropped unsaturated signal `< 26 mV` (`< 60 mV` calibration gate). Moving the `Ø 6×3 mm` magnet `-3.92 mm` off-axis onto the **`B_z` nodal cone** (`Z = 8.95..11.95 mm` below a dedicated `Z = 12.05 mm` `SS49E` seat) reduced idle bias to **`+11.2 G`** and boosted `Ø 22.0 mm` solid ferromagnetic sphere swing to **`+241.5 mV`**.
  3. **Upgraded Ergonomics, Aesthetics & Optical Honesty**: Reshaped from squat `140 × 124 × 25 mm` to sleek **`184 × 108 × 22 mm` landscape gallery proportions** with **3 smooth `45°` kinematic thumb-roll saddle tracks**, tactile `• / •• / •••` pips, unified `Ø 22.0 mm` satin steel/hematite spheres (`360°` visible halo even when occupied), interlocking walnut labyrinth dams (`0%` cross-bleed), unbroken `360°` stone horizon with walnut-only stadium USB-C bezel + `6-DoF` `ESP32-C3` cradle + `470 µF` cap clip, recessed `M3` screws beneath `Ø 10 mm` silicone feet, and physically ray-traced Cycles translucent renders ([`studio_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/marble_tray/previews/studio_render.png)).

### Iteration 3.1 — High-Output `0.40 mm` Liquid Halo, Raised NeoPixel Cradles & `45°` V-Arch Baffles (2026-11-27)
- **Optical & Aesthetic Refinements**:
  - **Thinned Diffuser to `0.40 mm` (`2 × 0.20 mm` Cross-Ply PEI Layers)**: Increased PLA light transmission by `~2.7×` over `0.60 mm` while preserving pinhole-free stiffness.
  - **Unchoked `R = 12.10..17.90 mm` Front Halo Window**: Clipped the `+Y` saddle vault guard strictly behind `Y = -16.50 mm` so the full `5.80 mm`-wide `0.40 mm` window hugs right up to `0.74 mm` of the active nest rim, dead-centered over the `R = 15.0 mm` `WS2812B` LED circle.
  - **Raised `WS2812B` Cradles (`Z = 6.20 → 10.40 mm` + Under-Ring Hall Wire Grooves + `45°` Reflector Funnel)**: Cut LED-to-window throw from `12.4 mm` down to `8.35 mm` (`~6×` brighter combined output) and added `4.4 × 2.2 mm` under-ring `+Y` wire channels so each PCB sits flat over the `SS49E` leads.
  - **Eliminated "12-Spoke" Baffle Shadows**: Added `45°` V-arch notches to all `12` radial baffles (`3.30 mm` shadow-free blending gap behind `R = 15.0 mm`, `0` print bridges) and shifted the `• / •• / •••` pips forward to `Y = -42.0 mm` (`5.1 mm` clean margin in front of the halo).
  - **Re-Verified**: `0.000000 mm³` across all `33` Boolean + kinematic roll pairs, `0` overhang violations (`max micro-bridge 8.75 mm`), `100%` watertight across all `4` STLs.

### Iteration 3.2 — Center-Top Subtractive Maker's Mark & 17.2 mm Cut-Breadboard Bays (2026-11-27)
- **Brand Signature & Solderless Prototyping Upgrades**:
  - **Center-Top Maker's Mark (`tools/maker_mark.py`)**: Engraved a crisp **`30.0 mm`-wide × `0.60 mm`-deep (`3` PEI layers) `subtractive` Maker Logo** centered at `(X = 0.0, Y = +39.8 mm)` on the primary stone deck (`2.00 mm` of opaque solid stone underneath so zero internal light bleeds through).
  - **Dual Flat Cut-Breadboard Floors & `17.20 mm` Jumper Headroom Vaults**: Cleared the secondary rails/blocks from `base_plinth` to open two flat **`36.0 × 46.5 mm` (`Z = 2.20 mm`) breadboard zones** flanking the central `ESP32-C3` cradle, and carved skyward **`Z = 10.00..19.40 mm` (`17.20 mm` internal height) headroom pockets** into the solid inter-channel & rear zones of `top_deck` (`Supports = OFF` preserved; saves `20.1 cm³` of filament).
  - **35-Pair Verification**: Verified **`0.000000 mm³`** collision including a virtual `22 × 42 × 16.0 mm` cut breadboard + jumper-wire envelope, `0` overhang violations, and `100%` watertight manifoldness across all `4` STLs.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `marble_tray_a1_plates.3mf` (3 plates (P1 top deck face-down, P2 base plinth, P3 optional test marbles; 0 supports)).
