# Project: Heritage Kempegowda Gopura BBMP Arch Signboard (`bbmp_signboard`)

## 1. Goal & Requirements
- **Purpose**: A palm-sized (`96.00 × 60.50 × 14.80 mm`, `~11.8 g` PLA), slender, 1:1 photometrically calibrated desktop miniature of the iconic **Bengaluru Heritage Kempegowda *Gopura* Red-and-Yellow BBMP Street Arch** (matching [`original.webp`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/original.webp)).
- **Direct 3D-Printed Bold Signboard Letters (No AMS & No Paper Insert Required)**:
  - The custom single-word Kannada or English sign (default: **`ಬೆಂಗಳೂರು`**) is shaped via HarfBuzz (`uharfbuzz` + `fontTools` + `shapely`), thickened with **parametric round-join outward bolding (`+0.14 mm` default, ~`1.58 mm` mean stroke width = `~3.8` walls @ `0.42 mm`)** plus a **Smart Counter-Hole Guard** (`>= 0.88 mm` inner openings), and Boolean-fused **`+1.25 mm` proud (`Z = 5.45 mm`)** directly onto the solid yellow signboard plate of [`arch_signboard.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/arch_signboard.stl).
  - Because [`arch_signboard.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/arch_signboard.stl) prints flat on `Z = 0` in Bright Yellow PLA with **zero supports** and the bold letters stand highest on the center board (`+1.25 mm`, proud of even the `+1.10 mm` red arch border), coloring the letters without an AMS takes seconds using a black acrylic paint marker across the raised flat letter tops!
- **Filament Match**: Uses **Bright Yellow PLA** (`arch_signboard.stl` + `pedestal_feet.stl`) and **Traffic Red PLA** (`pillar_flutes_red.stl` + raised red arch/Gopura relief).
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, textured PEI plate, **zero supports required** across all 3 part plates).

---

## 2. Component Breakdown & Verified Mesh Audit (Iteration 3.0)

