# ZTE MF253V (MDM9607) firmware extraction toolkit

Reusable scripts for exploring a ZTE MF253V NAND dump and its `qefs` EFS backups.
Developed during the Mezon MF253V band-unlock research. Generic — pass your own paths.

## Environment (WSL / Linux)
```bash
sudo apt-get install -y python3-pip python3-dev liblzo2-dev build-essential mtd-utils binwalk
python3 -m venv ~/ztenv && source ~/ztenv/bin/activate
pip install python-lzo ubi_reader
```
`python-lzo` is required for UBIFS LZO decompression (the thing native Windows/py3.14 can't do).

## Typical workflow
```bash
# 1. If your dump still has NAND spare/OOB (2112-byte pages), strip it to clean 2048-byte pages:
python3 01_strip_oob.py raw_withspare.bin dump_nospare.bin

# 2. Recon: partition labels, filesystem magics, UBI regions, URLs/FOTA endpoints:
python3 02_scan_dump.py dump_nospare.bin

# 3. Extract UBI volumes (carves each UBI region, extracts per-volume, copies files out):
bash 03_extract_ubi.sh dump_nospare.bin ./out

# 4. Extract a standalone clean .ubifs (e.g. mdm-image-mdm9607.ubifs from stock firmware):
bash 04_extract_ubifs.sh mdm-image-mdm9607.ubifs ./out/mdm-image

# 5. Parse a qefs EFS backup (efs.mbn): list items / read lte_bandpref / diff / extract tree:
python3 05_parse_efs.py get efs.mbn lte_bandpref
python3 05_parse_efs.py diff efs_old.mbn efs_new.mbn
python3 05_parse_efs.py tree efs.mbn ./efs_out
```

## IMPORTANT caveat — raw dumps vs. clean images (read `notes_OOB_ECC.md`)
Extracting **UBIFS from a raw NAND dump often fails** ("Node size smaller than expected" /
"No inodes found") because:
- The dump is **OOB-stripped**, so the NAND **ECC is gone** — uncorrected bit errors in aged
  flash break UBIFS's per-node CRCs; and/or
- **wear-leveling** leaves stale PEBs the reconstructor can't order.

Clean, standalone `.ubifs`/`.ubi` firmware images (from an official firmware package) extract
perfectly. To get clean filesystems **from a specific unit**, the reliable path is a
**fresh logical re-dump of the partition over the diag port** (the NAND controller applies
ECC → clean data), not a raw OOB read. See `notes_OOB_ECC.md`.

## Key facts baked into these tools (MF253V / MDM9607)
- NAND page = 2048 data + 64 OOB (2112 total). PEB = 128 KiB (0x20000). LEB = 126976.
- `qefs` `efs.mbn` record format: `<name>` + `0x6e` + `0xff 0x01` + `<value>`.
- `lte_bandpref` = `/nv/item_files/modem/mmode/lte_bandpref`, 8-byte LE LTE band bitmask
  (band N → bit 2^(N-1)). Also provisioned via `ztedata/efs_file/nvconfig.ini` → NV 6828.
- Update/FOTA endpoint: `https://upgrade.ztems.com/UpdateEntry.aspx`
  (`usr/zte/zte_conf/config/update_agent.conf`).
