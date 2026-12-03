# Project: big_e_paper (Modular Kiosk E-Paper Frame)

## 1. Goal & Requirements
- **Purpose**: A desktop kiosk-style photo frame for the Waveshare 7.5" e-Paper display and Raspberry Pi 3B+. Features an adjustable friction tilt hinge ($0^\circ$ to $90^\circ$) to allow setting and holding any viewing angle on a desk or counter.
- **Hardware Specs**:
  - **Screen**: Waveshare 7.5" e-Paper display (Outer glass: $170.20 \times 111.20 \times 1.18\text{ mm}$, Active area: $163.20 \times 97.92\text{ mm}$).
  - **FPC Ribbon**: Golden ribbon ($21 \times 15\text{ mm}$) exiting top-center (requires delicate strain relief, zero kinks).
  - **Electronics**: 2-piece driver HAT (adapter board + main HAT) + Raspberry Pi 3B+ ($85.0 \times 56.0\text{ mm}$).
  - **Required Ports**: Micro-USB (power), MicroSD card slot (OS updates), 4x USB-A ports, RJ45 Ethernet.
- **Target Printer**: Bambu Lab A1 (0.4 mm nozzle, textured PEI plate)
- **Target Material**: Bambu PLA Basic / Matte / Tough

## 2. Component Breakdown (Modular Kiosk Architecture)
- [x] **Module 1A: Front Photo Frame** ([frame.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/frame.FCStd), [frame.step](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/frame.step), [frame.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/frame.stl))
  - **Slim Outer Dimensions**: $181.00 \times 128.00\text{ mm}$, sleek $\approx 9.5$–$10\text{ mm}$ bezel borders, $R = 6.0\text{ mm}$ rounded corners.
  - **Snug Screen Fit & Raised Resting Shelf**: Shelf at $Y = -53.5\text{ mm}$; viewing window $161.0 \times 94.5\text{ mm}$ ($R = 2.5\text{ mm}$ corners), centering active screen.
  - **Compact Backplate Saddle ($Z \ge 4.20\text{ mm}$)**: $23.0\text{ mm}$ width, $R = 1.8\text{ mm}$ radius. Tangent to backplate surface with **0.000 mm³ slide-in collision**.
  - Continuous solid protective backplate behind the glass.
  - Dedicated top-rear recessed mounting bay ($42.0 \times 20.0\text{ mm}$) with **2x M2.5 screw bosses** anchoring the small e-paper adapter board.
  - Internal slide channel ($171.4 \times 112.0 \times 2.1\text{ mm}$) for top-loading display.
  - **Compact 4x Blind M3 Rear Bosses**: Updated to $(\pm 49.0\text{ mm}, \pm 33.0\text{ mm})$ matching the sleek corner tab pattern on the backpack.
- [x] **Module 1B: Ultra-Low-Profile Side Top Locking Cap (Print Quantity: 2)** ([top_cap.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/top_cap.FCStd), [top_cap.step](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/top_cap.step), [top_cap.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/top_cap.stl))
  - Canonical $73.5\text{ mm}$ wide slide cap ($73.50 \times 6.70 \times 4.20\text{ mm}$).
  - **Ultra-Low-Profile 1.2mm Rim**: Replaced previous bulky 10mm block with an elegant 1.2mm rim that sits cleanly on the frame top edge.
  - $5.5\text{ mm}$ insertion tongue sliding over the glass panel.
  - Discreet rear fingernail notch for easy tool-free removal.
  - Leaves the central $23.0\text{ mm}$ golden ribbon zone completely unobstructed.
- [x] **Module 2: Raspberry Pi 3B+ Backpack Enclosure (Landscape Mode)** ([backpack.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/backpack.FCStd), [backpack.step](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/backpack.step), [backpack.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/backpack.stl))
  - **Landscape Hinge Clevis**: Dual clevis lugs oriented along the **X axis** (`Vector(1, 0, 0)`), spaced at $X = \pm 11.0\text{ mm}$ with $\varnothing 5.2\text{ mm}$ M5 pivot hole for true landscape kiosk tilt.
  - **Sleek Compact Corner Tabs**: Replaced bulky rectangular wings with compact rounded corner tabs ($R = 5.5\text{ mm}$) at $(\pm 49.0\text{ mm}, \pm 33.0\text{ mm})$. Reduces overall backpack footprint from $125 \times 91\text{ mm}$ down to $109 \times 77\text{ mm}$.
  - **Micro-USB Power Port on Top Wall (+Y)**: $18.0 \times 12.0\text{ mm}$ rounded slot at $X = -31.9\text{ mm}, Z = 20.5\text{ mm}$.
  - **Completely Open USB-A / Ethernet Side**: $56.0\text{ mm}$ wide $\times 24.0\text{ mm}$ deep open bay for easy slide-in & full port access.
  - **Mating Rim Ribbon Safety Tunnel**: $30.0\text{ mm}$ wide $\times 2.5\text{ mm}$ deep recessed relief channel on top front rim.
  - **MicroSD Card Slot**: Aligned to underside of PCB at $Z = 25.0\text{ mm}$ with outer thumb scoop.
  - Asymmetrical RPi 3B+ internal standoffs ($-39.0\text{ mm}$ left offset, $+19.0\text{ mm}$ right offset).
