def get_bandpref(path):
    f=open(path,"rb").read()
    needle=b"lte_bandpref"
    i=0
    res=[]
    while True:
        i=f.find(needle,i)
        if i<0: break
        after=f[i+len(needle):i+len(needle)+16]
        # data record form: name + 'n'(0x6e) + ff 01 + value...
        if after[:1]==b"n" and after[1:3]==b"\xff\x01":
            val=after[3:11]
            res.append((i,val))
        i+=1
    return f,res

# Usage: point these at two efs.mbn backups (made with `qefs -p <diag#> -be`) to diff the
# LTE band preference. Example: an original (locked) backup vs. a fresh (post-unlock) one.
for label,path in [("OLD backup (locked)","efs_original.mbn"),
                   ("NEW backup (post-ZNLOCKBAND)","efs_current.mbn")]:
    f,res=get_bandpref(path)
    print("====",label,"====")
    for off,val in res:
        le=int.from_bytes(val,"little")
        bands=[b for b in range(1,65) if le&(1<<(b-1))]
        print("  @0x%x value=%s  = 0x%x  bands=%s" % (off, val.hex(), le, bands))
    if not res: print("  (no data record found)")