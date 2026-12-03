# Komorebi Banyan Canopy — Engineering Log

## Latest Release: v4.2 (`MCTS Node 255 <- Node 251`) — Positive 4-Interface Stack, Optical/Packaging Hardening & Full Parity

### 1. Structural & CAD Upgrades (`build_komorebi_canopy.py`, `build_audit_report.json`)
- **4-Interface Bayonet & Slip Stack (Zero Interference):**
  - `cradle <-> acacia`: Uncut `Ø100.0 × 10.0 mm` honey acacia coaster seated at `ACACIA_Z0 = 2.42 mm` (`Z_top = 12.42 mm`) inside `CRADLE_IR = 50.10 mm` with dust grooves and outward piers (`CRADLE_OR = 52.10 mm`, `53.05 mm` max Y, `Z1 = 19.20 mm`).
  - `cradle <-> shade`: Tripod bayonet feet (`90° / 210° / 330°`, `ShadeFoot` `r_in = 40.60 mm`, `82.5 ± 5.7°`) lock cleanly under `Cradle` pier hoods (`PierWall` `r_out = 52.68 mm`, `[-16.2..+15.2°]`, `PierHook` `z_top = 19.15 mm`).
  - `optical_tower <-> acacia`: Flush `TOWER_Z0 = 12.44 mm` seat (`+0.02 mm` over Acacia top) retained with `3M 300LSE` bond ring & pad (`₹5` BOM), widened `12.6 × 14.3 mm` USB-C plug overmold pass-through tunnel.
  - `crown_bezel_ring <-> gobo <-> shade`: Upper gallery shelf (`GOBO_Z0_LOCAL = 74.40 mm`), stepped dual-thickness gobos (`1.60 mm` central optical core, `2.40 mm` outer capture rim, `Ø72.04 mm`), retained axially (`+0.15 mm`) by the `ShadeBezelLock` (`z = 76.75..81.94 mm`) collar (`BEZEL_H_TOTAL = 9.80 mm`).
  - **Assembled Envelope:** `104.4 × 122.55 × 99.19 mm` (`10.4 × 12.3 × 9.9 cm`).
- **Topology-Safe Mesh Finalization:** `finalize_stl_tri_mesh` performs manifold-preserving sliver collapse (`len(n0 & n1) == 2`) without deleting faces, eliminating non-manifold and boundary defects on Boolean seams.
- **0.5 kg Shiprocket Mailer Carton & CNC EPE Pack (`carton/`):**
  - Carton outer: `219.8 × 109.8 × 99.8 mm` (`ceil_cm: 22 × 11 × 10 = 2420.0 cm³ -> 0.484 kg` volumetric weight; `0.5 kg` national slab).
  - Re-oriented CNC EPE cavities (`216.0 × 106.0 × 47.8 mm`) with minimum carton wall margins `>= 3.96 mm`: `Pack_Shade 4.4 mm`, `Pack_Gobo 10.75 mm`, `Pack_Bezel 4.85 mm`, `Pack_USBC_Coil 13.6 mm`, `Pack_Tower 6.75 mm`, `Pack_Cradle 3.96 mm`, `Pack_Acacia 4.08 mm`.
  - **Zero-Collision Boolean Matrix:** `positive_probe_mm3 = 1000.0`, `18/18` assembly Booleans `= 0.0 mm³`, `23/23` carton/EPE Booleans `= 0.0 mm³`.

### 2. DFM & 100%-Face `BVHTree` Verification (`9/9` STLs)
- **`dfm_audit.py --gap 12.0 --strict`:** `9/9` STLs pass with `shells=1`, `non_manifold_edges=0`, `boundary_edges=0`, `degenerate_faces=0`, `watertight=true`, `normals_outward=true`, `fits_a1_256=true`, `z_min_mm=0.0`, `overhang_gt45_mm2=0.0`.
- **`audit_all_faces.py` (`227,686` total faces scanned in Blender):** `skipped_tiny_faces=0`, `hits_lt_1_2=0`, `hits_lt_0_5=0`. Minimum opposite-wall thickness `opp_min_mm`:
  - `komorebi_canopy_shade.stl`: `2.162 mm` (`195,994` tris)
  - `komorebi_acacia_cradle.stl`: `1.430 mm` (`7,068` tris)
  - `komorebi_optical_tower.stl`: `1.781 mm` (`4,410` tris)
  - `komorebi_ceiling_gobo_banyan.stl`: `1.596 mm` (`5,686` tris)
  - `komorebi_crown_bezel_ring.stl`: `1.981 mm` (`2,074` tris)
  - `orders/komorebi_ceiling_gobo_monstera.stl`: `1.600 mm`
  - `orders/komorebi_ceiling_gobo_gulmohar.stl`: `1.598 mm`
  - `carton/epe_lower_cradle.stl`: `1.625 mm`
  - `carton/epe_upper_pad.stl`: `1.659 mm`