- [x] **Module 3A: Kiosk Stand & Elliptical Base (Landscape Mode)** ([kiosk_stand.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/kiosk_stand.FCStd), [kiosk_stand.step](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/kiosk_stand.step), [kiosk_stand.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/kiosk_stand.stl))
  - Elliptical weighted desktop base ($140 \times 110\text{ mm}$) providing wide landscape stability.
  - Vertical riser pillar ($75\text{ mm}$) with rear cable routing groove.
  - **Landscape Hinge Tongue**: Tongue width ($15.6\text{ mm}$) and $\varnothing 5.2\text{ mm}$ hole oriented along the **X axis** for **0.000 mm³ collision across full 0° to 75° tilt**.
- [x] **Module 3B: M5 Friction Thumb Knob** ([thumb_knob.FCStd](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/thumb_knob.FCStd), [thumb_knob.step](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/thumb_knob.step), [thumb_knob.stl](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/thumb_knob.stl))
  - 12-flute knurled knob with captive M5 hex nut socket for tool-free tilt friction adjustment.

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `nozzle_dia` | `0.40 mm` | Standard Bambu A1 nozzle |
| `line_width` | `0.42 mm` | Default Bambu Studio outer/inner extrusion width |
| `frame_width` | `181.0 mm` | Slim profile, $\approx 9.5$–$10\text{ mm}$ bezel borders ($R=6\text{ mm}$ corners) |
| `frame_height` | `128.0 mm` | Slim vertical footprint |
| `frame_depth` | `10.22 mm` | Total front-to-back depth including mounting bosses |
| `viewing_win_w` | `161.0 mm` | Snug viewing window covers inactive screen margins |
| `viewing_win_h` | `94.5 mm` | Clean active screen visibility ($163.2 \times 97.92\text{ mm}$ active area) |
| `resting_shelf_y`| `-53.5 mm` | Raised by $2.5\text{ mm}$ to stop glass panel at perfect display center |
| `screen_slot_w` | `171.4 mm` | $170.2\text{ mm} + 1.2\text{ mm}$ clearance for smooth sliding |
| `screen_slot_h` | `112.0 mm` | $111.2\text{ mm} + 0.8\text{ mm}$ clearance |
| `screen_slot_d` | `2.10 mm` | Glass is $1.18\text{ mm}$; $+0.92\text{ mm}$ prevents glass friction/scratches |
| `backplate_t` | `2.52 mm` | Continuous solid protective backplate (6 perimeters @ 0.42mm) |
| `ribbon_saddle_w`| `23.0 mm` | Minimalist saddle width just enough for 21mm golden ribbon |
| `ribbon_saddle_r`| `1.80 mm` | Compact curved bed lip starting strictly at $Z \ge 4.20\text{ mm}$ |
| `adapter_bay` | `42.0 x 20.0 mm` | Sits at top-center rear with 2x M2.5 screw bosses |
| `ribbon_tunnel` | `30.0 x 2.5 mm` | Tunnel on backpack front rim; zero clamping force on white FFC |
| `top_cap_w` | `73.5 mm` | Canonical side cap (print 2x copies, leaving center 23mm clear) |
| `top_cap_lip_h` | `1.20 mm` | Ultra-low profile rim eliminating the jutting 10mm block |
| `boss_spacing_x` | `98.0 mm` | $X = \pm 49.0\text{ mm}$ (compact pattern) |
| `boss_spacing_y` | `66.0 mm` | $Y = \pm 33.0\text{ mm}$ (compact pattern) |
| `m3_thru_hole` | `3.60 mm` | Generous clearance for M3 screws on backpack ears |
| `m3_tap_hole` | `2.90 mm` | Direct-thread engagement in frame bosses |
| `microusb_port` | `18.0 x 12.0 mm` | Filleted slot on TOP wall (+Y) at $X=-31.9\text{ mm}, Z=20.5\text{ mm}$ |
| `sd_card_port` | `20.0 x 5.5 mm` | Filleted slot ($R=2.0\text{ mm}$), aligned to $Z=25.0\text{ mm}$ with thumb scoop |
| `usb_open_bay` | `56.0 x 24.0 mm` | Fully open right side for sliding RPi in/out & 100% port access |
| `hinge_axis` | `X-axis (Vector(1,0,0))` | True horizontal landscape tilt |
| `hinge_neck_h` | `24.0 mm` | Raised neck on stand eliminates shoulder interference |
| `clevis_lug_r` | `11.0 mm` | Lug radius on backpack provides full rotation clearance |
| `pivot_bolt` | `M5 x 35mm` | Standard bolt clamped by M5 thumb knob |

