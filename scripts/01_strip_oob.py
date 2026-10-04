#!/usr/bin/env python3
"""Strip NAND spare/OOB from a raw dump: 2112-byte pages (2048 data + 64 OOB) -> clean 2048.

Usage: python3 01_strip_oob.py <raw_withspare.bin> <out_nospare.bin> [page=2112] [data=2048]
Many filesystem tools want the clean data image. (Note: stripping OOB also removes ECC;
see notes_OOB_ECC.md — this does NOT correct bit errors.)
"""
import os, sys

def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    SRC, DST = sys.argv[1], sys.argv[2]
    PAGE = int(sys.argv[3]) if len(sys.argv) > 3 else 2112
    DATA = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
    insz = os.path.getsize(SRC)
    if insz % PAGE:
        print(f"WARNING: size {insz} not a multiple of page {PAGE}")
    pages = insz // PAGE
    print(f"input {insz} bytes = {pages} pages of {PAGE} ({DATA} data + {PAGE-DATA} OOB)")
    written = 0
    CHUNK = 8192  # pages per read
    with open(SRC, "rb") as f, open(DST, "wb") as o:
        while True:
            buf = f.read(PAGE * CHUNK)
            if not buf:
                break
            out = bytearray()
            for i in range(0, len(buf) - PAGE + 1, PAGE):
                out += buf[i:i + DATA]
            o.write(out)
            written += len(out)
    print(f"wrote {written} bytes ({written/1048576:.1f} MiB) -> {DST}")

if __name__ == "__main__":
    main()
