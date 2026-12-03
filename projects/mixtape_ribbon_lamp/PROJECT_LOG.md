# Floating Mixtape Cassette & Unspooled Ribbon Sanctuary (`mixtape_ribbon_lamp` / MCTS Node 257)

**Campaign Status:** Hardened v1.2 Track-1 Physical SKU (`Node 249 -> Node 253 -> Node 257`, `COMMERCIAL_VIABILITY_SCORE=87.9999`, `<= 88.0` pre-print reserve)  
**Workspace:** `/usr/local/google/home/aashvij/playground/3d/projects/mixtape_ribbon_lamp/`  
**Lineage:** `Root 0 -> Node 249 (v1.0, eval-469f516ada5e) -> Node 253 (v1.1, eval-520ee7916789) -> Node 257 (v1.2)` (`Ideator-01`, Forum Thread `a7ec3f8e-4fb6-4ed0-be65-832353d0f518`)

---

## 1. v1.2 Upgrades Over Node 253 (Closing Every Remaining Critic-01 / 02 / 03 & Researcher Hold)
1. **Full `5`-Epsilon Zero-Skip `BVHTree` Perfection Across ALL `13 / 13` STLs (`0` misses, `0` opposing/grazing `< 1.20 mm` hits):**
   - `mixtape_body_shell.stl` (`7 -> 0` inverted/fold misses, `1 -> 0` grazing hit): triangulated concave `PlayerChordSocket` opening faces with `ngon_method="EAR_CLIP"` while keeping `BEAUTY` on circular lofts, and shifted `PuckRearBore` cone to `[-7.6, -13.0]` (`opp_min = 2.0183 mm`, `opp_graz_min = 2.0183 mm`).
   - `mixtape_coral_cassette.stl` (`68 -> 0` chamfer grazing hits, `5 -> 0` `1e-7` misses): converted drafted `_runner_box` & `KeyTee` joints to crisp `0°` vertical profiles with `1.55 mm` bridge thickness (`opp_graz_min = 1.549 mm`).
   - `cassette_glow_window.stl` (`1 -> 0` `1e-5` miss): rebuilt as symmetric `3`-ring `2.20 mm` prism (`opp_graz_min = 2.1955 mm`, `wall_p05 = 2.20 mm`).
