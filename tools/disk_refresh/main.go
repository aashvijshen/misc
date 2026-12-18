// disk_refresh performs a strictly read-only sequential read & SHA-256 integrity
// pass across any SSD, HDD, USB drive, or SD card on Windows.
//
// Zero bytes are ever written to the scanned drive: hash manifests and refresh
// history are stored locally next to the executable (in ./manifests/), keyed by
// each volume's Windows Volume Serial Number.
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/csv"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"
)

const (
	appVersion      = "1.0.0"
	readBufferBytes = 4 * 1024 * 1024 // 4 MiB sequential read buffer
)

var skippedRootDirs = map[string]bool{
	"$recycle.bin":              true,
	"system volume information": true,
	"$winreagent":               true,
	"recovery":                  true,
	"config.msi":                true,
	"found.000":                 true,
}

type DriveInfo struct {
	Root         string `json:"root"`
	Letter       string `json:"letter"`
	Label        string `json:"label"`
	FileSystem   string `json:"file_system"`
	VolumeSerial string `json:"volume_serial"`
	DriveType    string `json:"drive_type"`
	TotalBytes   uint64 `json:"total_bytes"`
	UsedBytes    uint64 `json:"used_bytes"`
	IsSystem     bool   `json:"is_system"`
}

type ManifestEntry struct {
	RelPath         string
	Size            int64
	ModTimeUnixNano int64
	SHA256          string
}

type DriveHistoryRecord struct {
	VolumeSerial  string `json:"volume_serial"`
	Label         string `json:"label"`
	LastRoot      string `json:"last_root"`
	FileSystem    string `json:"file_system"`
	LastScanUTC   string `json:"last_scan_utc"`
	FilesRead     int    `json:"files_read"`
	BytesRead     int64  `json:"bytes_read"`
	Corrupted     int    `json:"corrupted"`
	ReadErrors    int    `json:"read_errors"`
	DurationSec   float64 `json:"duration_sec"`
	AvgMBPerSec   float64 `json:"avg_mb_per_sec"`
}

type ScanOptions struct {
	TargetPath  string
	ManifestDir string
	NoManifest  bool
	NoHash      bool
	Quiet       bool
}

type CorruptRecord struct {
	RelPath      string
	ExpectedHash string
	ActualHash   string
}

type ReadErrRecord struct {
	RelPath string
	Err     string
}

type ScanSummary struct {
	Volume        DriveInfo
	TargetPath    string
	ManifestPath  string
	FilesScanned  int
	BytesRead     int64
	VerifiedOK    int
	NewFiles      int
	ModifiedFiles int
	RemovedFiles  int
	SkippedItems  int
	Corrupted     []CorruptRecord
	ReadErrors    []ReadErrRecord
	Duration      time.Duration
	ManifestSaved bool
}

func (s *ScanSummary) AvgMBPerSec() float64 {
	sec := s.Duration.Seconds()
	if sec <= 0 {
		return 0
	}
	return (float64(s.BytesRead) / (1024.0 * 1024.0)) / sec
}

func (s *ScanSummary) HasProblems() bool {
	return len(s.Corrupted) > 0 || len(s.ReadErrors) > 0
}

func defaultManifestDir() string {
	exe, err := os.Executable()
	if err != nil {
		return "manifests"
	}
	return filepath.Join(filepath.Dir(exe), "manifests")
}

func sanitizeFilename(s string) string {
	var b strings.Builder
	for _, r := range s {
		if (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') || (r >= '0' && r <= '9') || r == '-' || r == '_' {
			b.WriteRune(r)
		} else {
			b.WriteByte('_')
		}
	}
	out := strings.Trim(b.String(), "_")
	if out == "" {
		return "drive"
	}
	return out
}

func isPathInside(child, parent string) bool {
	cAbs, err1 := filepath.Abs(child)
	pAbs, err2 := filepath.Abs(parent)
	if err1 != nil || err2 != nil {
		return false
	}
	rel, err := filepath.Rel(pAbs, cAbs)
	if err != nil {
		return false
	}
	return rel == "." || (!strings.HasPrefix(rel, "..") && rel != "..")
}

