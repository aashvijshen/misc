//go:build !windows

package main

import (
	"crypto/sha256"
	"encoding/hex"
	"path/filepath"
	"strings"
)

func listDrives() []DriveInfo {
	return nil
}

func inspectVolume(root string) (DriveInfo, bool) {
	abs, err := filepath.Abs(root)
	if err != nil {
		abs = root
	}
	sum := sha256.Sum256([]byte(abs))
	h := strings.ToUpper(hex.EncodeToString(sum[:4]))
	return DriveInfo{
		Root:         abs,
		Letter:       filepath.Base(abs),
		Label:        filepath.Base(abs),
		FileSystem:   "posix",
		VolumeSerial: h[:4] + "-" + h[4:8],
		DriveType:    "Local",
	}, true
}