*(All individual sliceable part STLs are pre-oriented flat on `Z = 0` with zero supports; `model.stl` / `model.FCStd` holds the upright standing assembly. `.step` omitted per [`GEMINI.md`](file:///usr/local/google/home/aashvij/playground/3d/GEMINI.md).)*

| # | Part Name | Deliverable Files | Slice Plate BBox ($X \times Y \times Z$) | Suggested PLA | Triangles | Solid Vol ($\text{mm}^3$) | Non-Manifold Edges |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **1** | **Ornate Arch, Pillars & Fused 3D Bold Letters (`ಬೆಂಗಳೂರು`)** | [`arch_signboard.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/arch_signboard.FCStd), [`arch_signboard.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/arch_signboard.stl) | $90.60 \times 58.90 \times 8.00\text{ mm}$ | **Bright Yellow** | `16,648` | `13,016.3` | **`0` (PASS)** |
| **2** | **2-Step Square Pedestal Feet (`×2`)** | [`pedestal_feet.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/pedestal_feet.FCStd), [`pedestal_feet.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/pedestal_feet.stl) | $38.80 \times 14.80 \times 5.20\text{ mm}$ | **Bright Yellow** | `88` | `1,645.0` | **`0` (PASS)** |
| **3** | **Press-In Pillar Flutes (`×2`)** | [`pillar_flutes_red.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/pillar_flutes_red.FCStd), [`pillar_flutes_red.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/pillar_flutes_red.stl) | $8.80 \times 29.20 \times 1.10\text{ mm}$ | **Traffic Red** | `680` | `114.1` | **`0` (PASS)** |
| **Asm** | **Standing Full Assembly** | [`model.FCStd`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/model.FCStd), [`model.stl`](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/model.stl) | $96.00 \times 14.80 \times 60.50\text{ mm}$ | *(Multi-Part)* | `17,416` | `14,775.4` | **`0` (PASS)** |

---

## 3. Parametric Design Variables & Tolerances

| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `TOTAL_W × TOTAL_H` | `96.00 × 60.50 mm` | Compact palm-sized collectible matching the exact `1.588` aspect ratio of `original.webp` |
| `WEB_Z` | `4.20 mm` | Continuous solid cast-iron signplate thickness (no recessed paper-insert seam) |
| `MID_RELIEF_Z` / `RED_TRIM_Z` | `4.80 mm` / `5.30 mm` | `+0.60 mm` scroll volutes & crescent; `+1.10 mm` stepped red arch border & 3-tier *Gopura* |
| `DEFAULT_LETTER_HEIGHT` | `+1.25 mm` (`Z = 5.45 mm`) | `6+` crisp layers @ `0.20 mm` standing proud of both the yellow web and red border for effortless marker coloring |
| `DEFAULT_BOLD_OFFSET` | `+0.14 mm` (`0.00–0.38 mm`) | Outward round-join vector dilation giving `~1.55–1.60 mm` mean stroke width (`~3.7` walls @ `0.42 mm`) |
| `MIN_COUNTER_RADIUS` | `0.44 mm` (`0.88 mm` dia) | Smart Counter-Hole Guard keeping all inner eyes (`ಬೆ`, `ಂ`, `ಳ`, `ರ`, `B`, `A`, `R`, `O`) wide open during slicing |
| `FIT_CLEARANCE` | `0.20 mm/side` | Snug slip-fit on pedestal mortise sockets and Traffic Red pillar flute inlays (`0.000000 mm³` collision across all 10 part pairs) |

---

## 4. Customising Any 3D-Printed Kannada or English Sign Word

### A. Launch Live 3D-Bold Browser Studio (Live Vector Preview + 1-Click STL Download)
```bash
python3 projects/bbmp_signboard/sign_customizer.py --serve 8085
# Open http://localhost:8085 -> type any Kannada/English word, adjust Boldness & Relief Height, and click "Build & Download 3D arch_signboard.stl"
```

### B. Direct CLI 3D STL Export
```bash
# Rebuild the main project files with any custom Kannada or English word:
python3 projects/bbmp_signboard/build_bbmp.py --text "ಇಂದಿರಾನಗರ"

# Or export a standalone custom arch STL without overwriting the default 'ಬೆಂಗಳೂರು' files:
python3 projects/bbmp_signboard/build_bbmp.py \
  --text "ಮಲ್ಲೇಶ್ವರಂ" \
  --bold-offset 0.14 \
  --letter-height 1.25 \
  --out-stl projects/bbmp_signboard/arch_malleshwaram.stl
```

---

## 5. Previews & Deliverables
- [3D Color Studio Render (`studio_render.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/previews/studio_render.png)
- [Standing Assembly 4-View Diagnostic (`diagnostic_views.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/previews/diagnostic_views.png)
- [Flat-on-Bed Arch Signboard Diagnostic (`diagnostic_arch_signboard.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/previews/diagnostic_arch_signboard.png)
- [Pedestal Feet Diagnostic (`diagnostic_pedestal_feet.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/previews/diagnostic_pedestal_feet.png)
- [2D Customizer Bold Vector Preview (`heritage_bengaluru_mockup.png`)](file:///usr/local/google/home/aashvij/playground/3d/projects/bbmp_signboard/inserts/heritage_bengaluru_mockup.png)

---

## 6. Iteration Log & Learnings
- **2026-11-23 — Iteration 3.0 (Direct 3D-Printed Bold Letters via HarfBuzz + Shapely)**:
  - Removed the `63.6 × 14.2 × 0.35 mm` recessed paper-insert bay so the signboard face is a continuous `4.20 mm` solid plate matching `original.webp`.
  - Built a custom HarfBuzz (`uharfbuzz`) + `fontTools` + `shapely` -> FreeCAD `Part` 3D bold text engine supporting single-word Kannada *ottakshara* shaping (`NotoSansKannada-Bold`) and heavy English fonts (`Lato-Black` / `Arial_Black`), with cluster-aware tracking (`1.65 × bold_offset`), outward round-join stroke thickening (`+0.14 mm` default -> `~1.58 mm` mean stroke = `~3.8` perimeters @ `0.42 mm`), and a Smart Counter-Hole Guard (`>= 0.88 mm` clear openings) so inner loops in `ಬೆ`, `ಂ`, `ಳ`, `ರ` never fuse shut.
  - Fused default **`ಬೆಂಗಳೂರು`** `+1.25 mm` proud (`Z = 5.45 mm`) directly onto `arch_signboard.stl` (no AMS required; zero supports; verified `0.000000 mm³` collision across all 10 part pairs and `0` non-manifold edges across all 4 STLs).
  - Upgraded `sign_customizer.py` into a live 3D-Bold Signboard Studio (`--serve 8085` + CLI) with real-time stroke/wall diagnostics and 1-click `.stl` export.
- **2026-11-18 — Iteration 2.0 (Heritage Kempegowda Arch Redesign @ `96.0 × 60.5 mm`)**:
  - Replaced Iteration 1.0 thick rectangular plaque with photometrically traced **Heritage Kempegowda *Gopura* Arch** matching `original.webp` (`96.0 × 60.5 mm`, slender `4.2 mm` signplate web, `7.6 × 7.2 mm` domed fluted pillars, 3-tier *Gopura* watchtower, crescent garland, twin Baroque scroll volutes, and separate `14.8 × 14.8 × 5.2 mm` 2-step square pedestal feet + Traffic Red pillar flute inlays).

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `bbmp_signboard_a1_plates.3mf` (2 color plates (P1 Yellow arch + 2x feet, P2 Red 2x pillar flutes, 0 supports)).
