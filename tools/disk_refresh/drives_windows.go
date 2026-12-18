//go:build windows

package main

import (
	"fmt"
	"os"
	"strings"
	"syscall"
	"unsafe"
)

var (
	kernel32              = syscall.NewLazyDLL("kernel32.dll")
	procGetLogicalDrives  = kernel32.NewProc("GetLogicalDrives")
	procGetDriveTypeW     = kernel32.NewProc("GetDriveTypeW")
	procGetVolumeInfoW    = kernel32.NewProc("GetVolumeInformationW")
	procGetDiskFreeSpaceW = kernel32.NewProc("GetDiskFreeSpaceExW")
)

const (
	driveRemovable = 2
	driveFixed     = 3
	driveRemote    = 4
	driveCDROM     = 5
	driveRAMDisk   = 6
)

func driveTypeName(t uint32) string {
	switch t {
	case driveRemovable:
		return "Removable"
	case driveFixed:
		return "Fixed"
	case driveRemote:
		return "Network"
	case driveCDROM:
		return "CD-ROM"
	case driveRAMDisk:
		return "RAMDisk"
	default:
		return "Unknown"
	}
}

func listDrives() []DriveInfo {
	mask, _, _ := procGetLogicalDrives.Call()
	sysDrive := strings.ToUpper(os.Getenv("SystemDrive"))
	if sysDrive == "" {
		sysDrive = "C:"
	}

	var drives []DriveInfo
	for i := 0; i < 26; i++ {
		if (mask & (1 << uint(i))) == 0 {
			continue
		}
		letter := fmt.Sprintf("%c:", 'A'+i)
		root := letter + `\`
		rootPtr, err := syscall.UTF16PtrFromString(root)
		if err != nil {
			continue
		}
		dt, _, _ := procGetDriveTypeW.Call(uintptr(unsafe.Pointer(rootPtr)))
		// Skip optical/network/unknown drives by default to avoid blocking on empty trays.
		if uint32(dt) != driveRemovable && uint32(dt) != driveFixed {
			continue
		}

		info, ok := inspectVolume(root)
		if !ok {
			// Empty card reader slot or unready removable media.
			continue
		}
		info.Letter = letter
		info.DriveType = driveTypeName(uint32(dt))
		info.IsSystem = strings.EqualFold(letter, sysDrive)
		drives = append(drives, info)
	}
	return drives
}

func inspectVolume(root string) (DriveInfo, bool) {
	if !strings.HasSuffix(root, `\`) {
		root += `\`
	}
	rootPtr, err := syscall.UTF16PtrFromString(root)
	if err != nil {
		return DriveInfo{}, false
	}

	volName := make([]uint16, 261)
	fsName := make([]uint16, 261)
	var serial uint32
	var maxCompLen, fsFlags uint32

	r1, _, _ := procGetVolumeInfoW.Call(
		uintptr(unsafe.Pointer(rootPtr)),
		uintptr(unsafe.Pointer(&volName[0])),
		uintptr(len(volName)),
		uintptr(unsafe.Pointer(&serial)),
		uintptr(unsafe.Pointer(&maxCompLen)),
		uintptr(unsafe.Pointer(&fsFlags)),
		uintptr(unsafe.Pointer(&fsName[0])),
		uintptr(len(fsName)),
	)
	if r1 == 0 {
		return DriveInfo{}, false
	}

	var freeAvail, totalBytes, totalFree uint64
	procGetDiskFreeSpaceW.Call(
		uintptr(unsafe.Pointer(rootPtr)),
		uintptr(unsafe.Pointer(&freeAvail)),
		uintptr(unsafe.Pointer(&totalBytes)),
		uintptr(unsafe.Pointer(&totalFree)),
	)

	var used uint64
	if totalBytes >= totalFree {
		used = totalBytes - totalFree
	}
	serialStr := fmt.Sprintf("%04X-%04X", serial>>16, serial&0xFFFF)
	label := syscall.UTF16ToString(volName)
	if label == "" {
		label = "(unlabeled)"
	}

	return DriveInfo{
		Root:         root,
		Letter:       strings.TrimSuffix(root, `\`),
		Label:        label,
		FileSystem:   syscall.UTF16ToString(fsName),
		VolumeSerial: serialStr,
		TotalBytes:   totalBytes,
		UsedBytes:    used,
	}, true
}