## 4. Current Status
- **Current Phase**: Iteration 2.0 Complete — Landscape Kiosk Hinge, Flush Top Cap, Compact Pod Mounting Tabs
- **Active Files**:
  - Diagnostic Previews (Vibrant Bambu Orange on Pure White `#FFFFFF`):
    - [Frame Preview](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/previews/diagnostic_views_frame.png)
    - [Top Cap Preview](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/previews/diagnostic_views_top_cap.png)
    - [Backpack Preview](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/previews/diagnostic_views_backpack.png)
    - [Kiosk Stand Preview](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/previews/diagnostic_views_kiosk_stand.png)
    - [Thumb Knob Preview](file:///usr/local/google/home/aashvij/playground/3d/projects/big_e_paper/previews/diagnostic_views_thumb_knob.png)

## 5. Iteration Log & Learnings

### Iteration 2.0 - 2026-10-10
- **Changes Made**:
  1. **Landscape Hinge Reorientation**: Reoriented backpack clevis lugs and stand tongue along the **X axis (`Vector(1, 0, 0)`)**. The kiosk now operates in true horizontal landscape orientation on the desktop ($181\text{ mm}$ wide $\times 128\text{ mm}$ tall), tilting back from $0^\circ$ to $75^\circ$.
  2. **Ultra-Low-Profile Top Cap**: Redesigned `top_cap` to replace the $10.0\text{ mm}$ tall protruding block with a sleek $1.20\text{ mm}$ low-profile rim and a discreet rear fingernail extraction notch. Bounding box is now $73.5 \times 6.7 \times 4.2\text{ mm}$, sitting seamlessly on the top edge.
  3. **Compact Pod Mounting Tabs (Option A)**: Relocated screw mounting pattern from $(\pm 55.0, \pm 38.0)$ to **$(\pm 49.0, \pm 33.0)$**. Replaced bulky rectangular wings with sleek rounded corner tabs ($R = 5.5\text{ mm}$), slimming the backpack width from $125\text{ mm}$ to $109\text{ mm}$ and height from $91\text{ mm}$ to $77\text{ mm}$.
  4. **Kinematic Assembly Simulation**: Simulated full 3D assembly across $0^\circ, 15^\circ, 30^\circ, 45^\circ, 60^\circ, 75^\circ$ tilt. Confirmed **0.000 mm³ collision throughout the entire range of motion**.

### Iteration 1.9 - 2026-10-10
- **Changes Made**:
  1. **Slim Outer Frame**: Reduced dimensions from $194 \times 135\text{ mm}$ to $181.00 \times 128.00\text{ mm}$ ($\approx 9.5$–$10\text{ mm}$ bezel borders), matching user request for sleek form factor.
  2. **Raised Bottom Shelf & Snug Window**: Raised bottom resting stop by $2.5\text{ mm}$ to $Y = -53.5\text{ mm}$ and adjusted viewing window to $161.0 \times 94.5\text{ mm}$, preventing the panel from dropping too deep and centering the active display area.
  3. **Minimalist Backplate Ribbon Saddle**: Reduced saddle to $23.0\text{ mm}$ width and $R = 1.8\text{ mm}$ radius. Kept strictly on the backplate ($Z \ge 4.20\text{ mm}$), ensuring $0.000\text{ mm}^3$ slide-in collision for the glass panel.
  4. **Canonical Top Cap**: Refactored to a single canonical `top_cap.stl` ($73.5 \times 15.0 \times 4.2\text{ mm}$, print 2x copies for left and right slots).
  5. **Kinematic Assembly Simulation**: Simulated the entire kiosk assembly across $0^\circ$–$75^\circ$ tilt. Confirmed **0.000 mm³ collision** throughout the entire range of motion.

### Iteration 1.8 - 2026-10-09
- **Changes Made**:
  1. **Backplate Ribbon Saddle**: Redesigned the curved saddle to begin strictly at $Z \ge 4.20\text{ mm}$ on the backplate surface. Verified that the glass channel ($Z \in [2.10, 4.20\text{ mm}]$) remains 100% unobstructed with **0.000 mm³ collision across the entire slide-in trajectory ($Y = 120\text{ mm}$ to $0\text{ mm}$)**.
  2. **Kinematic Assembly Simulation**: Simulated the hinge across $0^\circ, 15^\circ, 30^\circ, 45^\circ, 60^\circ, 75^\circ$ tilt. Verified **0.000 mm³ collision throughout the entire range of motion**.
  3. **Mandatory Collision Rule**: Updated `GEMINI.md` to require programmatic 3D CAD collision and trajectory simulations for all multi-part assemblies.
  4. **Git Amended & Pushed**: Updated `.gitignore` to strictly scope 3D files to `projects/`, amended the commit, and force-pushed to `git@github.com:aashvijshen/misc.git`.

### Bambu A1 `.3mf` Packaging — 2026-12-03
- Packaged native editable Bambu Studio `.3mf` via `export_3mf.py` + shared `tools/bambu_3mf_packager.py`: `big_e_paper_a1_plates.3mf` (2 plates (P1 frame + 2x top caps + thumb knob, P2 kiosk stand + backpack)).
