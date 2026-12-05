# Unit B (second, healthy MF253V) — confirmation rig, dump method, and corrections

A second Mezon-branded **ZTE MF253V** (distinct hardware from Unit A, the bricked
unit) was obtained to (1) **confirm the anti-e-waste recipe end-to-end on a working
device**, and (2) serve as a **same-firmware reference and rehearsal rig for
recovering Unit A**. All work on Unit B so far is strictly read-only.

> Units are kept separate on purpose. Per-unit data (IMEI, ICCID, Wi-Fi key, RF
> calibration) is NOT in this repo for either unit. Unit B's backups live outside
> version control.

## NAND is confirmed identical to Unit A's part
From `dmesg` on Unit B (`msm_nand` probe):

| Property | Value |
|---|---|
| NAND ID | `0x1590acad` → maker `0xAD` = **SK Hynix**, device `0xAC` |
| Type / density | SLC, x8, **512 MByte** (4 Gbit) |
| Page / OOB | **2048 B + 64 B** spare |
| Erase block | 128 KiB |
| ECC | **BCH 4-bit** |
| Controller cfg | `CFG0 0x2a0408c0` · `CFG1 0x0804745c` · `ECCBUFCFG 0x00000203` · `ECCBCHCFG 0x42040700` · `RAWECCCFG 0x42000701` · bad-block byte `0x1d1` |

This matches Unit A's Hynix part exactly (same geometry and ECC scheme). **Practical
consequence:** Unit B's clean dumps are valid *structural/ECC references* for Unit A,
and the controller cfg above is exactly what a TSOP48 NAND programmer or offline ECC
tool must be configured with if Unit A ever needs chip-level recovery. The only data
that does NOT transfer between units is per-unit (IMEI/calibration/EFS).

## Partition & UBI layout (stock, 18 MTD partitions)
`root=ubi0:rootfs`, `rootfstype=ubifs`, `ubi.mtd=17`. UBI attach map:
`ubi0 = mtd17 "system" (317 MiB)`, `ubi1 = mtd11 "modem" (70 MiB)`,
`ubi2 = mtd16 "ztefile" (21 MiB)`. Full map in `FIRMWARE_DUMP_ANALYSIS.md`.

## Dump method that actually yields clean filesystems
This supersedes the ranked options in `scripts/notes_OOB_ECC.md` with a verified,
no-extra-tooling path:

- Read each partition **through the kernel MTD char device** over the root shell:
  `dd if=/dev/mtdN` returns the **main area only, already ECC-corrected by the NAND
  controller** (dump size == `/proc/mtd` size; no OOB). UBIFS volumes reconstruct
  cleanly from these — unlike the old OOB-stripped *raw-flash* read, which carried
  uncorrected bit-rot and failed UBIFS CRC checks.
- Transfer over the LAN to a one-shot host listener; **verify MD5 on both ends**
  (on-device `dd … | md5sum` vs host hash of the received file).
- **Wrap every read in `timeout`** (the BusyBox `timeout` applet is present):
  `timeout 180 dd if=/dev/mtdN bs=4096 | nc <host> <port>`. This prevents a bad-block
  driver stall from wedging the kernel (see incident below).
- **One reader at a time. Never retry into a stall** (don't launch a second `dd`).

### Incident: reading `mtd1` (MIBIB) stalls the NAND driver
On Unit B, `dd if=/dev/mtd1` opened the TCP stream, transferred **zero bytes**, and
the `msm_nand` read path **busy-spun** (a `dd` stuck at minutes of CPU, not sleeping).
`dmesg` logged **no ECC/NAND errors** — consistent with a controller busy-retry stall
rather than logged uncorrectable data. A second concurrent `dd` compounded it and the
system wedged; a power-cycle recovered it fully (nothing was written). `mtd0` had read
perfectly seconds earlier, so this is region-specific.
**Resolution:** skip `mtd1`. MIBIB is **not unit-specific** — the stock package's
`partition.mbn` is the reference copy. If a real MIBIB image is ever needed it can be
read later over EDL as a separate decision, not through the Linux MTD path.

## Correction: what the AT band-unlock did and did not do
The repo's unlock recipe (`AT+ZNLOCKBAND=1,0,1e0080800df,0`) is accurate, but a
precise restatement avoids a misconception ("the AT commands did nothing"):

- **At the NV layer it did work, and persisted:** `lte_bandpref` (NV 6828) was
  verified changing from `0xA000000000` (B38+B40) to `0x1E0080800DF` (all bands) in
  before/after EFS backups on Unit A.
- **Functionally it did nothing observable:** Unit A still would not camp, on any
  band, including the TDD band it historically used. So "it did nothing" is true
  *only* in the end-result sense.
- **Therefore "just set the band mask directly" (NV/EFS write instead of AT) lands on
  the same NV value** the AT command already produced, and by itself is not expected
  to change the camping result.
- **Open, under-tested lead:** `/usr/zte_web/efs_file/nvconfig.ini` *provisions*
  NV 6828 from an operator profile (`;;LTE(38_40).ini` = B38+B40 on a Mezon unit;
  the generic profile sets FDD bands). Whether this provisioning re-imposes the lock
  under some conditions (factory reset / specific reboot paths), and whether editing
  the provisioning source behaves differently from a live NV write, is a clean
  experiment Unit B can run. Treat as hypothesis, not conclusion.
- Unit A's real unresolved wall was **reception/RF-path**, not the band mask. Unit B
  (same firmware, known-good) is the vehicle to confirm the recipe produces a *camping*
  router when signal is adequate.