func loadManifest(path string) (map[string]ManifestEntry, error) {
	entries := make(map[string]ManifestEntry)
	f, err := os.Open(path)
	if err != nil {
		if errors.Is(err, os.ErrNotExist) {
			return entries, nil
		}
		return nil, err
	}
	defer f.Close()

	r := csv.NewReader(f)
	rows, err := r.ReadAll()
	if err != nil {
		return nil, err
	}
	for i, row := range rows {
		if i == 0 && len(row) >= 4 && row[0] == "rel_path" {
			continue
		}
		if len(row) < 4 {
			continue
		}
		sz, err1 := strconv.ParseInt(row[1], 10, 64)
		mt, err2 := strconv.ParseInt(row[2], 10, 64)
		if err1 != nil || err2 != nil {
			continue
		}
		entries[row[0]] = ManifestEntry{
			RelPath:         row[0],
			Size:            sz,
			ModTimeUnixNano: mt,
			SHA256:          row[3],
		}
	}
	return entries, nil
}

func saveManifestAtomic(path string, entries map[string]ManifestEntry) error {
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		return err
	}
	tmp := path + ".tmp"
	f, err := os.Create(tmp)
	if err != nil {
		return err
	}
	w := csv.NewWriter(f)
	if err := w.Write([]string{"rel_path", "size_bytes", "mtime_unix_nano", "sha256"}); err != nil {
		f.Close()
		os.Remove(tmp)
		return err
	}
	keys := make([]string, 0, len(entries))
	for k := range entries {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, k := range keys {
		e := entries[k]
		row := []string{
			e.RelPath,
			strconv.FormatInt(e.Size, 10),
			strconv.FormatInt(e.ModTimeUnixNano, 10),
			e.SHA256,
		}
		if err := w.Write(row); err != nil {
			f.Close()
			os.Remove(tmp)
			return err
		}
	}
	w.Flush()
	if err := w.Error(); err != nil {
		f.Close()
		os.Remove(tmp)
		return err
	}
	if err := f.Sync(); err != nil {
		f.Close()
		os.Remove(tmp)
		return err
	}
	if err := f.Close(); err != nil {
		os.Remove(tmp)
		return err
	}
	return os.Rename(tmp, path)
}

func loadDriveIndex(manifestDir string) map[string]DriveHistoryRecord {
	idx := make(map[string]DriveHistoryRecord)
	raw, err := os.ReadFile(filepath.Join(manifestDir, "drives_index.json"))
	if err != nil {
		return idx
	}
	_ = json.Unmarshal(raw, &idx)
	return idx
}

func saveDriveIndexAndLog(manifestDir string, sum *ScanSummary) error {
	if err := os.MkdirAll(manifestDir, 0o755); err != nil {
		return err
	}
	nowUTC := time.Now().UTC().Format(time.RFC3339)
	rec := DriveHistoryRecord{
		VolumeSerial: sum.Volume.VolumeSerial,
		Label:        sum.Volume.Label,
		LastRoot:     sum.TargetPath,
		FileSystem:   sum.Volume.FileSystem,
		LastScanUTC:  nowUTC,
		FilesRead:    sum.FilesScanned,
		BytesRead:    sum.BytesRead,
		Corrupted:    len(sum.Corrupted),
		ReadErrors:   len(sum.ReadErrors),
		DurationSec:  float64(int(sum.Duration.Seconds()*10)) / 10.0,
		AvgMBPerSec:  float64(int(sum.AvgMBPerSec()*10)) / 10.0,
	}

	idx := loadDriveIndex(manifestDir)
	idx[sum.Volume.VolumeSerial] = rec
	data, err := json.MarshalIndent(idx, "", "  ")
	if err != nil {
		return err
	}
	idxPath := filepath.Join(manifestDir, "drives_index.json")
	tmp := idxPath + ".tmp"
	if err := os.WriteFile(tmp, append(data, '\n'), 0o644); err != nil {
		return err
	}
	if err := os.Rename(tmp, idxPath); err != nil {
		return err
	}

	logPath := filepath.Join(manifestDir, "refresh_history.log")
	lf, err := os.OpenFile(logPath, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644)
	if err != nil {
		return err
	}
	defer lf.Close()
	status := "OK"
	if sum.HasProblems() {
		status = fmt.Sprintf("ALERT(corrupted=%d,read_errors=%d)", len(sum.Corrupted), len(sum.ReadErrors))
	}
	_, err = fmt.Fprintf(
		lf,
		"%s | vol=%s | label=%q | path=%s | files=%d | read=%s | %.1f MB/s | verified=%d new=%d mod=%d rm=%d | %s\n",
		nowUTC, sum.Volume.VolumeSerial, sum.Volume.Label, sum.TargetPath,
		sum.FilesScanned, humanBytes(uint64(sum.BytesRead)), sum.AvgMBPerSec(),
		sum.VerifiedOK, sum.NewFiles, sum.ModifiedFiles, sum.RemovedFiles, status,
	)
	return err
}

