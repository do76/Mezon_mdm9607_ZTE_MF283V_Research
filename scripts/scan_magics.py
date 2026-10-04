import struct

IMG = r"<DUMP_DIR>\dump_work\mf253v_nospare.bin"
data = open(IMG, "rb").read()
n = len(data)
print(f"image {n} bytes ({n/1048576:.0f} MiB)")

def find_all(magic, cap=8, align=None):
    res = []
    i = 0
    while True:
        i = data.find(magic, i)
        if i < 0: break
        if align is None or i % align == 0:
            res.append(i)
            if len(res) >= cap: break
        i += 1
    return res

# UBI erase-counter header 'UBI#', UBI volume id 'UBI!'
print("\nUBI# (EC hdr) first offsets:", [hex(x) for x in find_all(b'UBI#\x01', 6)])
print("UBI! (VID hdr) first offsets:", [hex(x) for x in find_all(b'UBI!\x01', 6)])
# squashfs little-endian 'hsqs'
print("squashfs hsqs:", [hex(x) for x in find_all(b'hsqs', 8)])
# ELF
print("ELF 7f454c46:", [hex(x) for x in find_all(b'\x7fELF', 6)])
# gpt/partition names of interest as ascii
for name in (b'modem', b'rootfs', b'system', b'boot', b'recovery', b'NON-HLOS', b'oem', b'cache'):
    off = data.find(name)
    print(f"name {name!r:12} first at", hex(off) if off>=0 else "-")

# UBIFS node magic 0x06101831 (little endian: 31 18 10 06)
print("\nUBIFS node magic (3118 1006):", [hex(x) for x in find_all(b'\x31\x18\x10\x06', 6)])
