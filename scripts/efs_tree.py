import re, os
from collections import defaultdict, Counter

def build(src, outroot, label):
    f=open(src,"rb").read()
    # manifest: map leaf -> dirname (for labeling dirs)
    leaf2dir={}
    allpaths=set()
    for m in re.finditer(rb"/[A-Za-z0-9_./-]{3,120}", f):
        p=m.group(0).decode("latin1")
        if "/item_files/" in p or p.startswith("/nv/") or p.startswith("/policyman") or p.startswith("/cgps"):
            allpaths.add(p); leaf2dir.setdefault(os.path.basename(p), os.path.dirname(p))
    # records with parent inode
    recs=[]
    for m in re.finditer(rb"([ -~]{2,80})\x6e\xff\x01", f):
        name=m.group(1); s=m.start()
        parent=-1
        if s>=5 and f[s-5]==0x64:
            parent=int.from_bytes(f[s-4:s],"little")
        vstart=m.end()
        nxt=re.search(rb"[\x64\x69][\x00-\xff]\x00\x00\x00", f[vstart:vstart+8200])
        vend=vstart+nxt.start()-2 if nxt else vstart+16
        if vend<vstart: vend=vstart
        recs.append((parent, name.decode("latin1"), f[vstart:vend]))
    # group by parent inode -> pick a directory label (most common manifest dir of its leaves)
    groups=defaultdict(list)
    for p,n,v in recs: groups[p].append((n,v))
    dirlabel={}
    for p,items in groups.items():
        cnt=Counter(leaf2dir[n] for n,_ in items if n in leaf2dir)
        dirlabel[p]= (cnt.most_common(1)[0][0] if cnt else ("/_dir_%d"%p if p>=0 else "/_noparent"))
    # write
    os.makedirs(outroot, exist_ok=True)
    idx=[]; used=defaultdict(int)
    for p,n,v in recs:
        d=dirlabel[p].lstrip("/")
        safe="".join(c if c not in '\\/:*?"<>|' else "_" for c in n)[:120] or "noname"
        rel=os.path.join(d,safe)
        used[rel]+=1
        if used[rel]>1: rel="%s__%d"%(rel,used[rel])
        dst=os.path.join(outroot,rel)
        os.makedirs(os.path.dirname(dst),exist_ok=True)
        try: open(dst,"wb").write(v)
        except: pass
        idx.append("/%s\t%d\t%s\t%s"%(rel,len(v),v[:40].hex(),"".join(chr(c) if 32<=c<127 else "." for c in v[:40])))
    open(os.path.join(outroot,"_INDEX.tsv"),"w",encoding="utf-8").write("path\tlen\thex40\tascii40\n"+"\n".join(sorted(idx)))
    open(os.path.join(outroot,"_MANIFEST_PATHS.txt"),"w",encoding="utf-8").write("\n".join(sorted(allpaths)))
    labeled=sum(1 for p in groups if not dirlabel[p].startswith("/_dir") and not dirlabel[p].startswith("/_no"))
    print("[%s] records=%d dirs=%d (labeled=%d) -> %s"%(label,len(recs),len(groups),labeled,outroot))

# wipe old flat attempt dirs by writing into fresh folders
build("<DUMP_DIR>/MF253V_backup_REDACTED-IMEI_20260924_145118/efs.mbn",
      "<DUMP_DIR>/efs_tree/original_TDDlocked","ORIGINAL (TDD-locked)")
build("<DUMP_DIR>/MF253V_backup_REDACTED-IMEI_20260924_145118/efs_20261004_allbands.mbn",
      "<DUMP_DIR>/efs_tree/current_allbands","CURRENT (all-bands)")
print("done")