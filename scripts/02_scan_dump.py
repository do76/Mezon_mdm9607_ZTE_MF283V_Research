#!/usr/bin/env python3
"""Recon a NAND dump: filesystem magics, partition labels, UBI regions, URLs/FOTA, modem build.

Usage: python3 02_scan_dump.py <dump_nospare.bin>
Read-only. Prints a summary; no files written.
"""
import re, sys, struct

PEB = 0x20000  # 128 KiB physical erase block

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    data = open(sys.argv[1], "rb").read()
    print(f"dump: {len(sys.argv[1])} ... {len(data)} bytes ({len(data)/1048576:.0f} MiB)\n")

    # filesystem / image magics
    print("=== filesystem / image markers (count) ===")
    for name, mg in [("UBI# (UBI EC hdr)", b"UBI#"), ("UBIFS node", b"\x31\x18\x10\x06"),
                     ("squashfs hsqs", b"hsqs"), ("ELF", b"\x7fELF"),
                     ("Android boot", b"ANDROID!")]:
        print(f"  {name:22} {data.count(mg)}")

    # MIBIB partition labels ("0:NAME")
    print("\n=== partition labels (0:NAME) ===")
    seen = []
    for m in re.finditer(rb"0:([A-Za-z0-9_]{2,20})", data):
        l = m.group(1).decode()
        if l not in seen:
            seen.append(l)
    print("  " + ", ".join(seen[:40]))

    # UBI regions: contiguous runs of UBI# at PEB-aligned offsets
    print("\n=== UBI regions (contiguous PEB runs) ===")
    offs = [i for i in range(0, len(data), PEB) if data[i:i+4] == b"UBI#"]
    runs = []
    start = prev = None
    for o in offs:
        if start is None:
            start = prev = o
        elif o == prev + PEB:
            prev = o
        else:
            runs.append((start, prev + PEB)); start = prev = o
    if start is not None:
        runs.append((start, prev + PEB))
    for a, b in runs:
        # UBI EC header image_seq is big-endian at offset 0x18
        seqs = set()
        for p in range(a, b, PEB):
            if data[p:p+4] == b"UBI#":
                seqs.add(struct.unpack_from(">I", data, p+0x18)[0])
        print(f"  0x{a:08x} - 0x{b:08x}  {(b-a)//PEB:5d} PEBs  {(b-a)/1048576:6.1f} MB  image_seq={sorted(seqs)}")

    # URLs (unique, trimmed)
    print("\n=== URLs (notable) ===")
    urls = set(m.group(0).decode("latin1") for m in
               re.finditer(rb"https?://[A-Za-z0-9._~:/?#@!$&'()*+,;=%-]{6,100}", data))
    for u in sorted(urls):
        if any(k in u.lower() for k in ("ztems", "zte", "fota", "upgrade", "update", "dm", "tr069", "acs")):
            print("  ", u)

    # Modem build banner
    print("\n=== modem build banners (MPSS) ===")
    for m in sorted(set(x.group(0).decode("latin1") for x in
                        re.finditer(rb"MPSS\.[A-Za-z0-9._-]{6,60}", data)))[:6]:
        print("  ", m)

if __name__ == "__main__":
    main()
