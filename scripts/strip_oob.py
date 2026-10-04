import os, sys

SRC = r"<DUMP_DIR>\ZTELAV\ZTE\MF253v_4pda.ru-1\MF253v_4pda.ru\BD_LRTCMF253VV1.0.0B02.bin"
DST = r"<DUMP_DIR>\dump_work\mf253v_nospare.bin"
PAGE = 2112   # 2048 data + 64 OOB/spare
DATA = 2048

os.makedirs(os.path.dirname(DST), exist_ok=True)
insz = os.path.getsize(SRC)
assert insz % PAGE == 0, f"size {insz} not a multiple of {PAGE}"
pages = insz // PAGE
print(f"input {insz} bytes = {pages} pages")

PAGES_PER_CHUNK = 8192  # ~17MB in, ~16MB out
written = 0
with open(SRC, "rb") as f, open(DST, "wb") as o:
    while True:
        chunk = f.read(PAGE * PAGES_PER_CHUNK)
        if not chunk:
            break
        out = bytearray()
        for i in range(0, len(chunk) - PAGE + 1, PAGE):
            out += chunk[i:i + DATA]
        o.write(out)
        written += len(out)
print(f"wrote {written} bytes ({written/1048576:.1f} MiB) -> {DST}")
