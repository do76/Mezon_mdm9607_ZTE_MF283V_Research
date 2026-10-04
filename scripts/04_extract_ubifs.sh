#!/bin/bash
# Extract a standalone clean UBIFS/UBI image (e.g. mdm-image-mdm9607.ubifs from a firmware pkg).
# Usage: bash 04_extract_ubifs.sh <image.ubifs|image.ubi> <out_dir>
# Works reliably on clean firmware images (unlike raw dumps). May need sudo for device nodes.
set -u
UB="${1:?ubifs/ubi path}"; OUT="${2:?out dir}"
source ~/ztenv/bin/activate 2>/dev/null
E=$(mktemp -d)
# Run as root so special files (device nodes) don't abort extraction; -k keeps going on errors.
sudo ~/ztenv/bin/ubireader_extract_files -k -o "$E/x" "$UB" 2>&1 | tail -2
mkdir -p "$OUT"
# Copy regular files/dirs/symlinks out, skipping device nodes (can't live on NTFS):
sudo tar -C "$E/x" --exclude=./dev --exclude=./proc --exclude=./sys -cf - . 2>/dev/null | sudo tar -C "$OUT" -xf - 2>/dev/null
sudo chmod -R a+rX "$OUT" 2>/dev/null
echo "files=$(find "$OUT" -type f 2>/dev/null | wc -l)  dirs=$(find "$OUT" -type d 2>/dev/null | wc -l) -> $OUT"
