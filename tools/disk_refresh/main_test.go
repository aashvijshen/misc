package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func snapshotDirState(t *testing.T, root string) map[string]struct {
	size  int64
	mtime int64
} {
	t.Helper()
	state := make(map[string]struct {
		size  int64
		mtime int64
	})
	err := filepath.Walk(root, func(p string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}
		if info.IsDir() {
			return nil
		}
		rel, _ := filepath.Rel(root, p)
		state[filepath.ToSlash(rel)] = struct {
			size  int64
			mtime int64
		}{size: info.Size(), mtime: info.ModTime().UnixNano()}
		return nil
	})
	if err != nil {
		t.Fatalf("snapshotDirState failed: %v", err)
	}
	return state
}

func TestZeroWriteOnTargetAndBitRotDetection(t *testing.T) {
	targetDir := t.TempDir()
	manifestDir := t.TempDir()

	// Create sample user files + simulated Windows system folders that must be skipped.
	f1 := filepath.Join(targetDir, "photos", "trip.jpg")
	f2 := filepath.Join(targetDir, "docs", "notes.txt")
	sysFile := filepath.Join(targetDir, "System Volume Information", "WPSettings.dat")
	recFile := filepath.Join(targetDir, "$RECYCLE.BIN", "deleted.bin")

	for _, p := range []string{f1, f2, sysFile, recFile} {
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			t.Fatal(err)
		}
	}
	if err := os.WriteFile(f1, []byte("hello-photo-data-123456"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(f2, []byte("important-notes-content"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(sysFile, []byte("sys"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(recFile, []byte("trash"), 0o644); err != nil {
		t.Fatal(err)
	}

	before := snapshotDirState(t, targetDir)

	// Run 1: Initial baseline scan.
	var buf bytes.Buffer
	sum1, err := runScan(ScanOptions{TargetPath: targetDir, ManifestDir: manifestDir, Quiet: true}, &buf)
	if err != nil {
		t.Fatalf("run 1 failed: %v", err)
	}
	if sum1.FilesScanned != 2 || sum1.NewFiles != 2 || sum1.SkippedItems != 2 {
		t.Fatalf("unexpected run 1 counts: scanned=%d new=%d skipped=%d", sum1.FilesScanned, sum1.NewFiles, sum1.SkippedItems)
	}
	if !sum1.ManifestSaved || sum1.HasProblems() {
		t.Fatalf("expected clean manifest save on run 1")
	}

	// Prove ZERO files were created or modified inside targetDir.
	after1 := snapshotDirState(t, targetDir)
	if len(after1) != len(before) {
		t.Fatalf("targetDir file count changed! before=%d after=%d", len(before), len(after1))
	}
	for k, v := range before {
		if after1[k] != v {
			t.Fatalf("targetDir entry %s changed: before=%+v after=%+v", k, v, after1[k])
		}
	}

	// Run 2: Unchanged repeat scan should verify both files OK.
	sum2, err := runScan(ScanOptions{TargetPath: targetDir, ManifestDir: manifestDir, Quiet: true}, &buf)
	if err != nil {
		t.Fatalf("run 2 failed: %v", err)
	}
	if sum2.VerifiedOK != 2 || sum2.NewFiles != 0 || sum2.ModifiedFiles != 0 || sum2.HasProblems() {
		t.Fatalf("unexpected run 2 summary: %+v", sum2)
	}

	// Run 3: Intentional edit on f2 (size/mtime changes) + simulated silent 1-byte bit-rot on f1 (exact same size & mtime!).
	origF1Info, _ := os.Stat(f1)
	if err := os.WriteFile(f1, []byte("hello-photo-data-123457"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.Chtimes(f1, origF1Info.ModTime(), origF1Info.ModTime()); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(f2, []byte("important-notes-content-edited"), 0o644); err != nil {
		t.Fatal(err)
	}
	newTime := time.Now().Add(2 * time.Second)
	_ = os.Chtimes(f2, newTime, newTime)

	sum3, err := runScan(ScanOptions{TargetPath: targetDir, ManifestDir: manifestDir, Quiet: true}, &buf)
	if err != nil {
		t.Fatalf("run 3 failed: %v", err)
	}
	if sum3.ModifiedFiles != 1 {
		t.Fatalf("expected 1 modified file, got %d", sum3.ModifiedFiles)
	}
	if len(sum3.Corrupted) != 1 || sum3.Corrupted[0].RelPath != "photos/trip.jpg" {
		t.Fatalf("expected 1 corrupted file photos/trip.jpg, got %+v", sum3.Corrupted)
	}
	if !sum3.HasProblems() {
		t.Fatalf("expected HasProblems() == true")
	}

	// Run 4: Re-running must STILL flag photos/trip.jpg as corrupted (original expected hash preserved!).
	sum4, err := runScan(ScanOptions{TargetPath: targetDir, ManifestDir: manifestDir, Quiet: true}, &buf)
	if err != nil {
		t.Fatalf("run 4 failed: %v", err)
	}
	if len(sum4.Corrupted) != 1 || sum4.VerifiedOK != 1 {
		t.Fatalf("expected 1 persistent corruption + 1 verified OK, got corrupted=%d verified=%d", len(sum4.Corrupted), sum4.VerifiedOK)
	}
}

func TestManifestRefusesWritingInsideTargetDrive(t *testing.T) {
	targetDir := t.TempDir()
	f := filepath.Join(targetDir, "data.bin")
	if err := os.WriteFile(f, []byte("payload"), 0o644); err != nil {
		t.Fatal(err)
	}
	nestedManifestDir := filepath.Join(targetDir, "manifests")
	var buf bytes.Buffer
	sum, err := runScan(ScanOptions{TargetPath: targetDir, ManifestDir: nestedManifestDir, Quiet: true}, &buf)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if sum.ManifestSaved {
		t.Fatalf("must NOT save manifest inside target drive!")
	}
	if _, statErr := os.Stat(nestedManifestDir); !os.IsNotExist(statErr) {
		t.Fatalf("nested manifest dir should not have been created inside target drive")
	}
}

func TestNoHashAndNoManifestModes(t *testing.T) {
	targetDir := t.TempDir()
	manifestDir := t.TempDir()
	if err := os.WriteFile(filepath.Join(targetDir, "a.bin"), []byte("12345"), 0o644); err != nil {
		t.Fatal(err)
	}
	var buf bytes.Buffer
	sum, err := runScan(ScanOptions{TargetPath: targetDir, ManifestDir: manifestDir, NoHash: true, Quiet: true}, &buf)
	if err != nil {
		t.Fatalf("no-hash scan failed: %v", err)
	}
	if sum.FilesScanned != 1 || sum.BytesRead != 5 || sum.ManifestSaved {
		t.Fatalf("unexpected no-hash summary: %+v", sum)
	}
}