### 3. Bambu A1 `.3MF` Slicing & 3-Way Parity (`build_komorebi_3mf.py`)
- **Stocked Spools (`2`):** `["matte-cream", "charcoal-slate"]`.
- **G-code & Packaging Checks (`6/6` plates):** `filament_maps = 1` on all `6/6` plates, 5-way bbox verification passed, STL-to-`3dmodel` vertex match passed, `0` thumbnail pinholes, Express `by object` `R73` (`min_gap_mm = 80.35`, `3` sweeps verified, `z_drops_outside_object = 0` with `G0 XY` & `G1 Z0.20` nested inside `; OBJECT_START..; OBJECT_END` and `G0 Z{clear_z}` retract outside).
- **Archives (`sha256`):**
  - `komorebi_a1_production_plates.3mf` (`74374e7709805e7e3aec1f6e7e465ce23246c0073c2747d4410104a08f5c2774`): P1 Shade 4-up `252.24 g / 43,117 s`, P2 Cradle 4-up `53.60 g / 9,593 s`, P3 Tower 4-up `67.64 g / 11,872 s`, P4 Bezel+Gobo 4-up `45.08 g / 8,008 s` -> batch `418.56 g / 72,590 s` = **`104.64 g / SKU`**, **`5.04 h / SKU`** (`20.76 g/h`).
  - `komorebi_a1_express_byobject.3mf` (`5964d651469f17f5c79c919b315d73472d9d820ac190615b16a653a939cbc33d`): `28.18 g / 5,259 s`.
  - `orders/komorebi_custom_gobos.3mf` (`0698da8cba7095ced122521f430ca8822be0478d886d5da7f5430901bb868b8f`): 9-up Trio `32.88 g / 5,681 s` (`banyan 3.67 g`, `monstera 3.66 g`, `gulmohar 3.63 g`).
- **3-Way Parity:** `104.64 g` / `5.04 h` (`0.00 g / 0.00 h` drift) across `.3mf` batch average, `komorebi_econ_report.json`, and `showcase_catalog_entry.json` (with raw surface-area-adjusted `stl_scanner.py` baseline `97.7 g / 5.0 h` explicitly annotated alongside).

### 4. Optics, Thermal, Unit Economics & Live MQTTS (`komorebi_automation_and_econ.py`)
- **Optics & Acoustics:** `3×` discrete `2200K–2700K High-CRI (CRI 95+)` Warm-White SMD triad (`R = 3.90 mm`, `6.75 mm` spacing, `0.65 W`, `0.0 dBA`, `0` moving parts) eliminating RGB chromatic fringing.
- **Thermal Margin:** At `33.0°C` ambient (`z_led = 28.34 mm`, `z_gobo = 87.64 mm`, `dz = 59.30 mm`), predicted MCPCB `36.8°C`, shade PLA `34.3°C` (`20.7°C` margin below `55°C` Tg).
- **Unit Economics:** MRP `₹1,499.00` (ex-GST `₹1,270.34`, GST `₹228.66`), Hardware & Packing BOM `₹379.00` (incl. `₹5.00` `3M 300LSE`), Pilot COGS `₹716.15` -> net profit **`₹554.19` (`43.6%`)**; Scale net profit **`₹588.10` (`46.3%`)**.
- **Live TLSv1.3 MQTTS (`serial 03919A3B000255`):** `bad_auth_rc = 5`, `tls_version = TLSv1.3`, `released_bed_c = 35.4°C`.

### 5. Cycles Renders & Pre-Physical Status (`5/5` PNGs Visually Inspected)
- `previews/komorebi_daylight_hero.png` (`lap=0.889`), `previews/komorebi_twilight_hero.png` (`lap=2.436`), `previews/komorebi_acacia_detail.png` (`lap=1.032`), `previews/komorebi_carton_pack.png` (`lap=1.252`, zero corner Z-fighting), `previews/komorebi_a1_3mf_plates.png` (`lap=3.247`, 6/6 Bambu A1 plates).
- All PLA/Acacia/EPE materials enforce `Emission Strength = 0.0` (`SCORE < 88.0` pre-physical ceiling active pending real Bambu A1 hardware print & thermal/projection bench validation).

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `komorebi_canopy_lamp_a1_plates.3mf` (2 single-unit color plates (5 lamp parts, 0 supports); removed mass-production/eval/carton/orders clutter).