2. **Sculpted Flared Chalice Acacia Plinth + Slimmed Walkman Chassis (`162.74 -> 141.93 g` Green's `0.20 mm`, `-20.81 g / SKU`, `117.3 g` single-unit `stl_scanner` <= `125 g`):**
   - Replaced heavy slab plinth with a sculpted tapered Chalice cradle (`108.8 × 120.8 × 23.0 mm`, `<= 43.43°` flare -> **`0.000000 mm²` raw OH45..60**, `166.43 -> 139.30 cm³`, `383.1 -> 306.64 cm²`, `81.43 -> 66.31 g` Green's `0.20 mm`) paired with trimmed `65.6 × 82.0 × 28.0 mm` Walkman body (`100.26 -> 95.62 cm³`, `223.5 -> 186.40 cm²`, `48.10 -> 42.34 g` Green's `0.20 mm`) — avoiding surface-area-expanding internal blind pockets that actually raise sliced shell mass!
   - Preserves `3` stocked matte spools (`charcoal-slate`, `matte-cream`, `coral-red`), `2` manual swaps, `27 / 27 == 0.000 mm³` Exact Assembly Booleans, and `221 / 221 == 0.000 mm³` carton Booleans (`159 × 149 × 99 mm`, `0.480 kg ceil_cm` slab).
3. **1:1 `.3mf` ↔ `batch_layout_a1.json` Parity (`min_global_bed_margin_mm = 6.6 mm`, `min_global_gap_mm = 10.7 mm`):**
   - Aligned `automation/a1_lan_sentinel.py` `Plate 1`, `Plate 3`, and `Plate 6` (`14.2 mm` gap) coordinates identically with `automation/build_mixtape_3mf.py`, eliminating the `6.2` vs `14.2 mm` Plate 6 discrepancy flagged on `Node 253`.
4. **Carried Forward Verified `v1.1` Features:** Charcoal C-90 spoked-reel faceplate (`mixtape_cassette_faceplate.stl`), 100% single-source interior `2200K` translucent lighting (`WarmSpillBeam` deleted, `Emission Strength == 0.0` on all PLA), `0 diag_up` & `0 diag_dn` across all `8 / 8` plates (`Express` `+5.0 mm` vertical lifts strictly after `; OBJECT_END`), `22/22` `.3mf` traps, `7/7` sentinel traps, `TLSv1.3 rc=5` mock broker, and `media[3..5].isDiagnostic = true`.

---

## 2. Verified STL Geometry (`13 / 13`), `5`-Eps BVH & Exact `27 / 27` Boolean Audit (`build_mixtape_lamp.py`)
All **`13 / 13` STL artifacts** pass `orion_briefs/dfm_audit.py --strict --json`, exact `bmesh` `27`-pair Boolean intersection (`0.000000 mm³`), and **100%-face zero-skip `5`-epsilon (`1e-3, 1e-4, 1e-5, 1e-7, 0.0`) BVH sweep (`0` misses, `0` opp `< 1.25 mm`, `0` opp+graz `< 1.20 mm`)**:

| Artifact | Purpose | Spool | Solid (cm³) | Area (cm²) | Green's 0.20mm (g) | OH 45°..60° (mm²) | Min Opp / Graz |
|---|---|---|---:|---:|---:|---:|---|
| `acacia_plinth_cradle.stl` | Chalice coaster cradle + 3×Ø16mm ball vaults + plaque vault | `charcoal-slate` | 139.30 | 306.64 | 66.31 | 0.000 | `1.554 mm` |
| `ribbon_cantilever.stl` | Unspooled magnetic tape loop (`r_bore=0.95mm` TIG teardrop) | `charcoal-slate` | 8.57 | 62.02 | 9.76 | 0.000 | `1.937 mm` |
| `headphone_arch.stl` | Overhead Walkman headband arch | `charcoal-slate` | 5.02 | 42.08 | 6.22 | 0.000 | `3.141 mm` |
| `mixtape_cassette_faceplate.stl` | C-90 cassette faceplate w/ twin spoked reel cutouts | `charcoal-slate` | 1.95 | 24.66 | 2.42 | 0.000 | `1.791 mm` |
| `mixtape_body_shell.stl` | Slimmed cassette player shell, acoustic louvers & puck bay | `matte-cream` | 95.62 | 186.40 | 42.34 | 0.000 | `2.018 mm` |
| `cassette_glow_window.stl` | Frosted translucent optical diffuser pane | `matte-cream` | 2.17 | 22.48 | 2.69 | 0.000 | `2.196 mm` |
| `bayonet_puck_door.stl` | 3-spline rear puck retainer door (`-0.13..+0.02mm` crush) | `matte-cream` | 6.48 | 34.77 | 5.79 | 0.000 | `2.620 mm` |
| `mixtape_custom_plaque.stl` | `SIDE A` underside keepsake plaque | `matte-cream` | 0.52 | 4.92 | 0.65 | 0.000 | `2.353 mm` |
| `mixtape_coral_cassette.stl` | 4-up Breakaway Pinch-Sprue (`4×` keys + `8×` earpads) | `coral-red` | 19.98 | 146.45 | 23.01 (`5.75`/u) | 0.000 | `1.549 mm` |
| `mixtape_play_keys.stl` | Express By-Object 1-up key block (`master`) | `coral-red` | 0.71 | 7.63 | 0.00 (in cassette) | 0.000 | `1.599 mm` |
| `orders/mixtape_*.stl` (×3) | `BLR-98`, `LO-FI`, `SHANTI` custom plaques | `matte-cream` | 0.52 ea | 4.92 ea | 0.65 ea | 0.000 | `2.353 mm` |

- **Mechanical & Balance Verification:** `ER308L 1.60 × 90 mm 304 SS TIG` (`91.7 g` measured head mass + puck + hw, `18.26 N·mm`, `45.42 MPa` -> **`4.51× SF`** vs `205 MPa` yield, **`0.0 mm` 40°C creep**, `0.794 mm < 0.80 mm` elastic sag); **`275.2 g`** total assembled mass, **`42.7°` tip angle** (`49.81 mm` rim margin inside Chalice `Z=0` desk foot `[-51.8, +61.0]`), **`8/8`** tolerance stack PASS.

---

## 3. Unit Economics (`Rs 1,999` Standard / `Rs 2,299` Custom Plaque)
- **PLA & Print Time:** **`141.93 g`** Green's `0.20 mm` (`-20.81 g` vs `v1.1`; `117.3 g` single-unit `stl_scanner`) · **`6.56 hr` amortized** (`32.83 hr` 6-plate cycle @ `22.0 g/h`; `7.53 hr` empirical upper bound).
- **Combined BOM + Carton:** **`₹194.00`** (`₹48` Acacia + `₹24` 3×16mm balls + `₹22` ER308L TIG & NTAG215 + `₹52` USB-C `2200K` puck + `₹48` `159×149×99 mm` box & EPE).
- **Shipped Net Margin (post-18% GST, 4% RTO, 2.36% PG, labor & fail tax):** **`₹865.41 (51.1%)` at `₹1,999`** | **`₹1,082.14 (55.5%)` at `₹2,299`** | **`₹131.9 / printer-hr`** (`+21%` vs `v1.1` `₹109.0/hr`).

---

## 4. Pending Physical Bambu Lab A1 Validation (`-12.0` Reserve Held)
First physical Bambu Lab A1 6-plate print, `ER308L` slip fit + C-90 faceplate snap fit, `72 hr @ 40°C` creep check, frosted spoked-reel `2200K` lux measurement, `NTAG215` Spotify NFC tap check, and `1 m` concrete drop test in the `159 × 149 × 99 mm` (`0.480 kg`) EPE carton.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `mixtape_ribbon_lamp_a1_plates.3mf` (3 single-unit color plates (9 lamp parts, 0 supports); removed mass-production/automation/orders clutter).
