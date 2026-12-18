# Disk Refresh & Bit-Rot Verifier (`disk_refresh`)

A standalone, zero-install Windows tool (`disk_refresh.exe` + `Refresh-Disk.bat`) that performs a **strictly read-only sequential read & SHA-256 verification pass** across any external or internal **SSD, HDD, USB drive, or SD card**.

## Safety Guarantee (Zero Bytes Written to Target Drives)
- Every file on your scanned SSD/HDD is opened strictly read-only (`os.Open` / `GENERIC_READ`).
- The tool never creates, deletes, renames, or modifies any file or metadata on the scanned drive — it even refuses to write manifests if you accidentally point `-manifest-dir` inside the target drive.
- Hash manifests (`vol_<SERIAL>.csv`), `drives_index.json`, and `refresh_history.log` are stored **on your Windows laptop** in a `manifests/` folder right next to `disk_refresh.exe`, keyed by each drive's Windows Volume Serial Number.

## How to Use on Windows
1. Copy the `dist/` folder (`disk_refresh.exe` and `Refresh-Disk.bat`) onto a folder on your Windows laptop (e.g., `C:\Tools\DiskRefresh\`).
2. Plug in any SSD, HDD, USB drive, or SD card.
3. Double-click **`Refresh-Disk.bat`** (or drag-and-drop a drive/folder onto it).
   - *First-run Windows SmartScreen note:* Because `disk_refresh.exe` is self-compiled and unsigned, Windows may show *"Windows protected your PC"* once — click **More info → Run anyway**.
4. Pick a drive number (`2`), multiple drives (`2,3`), a drive letter (`E`), or `ext` (all non-OS drives).
5. When finished, use Windows **Safely Remove Hardware / Eject** before unplugging (especially important for `exFAT` drives, which have no filesystem journal).

## What It Checks
- **First run on a drive:** Reads every file sequentially in 4 MiB chunks (gentle on HDD heads, saturates USB 10 Gbps SSDs) and saves SHA-256 hashes locally in `manifests/vol_<SERIAL>.csv`.
- **Subsequent runs (every 6–12 months for SSDs, 1–2 years for HDDs):**
  - Triggers controller ECC check & NAND/sector reallocation on any drifting blocks.
  - Compares live SHA-256 against the previous baseline:
    - Same size + same timestamp + same SHA-256 → **Verified OK**
    - Size or timestamp changed → **Modified** (updates hash)
    - **Same size + same timestamp + different SHA-256** → flags **`CORRUPTED / BIT-ROT`** and preserves the original expected hash so evidence isn't overwritten.
  - Shows a list of **previously refreshed offline drives** on startup so you can see if a drive sitting in a drawer is overdue.

## CLI Flags (Optional)
```bat
disk_refresh.exe                          :: Interactive drive picker menu
disk_refresh.exe -path E:\                :: Scan E:\ directly
disk_refresh.exe -path E:\ -no-hash       :: Pure sequential read pass (no SHA-256, no manifest)
disk_refresh.exe -path E:\ -no-manifest   :: Read + hash without reading/writing any manifest files
disk_refresh.exe -manifest-dir D:\Logs    :: Custom local manifest folder on your PC
```

## Recommended Refresh Cadence
- **SSDs (NVMe / SATA / USB flash / SD cards):** Every **6–12 months** (fresh `0%`-wear SSDs hold charge for years at room temp; store cool and dry).
- **HDDs:** Every **1–2 years** (magnetic media holds data for decades; the scan checks for weak sectors and keeps bearings lubricated).

## Rebuilding From Source (on Linux/Cloudtop)
```bash
./build.sh
```