func normalizeTargetPath(p string) string {
	p = strings.TrimSpace(p)
	p = strings.Trim(p, `"`)
	if len(p) == 1 && ((p[0] >= 'a' && p[0] <= 'z') || (p[0] >= 'A' && p[0] <= 'Z')) {
		return strings.ToUpper(p) + `:\`
	}
	if len(p) == 2 && p[1] == ':' {
		return strings.ToUpper(p) + `\`
	}
	return p
}

func resolveVolumeInfo(targetPath string) DriveInfo {
	volRoot := filepath.VolumeName(targetPath)
	if volRoot != "" {
		if info, ok := inspectVolume(volRoot + `\`); ok {
			return info
		}
	}
	info, _ := inspectVolume(targetPath)
	return info
}

func runScan(opts ScanOptions, out io.Writer) (*ScanSummary, error) {
	target := normalizeTargetPath(opts.TargetPath)
	st, err := os.Stat(target)
	if err != nil {
		return nil, fmt.Errorf("cannot access %q: %w", target, err)
	}
	if !st.IsDir() {
		return nil, fmt.Errorf("%q is not a directory or drive root", target)
	}

	vol := resolveVolumeInfo(target)
	sum := &ScanSummary{
		Volume:     vol,
		TargetPath: target,
	}

	// Enforce Option A guarantee: never write manifests inside the target drive!
	saveManifest := !opts.NoManifest && !opts.NoHash
	if saveManifest && isPathInside(opts.ManifestDir, target) {
		fmt.Fprintf(out, "[INFO] Manifest directory (%s) is inside target drive %s; skipping manifest write to guarantee 0 bytes written to target drive.\n", opts.ManifestDir, target)
		saveManifest = false
	}

	var prevManifest map[string]ManifestEntry
	var manifestPath string
	if !opts.NoManifest && !opts.NoHash {
		manifestName := fmt.Sprintf("vol_%s.csv", sanitizeFilename(vol.VolumeSerial))
		manifestPath = filepath.Join(opts.ManifestDir, manifestName)
		sum.ManifestPath = manifestPath
		prevManifest, err = loadManifest(manifestPath)
		if err != nil {
			return nil, fmt.Errorf("failed reading previous manifest %s: %w", manifestPath, err)
		}
	} else {
		prevManifest = make(map[string]ManifestEntry)
	}

	nextManifest := make(map[string]ManifestEntry, len(prevManifest))
	seen := make(map[string]bool, len(prevManifest))
	buf := make([]byte, readBufferBytes)
	start := time.Now()
	lastProgress := time.Time{}

	if !opts.Quiet {
		mode := "Read-Only + SHA-256 Verify"
		if opts.NoHash {
			mode = "Read-Only Sequential Scrub (no hash)"
		} else if !saveManifest {
			mode = "Read-Only + SHA-256 Verify (no manifest write)"
		}
		fmt.Fprintf(out, "\nScanning : %s (Label: %s | FS: %s | Vol: %s)\n", target, vol.Label, vol.FileSystem, vol.VolumeSerial)
		fmt.Fprintf(out, "Mode     : %s (STRICTLY 0 BYTES WRITTEN TO TARGET)\n", mode)
		if len(prevManifest) > 0 {
			fmt.Fprintf(out, "Baseline : Loaded %d previously recorded file hashes from %s\n", len(prevManifest), manifestPath)
		} else if !opts.NoHash {
			fmt.Fprintf(out, "Baseline : First scan for this volume (recording initial SHA-256 hashes locally)\n")
		}
		fmt.Fprintln(out, "--------------------------------------------------------------------------------")
	}

	walkErr := filepath.WalkDir(target, func(fullPath string, d fs.DirEntry, err error) error {
		if err != nil {
			rel, _ := filepath.Rel(target, fullPath)
			sum.ReadErrors = append(sum.ReadErrors, ReadErrRecord{RelPath: filepath.ToSlash(rel), Err: err.Error()})
			return nil
		}
		if fullPath == target {
			return nil
		}
		rel, err := filepath.Rel(target, fullPath)
		if err != nil {
			return nil
		}
		relSlash := filepath.ToSlash(rel)

		// Skip system folders at the root of the target drive.
		if d.IsDir() {
			if !strings.Contains(relSlash, "/") && skippedRootDirs[strings.ToLower(d.Name())] {
				sum.SkippedItems++
				return filepath.SkipDir
			}
			// Never follow directory symlinks / junctions.
			if d.Type()&fs.ModeSymlink != 0 {
				sum.SkippedItems++
				return filepath.SkipDir
			}
			return nil
		}

		// Skip non-regular files (symlinks, named pipes, devices).
		if !d.Type().IsRegular() {
			sum.SkippedItems++
			return nil
		}

		info, err := d.Info()
		if err != nil {
			sum.ReadErrors = append(sum.ReadErrors, ReadErrRecord{RelPath: relSlash, Err: err.Error()})
			return nil
		}

		// Open strictly READ-ONLY.
		f, err := os.Open(fullPath)
		if err != nil {
			sum.ReadErrors = append(sum.ReadErrors, ReadErrRecord{RelPath: relSlash, Err: err.Error()})
			return nil
		}

		var n int64
		var hashHex string
		if opts.NoHash {
			n, err = io.CopyBuffer(io.Discard, f, buf)
		} else {
			h := sha256.New()
			n, err = io.CopyBuffer(h, f, buf)
			if err == nil {
				hashHex = hex.EncodeToString(h.Sum(nil))
			}
		}
		closeErr := f.Close()
		if err != nil {
			sum.ReadErrors = append(sum.ReadErrors, ReadErrRecord{RelPath: relSlash, Err: err.Error()})
			return nil
		}
		if closeErr != nil {
			sum.ReadErrors = append(sum.ReadErrors, ReadErrRecord{RelPath: relSlash, Err: closeErr.Error()})
			return nil
		}

		sum.FilesScanned++
		sum.BytesRead += n
		seen[relSlash] = true

		if !opts.NoHash {
			mtimeNano := info.ModTime().UTC().UnixNano()
			prev, existed := prevManifest[relSlash]
			if !existed {
				sum.NewFiles++
				nextManifest[relSlash] = ManifestEntry{
					RelPath:         relSlash,
					Size:            info.Size(),
					ModTimeUnixNano: mtimeNano,
					SHA256:          hashHex,
				}
			} else if prev.Size == info.Size() && prev.ModTimeUnixNano == mtimeNano {
				if prev.SHA256 == hashHex {
					sum.VerifiedOK++
					nextManifest[relSlash] = prev
				} else {
					// Silent bit-rot! Preserve the original expected hash in the manifest so evidence isn't overwritten.
					sum.Corrupted = append(sum.Corrupted, CorruptRecord{
						RelPath:      relSlash,
						ExpectedHash: prev.SHA256,
						ActualHash:   hashHex,
					})
					nextManifest[relSlash] = prev
					if !opts.Quiet {
						fmt.Fprintf(out, "\n[!! CORRUPTED / BIT-ROT !!] %s\n  expected: %s\n  actual  : %s\n", relSlash, prev.SHA256, hashHex)
					}
				}
			} else {
				sum.ModifiedFiles++
				nextManifest[relSlash] = ManifestEntry{
					RelPath:         relSlash,
					Size:            info.Size(),
					ModTimeUnixNano: mtimeNano,
					SHA256:          hashHex,
				}
			}
		}

		if !opts.Quiet && time.Since(lastProgress) >= 250*time.Millisecond {
			lastProgress = time.Now()
			elapsed := time.Since(start).Seconds()
			mbps := 0.0
			if elapsed > 0 {
				mbps = (float64(sum.BytesRead) / (1024 * 1024)) / elapsed
			}
			short := relSlash
			if len(short) > 38 {
				short = "..." + short[len(short)-35:]
			}
			fmt.Fprintf(out, "\r  Read %6d files | %10s | %6.1f MB/s | %-38s", sum.FilesScanned, humanBytes(uint64(sum.BytesRead)), mbps, short)
		}
		return nil
	})
	if walkErr != nil {
		return nil, walkErr
	}

	for rel := range prevManifest {
		if !seen[rel] {
			sum.RemovedFiles++
		}
	}
	sum.Duration = time.Since(start)

	if !opts.Quiet {
		fmt.Fprintln(out)
	}

	if saveManifest {
		if err := saveManifestAtomic(manifestPath, nextManifest); err != nil {
			return sum, fmt.Errorf("scan finished, but failed saving local manifest %s: %w", manifestPath, err)
		}
		if err := saveDriveIndexAndLog(opts.ManifestDir, sum); err != nil {
			fmt.Fprintf(out, "[WARN] Could not update refresh history log: %v\n", err)
		}
		sum.ManifestSaved = true
	}

	return sum, nil
}

func printSummary(out io.Writer, sum *ScanSummary) {
	fmt.Fprintln(out, "================================================================================")
	fmt.Fprintf(out, "  Refresh Complete : %s (%s | Vol %s)\n", sum.TargetPath, sum.Volume.Label, sum.Volume.VolumeSerial)
	fmt.Fprintln(out, "--------------------------------------------------------------------------------")
	fmt.Fprintf(out, "  Files Read       : %d (skipped system/special: %d)\n", sum.FilesScanned, sum.SkippedItems)
	fmt.Fprintf(out, "  Data Read        : %s in %s (%.1f MB/s)\n", humanBytes(uint64(sum.BytesRead)), sum.Duration.Round(100*time.Millisecond), sum.AvgMBPerSec())
	fmt.Fprintf(out, "  Integrity        : Verified OK=%d | New=%d | Modified=%d | Removed=%d\n", sum.VerifiedOK, sum.NewFiles, sum.ModifiedFiles, sum.RemovedFiles)
	fmt.Fprintf(out, "  CORRUPTED        : %d\n", len(sum.Corrupted))
	fmt.Fprintf(out, "  READ ERRORS      : %d\n", len(sum.ReadErrors))
	if sum.ManifestSaved {
		fmt.Fprintf(out, "  Local Manifest   : %s\n", sum.ManifestPath)
	}
	if len(sum.Corrupted) > 0 {
		fmt.Fprintln(out, "\n  [!] CORRUPTED FILES (same size & timestamp, different SHA-256):")
		for _, c := range sum.Corrupted {
			fmt.Fprintf(out, "      - %s\n", c.RelPath)
		}
	}
	if len(sum.ReadErrors) > 0 {
		fmt.Fprintln(out, "\n  [!] READ ERRORS (possible failing blocks/media):")
		for _, e := range sum.ReadErrors {
			fmt.Fprintf(out, "      - %s (%s)\n", e.RelPath, e.Err)
		}
	}
	fmt.Fprintln(out, "--------------------------------------------------------------------------------")
	if sum.HasProblems() {
		fmt.Fprintln(out, "  RESULT: ATTENTION REQUIRED (corrupted files or read errors detected!)")
	} else {
		fmt.Fprintln(out, "  RESULT: ALL CLEAN (0 bytes written to target drive; remember to Safely Eject!)")
	}
	fmt.Fprintln(out, "================================================================================")
}

func humanBytes(b uint64) string {
	const unit = 1024
	if b < unit {
		return fmt.Sprintf("%d B", b)
	}
	div, exp := uint64(unit), 0
	for n := b / unit; n >= unit && exp < 4; n /= unit {
		div *= unit
		exp++
	}
	suffixes := []string{"KiB", "MiB", "GiB", "TiB", "PiB"}
	return fmt.Sprintf("%.2f %s", float64(b)/float64(div), suffixes[exp])
}

func formatAge(isoUTC string) string {
	t, err := time.Parse(time.RFC3339, isoUTC)
	if err != nil {
		return "unknown"
	}
	days := int(time.Since(t).Hours() / 24)
	return fmt.Sprintf("%s (%dd ago)", t.Local().Format("2006-01-02"), days)
}

func interactiveSelectTargets(manifestDir string) []string {
	drives := listDrives()
	idx := loadDriveIndex(manifestDir)

	fmt.Println("================================================================================")
	fmt.Printf("  Disk Refresh & Bit-Rot Verifier v%s (Strictly Read-Only on Target Drives)\n", appVersion)
	fmt.Println("================================================================================")
	if len(drives) == 0 {
		fmt.Println("No mounted drives detected automatically.")
		fmt.Print("Enter a drive letter or folder path to scan (or 'q' to quit): ")
		reader := bufio.NewReader(os.Stdin)
		line, _ := reader.ReadString('\n')
		line = strings.TrimSpace(line)
		if line == "" || strings.EqualFold(line, "q") {
			return nil
		}
		return []string{normalizeTargetPath(line)}
	}

	fmt.Printf("\n%-4s %-5s %-16s %-7s %-10s %-19s %-11s %s\n", "#", "DRV", "LABEL", "FS", "TYPE", "USED / TOTAL", "VOL SERIAL", "LAST REFRESH")
	fmt.Println(strings.Repeat("-", 96))

	connectedSerials := make(map[string]bool)
	for i, d := range drives {
		connectedSerials[d.VolumeSerial] = true
		tag := d.DriveType
		if d.IsSystem {
			tag += "(OS)"
		}
		last := "never"
		if h, ok := idx[d.VolumeSerial]; ok {
			last = formatAge(h.LastScanUTC)
		}
		capStr := fmt.Sprintf("%s / %s", humanBytes(d.UsedBytes), humanBytes(d.TotalBytes))
		label := d.Label
		if len(label) > 16 {
			label = label[:16]
		}
		fmt.Printf("[%2d] %-5s %-16s %-7s %-10s %-19s %-11s %s\n",
			i+1, d.Root, label, d.FileSystem, tag, capStr, d.VolumeSerial, last)
	}

	// Show offline drives previously scanned so the user knows if any drawer drive is overdue.
	var offline []DriveHistoryRecord
	for ser, h := range idx {
		if !connectedSerials[ser] {
			offline = append(offline, h)
		}
	}
	if len(offline) > 0 {
		sort.Slice(offline, func(i, j int) bool { return offline[i].LastScanUTC < offline[j].LastScanUTC })
		fmt.Println("\nPreviously refreshed drives (not currently connected):")
		for _, h := range offline {
			fmt.Printf("  - %-16s (Vol %s) | last refreshed: %s\n", h.Label, h.VolumeSerial, formatAge(h.LastScanUTC))
		}
	}

	fmt.Println("\nSelect drive(s): number (e.g. 2 or 2,3), letter (e.g. E), 'ext' (all non-OS drives), or 'q' to quit:")
	fmt.Print("> ")
	reader := bufio.NewReader(os.Stdin)
	line, _ := reader.ReadString('\n')
	line = strings.TrimSpace(line)
	if line == "" || strings.EqualFold(line, "q") {
		return nil
	}

	if strings.EqualFold(line, "ext") || strings.EqualFold(line, "all") {
		var targets []string
		for _, d := range drives {
			if strings.EqualFold(line, "ext") && d.IsSystem {
				continue
			}
			targets = append(targets, d.Root)
		}
		return targets
	}

	var targets []string
	for _, tok := range strings.Split(line, ",") {
		tok = strings.TrimSpace(tok)
		if tok == "" {
			continue
		}
		if n, err := strconv.Atoi(tok); err == nil && n >= 1 && n <= len(drives) {
			targets = append(targets, drives[n-1].Root)
			continue
		}
		targets = append(targets, normalizeTargetPath(tok))
	}
	return targets
}

func main() {
	pathFlag := flag.String("path", "", "Drive letter or folder path to scan (e.g. E:\\). If omitted, opens interactive drive menu.")
	manifestDirFlag := flag.String("manifest-dir", defaultManifestDir(), "Local folder on your PC for SHA-256 manifests and refresh logs (never written to target drive).")
	noManifestFlag := flag.Bool("no-manifest", false, "Do not read or write any manifest/history files anywhere.")
	noHashFlag := flag.Bool("no-hash", false, "Pure sequential read pass without SHA-256 hashing.")
	flag.Parse()

	var targets []string
	if *pathFlag != "" {
		targets = []string{normalizeTargetPath(*pathFlag)}
	} else if flag.NArg() > 0 {
		for _, a := range flag.Args() {
			targets = append(targets, normalizeTargetPath(a))
		}
	} else {
		targets = interactiveSelectTargets(*manifestDirFlag)
	}

	if len(targets) == 0 {
		fmt.Println("No drives selected. Exiting.")
		return
	}

	anyProblems := false
	for _, t := range targets {
		sum, err := runScan(ScanOptions{
			TargetPath:  t,
			ManifestDir: *manifestDirFlag,
			NoManifest:  *noManifestFlag,
			NoHash:      *noHashFlag,
		}, os.Stdout)
		if err != nil {
			fmt.Fprintf(os.Stderr, "\n[ERROR] %v\n", err)
			anyProblems = true
			continue
		}
		printSummary(os.Stdout, sum)
		if sum.HasProblems() {
			anyProblems = true
		}
	}

	if anyProblems {
		os.Exit(2)
	}
}
