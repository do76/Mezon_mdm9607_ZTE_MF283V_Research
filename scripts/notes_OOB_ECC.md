# Why raw-dump UBIFS extraction fails — and how to get clean filesystems

## Symptom
`ubireader_extract_files` on volumes carved from the **raw NAND dump** fails with:
- `index Fatal: LEB: N ... Node size smaller than expected.`
- `extract_files Error: No inodes found`

…while the **same tool extracts clean firmware `.ubifs` images perfectly** (e.g.
`mdm-image-mdm9607.ubifs` from an official package → 1700+ files, no errors).

So the tooling is fine; the **raw dump's data quality** is the problem.

## Root causes
1. **OOB/ECC was stripped.** NAND stores data in 2048-byte pages with a 64-byte spare (OOB)
   area holding **ECC** (typically BCH). The controller normally corrects a handful of flipped
   bits per page using that ECC. `mf253v_nospare.bin` has the OOB removed, so **no ECC is
   applied** — any bit rot in the aged flash reaches UBIFS uncorrected, and UBIFS's strict
   per-node CRC/length checks then reject those nodes.
2. **Wear-leveling / stale PEBs.** UBI relocates logical blocks over time, leaving old copies
   behind. A raw dump contains both current and stale PEBs; reconstructing the *current*
   filesystem requires picking the right LEB versions, which is fragile on a messy dump.

(ELF/baseband content still yields usable `strings`, which is why modem analysis worked; UBIFS
file trees do not survive.)

## How to actually get clean filesystems from a specific unit
Ranked:

1. **Fresh logical re-dump over the diag port (recommended).** Read the partition *through the
   NAND controller* so ECC is applied and you get corrected, current data — then
   `04_extract_ubifs.sh` extracts it cleanly. With forth32 qtools this is a `qread`/`qrflash`
   of the target partition (e.g. the ztedata/rootfs partition). Caveat: diag-port operations
   can drop the modem into diag-only mode (PID_0076) — recover by power-cycling. Back up first.

2. **ECC-correct the original with-OOB dump offline.** If you kept the raw read *with* spare
   (`*_withspare.bin`, 2112-byte pages), you can reverse-engineer the ECC layout (page-size,
   BCH strength, OOB byte positions) and correct bit errors before stripping OOB. Significant
   effort; scheme must match this controller. Tools: `nandsim` + `mtd` utilities, or custom BCH.

3. **Use an official clean firmware image as a structural reference** (what we did): the stock
   `mdm-image`/`ztedata` `.ubifs` extract perfectly and show the same layout — just not the
   unit's *operator-specific* customizations (e.g. the Mezon `nvconfig.ini` / web branding /
   TR-069 ACS config), which only exist in this unit's own partitions.

## What we still recovered despite the wall
- `lte_bandpref` (the band lock) — read directly from the `qefs` `efs.mbn` backup (that EFS
  export is intact; see `05_parse_efs.py`).
- Operator/update endpoints and strings — via targeted byte search on the dump (`02_scan_dump.py`).
- The role of `ztedata/efs_file/nvconfig.ini`: it provisions NV band settings (writes NV 6828
  = `lte_bandpref`). The generic image's copy sets FDD bands (1,3,7,8,20,38); the Mezon unit's
  copy is in its (unextractable-from-this-dump) ztedata — a prime target for a future clean
  re-dump.
