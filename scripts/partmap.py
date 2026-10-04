import re
data=open("<DUMP_DIR>/dump_work/mf253v_nospare.bin","rb").read()
# MIBIB partition labels appear as "0:NAME"
labels=[]
for m in re.finditer(rb"0:([A-Za-z0-9_]{2,20})", data):
    labels.append(m.group(1).decode())
# unique preserve order from first MIBIB table region
seen=[]
for l in labels:
    if l not in seen: seen.append(l)
print("partition labels (%d unique):"%len(seen))
print("  "+", ".join(seen[:40]))
# filesystem magics present
import binascii
magics={
 "UBI# (UBI)":b"UBI#",
 "UBIFS node":b"\x31\x18\x10\x06",
 "squashfs":b"hsqs",
 "ELF":b"\x7fELF",
 "Android boot":b"ANDROID!",
 "ext4 (sb@0x438)":b"\x53\xef",
}
print("\nfilesystem/image markers (count):")
for n,mg in magics.items():
    print("  %-18s %d"%(n, data.count(mg)))