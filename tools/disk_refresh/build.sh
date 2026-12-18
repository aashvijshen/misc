#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

echo "=== Running unit tests ==="
go test -v ./...

echo "=== Building standalone Windows amd64 binary ==="
mkdir -p dist
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o dist/disk_refresh.exe .

echo "=== Verifying artifact ==="
ls -lh dist/disk_refresh.exe dist/Refresh-Disk.bat
file dist/disk_refresh.exe
