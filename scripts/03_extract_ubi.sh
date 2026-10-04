#!/bin/bash
# Carve each UBI region from a NAND dump, extract per-volume UBIFS images, and copy files out.
# Usage: bash 03_extract_ubi.sh <dump_nospare.bin> <out_dir>
# Requires: ~/ztenv venv with ubi_reader + python-lzo, and `tar`.
# NOTE: raw dumps frequently fail here (OOB/ECC + wear-leveling) — see notes_OOB_ECC.md.
set -u
IMG="${1:?dump path}"; OUT="${2:?out dir}"
source ~/ztenv/bin/activate 2>/dev/null
mkdir -p "$OUT"

# 1) find contiguous UBI regions (PEB-aligned UBI# runs) and carve them
python3 - "$IMG" "$OUT" <<'PY'
import sys
IMG, OUT = sys.argv[1], sys.argv[2]
PEB = 0x20000
d = open(IMG, "rb").read()
offs = [i for i in range(0, len(d), PEB) if d[i:i+4] == b"UBI#"]
runs = []; start = prev = None
for o in offs:
    if start is None: start = prev = o
    elif o == prev + PEB: prev = o
    else: runs.append((start, prev+PEB)); start = prev = o
if start is not None: runs.append((start, prev+PEB))
import os
for n,(a,b) in enumerate(runs,1):
    open(os.path.join(OUT, f"region{n}.ubi"), "wb").write(d[a:b])
    print(f"carved region{n}.ubi  0x{a:08x}-0x{b:08x}  {(b-a)/1048576:.1f} MB")
PY

# 2) per-region: split into per-volume UBIFS images, then extract each volume's files
for R in "$OUT"/region*.ubi; do
    [ -e "$R" ] || continue
    echo "=== $R ==="
    IMGS=$(mktemp -d)
    ubireader_extract_images -o "$IMGS" "$R" 2>/dev/null
    for UB in $(find "$IMGS" -name '*.ubifs'); do
        VOL=$(basename "$UB" | sed -E 's/.*vol-([^.]+)\.ubifs/\1/')
        D="$OUT/$(basename "$R" .ubi)__$VOL"
        E=$(mktemp -d)
        if ubireader_extract_files -k -o "$E/x" "$UB" 2>/dev/null; then
            mkdir -p "$D"
            tar -C "$E/x" --exclude=./dev --exclude=./proc --exclude=./sys -cf - . 2>/dev/null | tar -C "$D" -xf - 2>/dev/null
            echo "  [$VOL] files=$(find "$D" -type f 2>/dev/null | wc -l)"
        else
            echo "  [$VOL] EXTRACT FAILED (corrupt/ECC — see notes_OOB_ECC.md)"
        fi
    done
done
echo "done -> $OUT"
