#!/usr/bin/env python3
"""Parse a forth32 `qefs` EFS backup (efs.mbn). Record format: <name> 0x6e 0xff 0x01 <value>.

Usage:
  python3 05_parse_efs.py list  <efs.mbn>                 # list all items (name, len, hex preview)
  python3 05_parse_efs.py get   <efs.mbn> <itemname>      # print one item's value (decodes band masks)
  python3 05_parse_efs.py diff  <a.mbn> <b.mbn>           # show items whose value changed
  python3 05_parse_efs.py tree  <efs.mbn> <out_dir>       # extract items to a folder tree

Band masks (lte_bandpref / tds_bandpref): 8-byte little-endian, band N = bit 2^(N-1).
Value boundaries are best-effort (records delimited by the next dentry/inode marker).
"""
import re, os, sys
from collections import defaultdict, Counter

REC = re.compile(rb"([ -~]{2,80})\x6e\xff\x01")

def records(f):
    """Yield (parent_inode, name, value) for each data record."""
    for m in REC.finditer(f):
        name = m.group(1).decode("latin1"); s = m.start()
        parent = int.from_bytes(f[s-4:s], "little") if s >= 5 and f[s-5] == 0x64 else -1
        vs = m.end()
        nxt = re.search(rb"[\x64\x69][\x00-\xff]\x00\x00\x00", f[vs:vs+8200])
        ve = vs + nxt.start() - 2 if nxt else vs + 16
        if ve < vs: ve = vs
        yield parent, name, f[vs:ve]

def decode_bands(v):
    if len(v) < 8: return None
    le = int.from_bytes(v[:8], "little")
    return [b for b in range(1, 65) if le & (1 << (b-1))]

def cmd_list(path):
    f = open(path, "rb").read()
    for _, n, v in records(f):
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in v[:24])
        print(f"{n:40} {len(v):4}  {v[:24].hex():50} {asc}")

def cmd_get(path, item):
    f = open(path, "rb").read()
    for _, n, v in records(f):
        if n == item:
            print(f"{n}: len={len(v)} hex={v.hex()}")
            if "bandpref" in n:
                print(f"  = 0x{int.from_bytes(v[:8],'little'):x}  bands={decode_bands(v)}")
            return
    print(f"item '{item}' not found")

def cmd_diff(a, b):
    da = {n: v for _, n, v in records(open(a, "rb").read())}
    db = {n: v for _, n, v in records(open(b, "rb").read())}
    for n in sorted(set(da) & set(db)):
        if da[n] != db[n]:
            print(f"{n}\n   {da[n][:24].hex()}  ->  {db[n][:24].hex()}")

def cmd_tree(path, out):
    f = open(path, "rb").read()
    leaf2dir = {}
    for m in re.finditer(rb"/[A-Za-z0-9_./-]{3,120}", f):
        p = m.group(0).decode("latin1")
        if "/item_files/" in p or p.startswith(("/nv/", "/policyman", "/cgps")):
            leaf2dir.setdefault(os.path.basename(p), os.path.dirname(p))
    recs = list(records(f))
    groups = defaultdict(list)
    for par, n, v in recs:
        groups[par].append((n, v))
    label = {}
    for par, items in groups.items():
        c = Counter(leaf2dir[n] for n, _ in items if n in leaf2dir)
        label[par] = c.most_common(1)[0][0] if c else (f"/_dir_{par}" if par >= 0 else "/_noparent")
    os.makedirs(out, exist_ok=True); used = defaultdict(int)
    for par, n, v in recs:
        d = label[par].lstrip("/")
        safe = "".join(ch if ch not in '\\/:*?"<>|' else "_" for ch in n)[:120] or "noname"
        rel = os.path.join(d, safe); used[rel] += 1
        if used[rel] > 1: rel = f"{rel}__{used[rel]}"
        dst = os.path.join(out, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        try: open(dst, "wb").write(v)
        except Exception: pass
    print(f"extracted {len(recs)} items into {len(groups)} dirs -> {out}")

def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "list":  cmd_list(sys.argv[2])
    elif cmd == "get": cmd_get(sys.argv[2], sys.argv[3])
    elif cmd == "diff": cmd_diff(sys.argv[2], sys.argv[3])
    elif cmd == "tree": cmd_tree(sys.argv[2], sys.argv[3])
    else: print(__doc__)

if __name__ == "__main__":
    main()
