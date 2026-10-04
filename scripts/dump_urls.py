import re
data=open("<DUMP_DIR>/dump_work/mf253v_nospare.bin","rb").read()
print("dump size",len(data))

# 1) all http(s) URLs
urls=set()
for m in re.finditer(rb"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]{4,120}", data):
    u=m.group(0).decode("latin1")
    urls.add(u)
print("\n=== URLs (%d unique) ==="%len(urls))
for u in sorted(urls):
    print("  ",u)

# 2) update / fota related config keys
print("\n=== update/fota keyword contexts ===")
for kw in [b"fota",b"FOTA",b"dm_server",b"update_url",b"upgrade",b"checkversion",b"check_version",b"newversion",b"ota_",b"zte.com",b"dload",b"firmware"]:
    seen=set()
    for m in re.finditer(re.escape(kw), data):
        s=m.start(); ctx=data[max(0,s-30):s+60]
        txt="".join(chr(c) if 32<=c<127 else "." for c in ctx)
        if txt not in seen:
            seen.add(txt)
        if len(seen)<=3:
            print("  [%s] %s"%(kw.decode(),txt))