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
- **Resolved (Unit B, live test): editing `nvconfig.ini` is inert.** Swapping the
  Mezon `;;LTE(38_40)` profile for the generic all-bands profile (md5-verified in
  place) and rebooting changed **nothing**. Reason, confirmed on-device: the live
  band/mode NV is in the **modem's EFS2** (`mtd2`, a raw partition Linux never
  mounts — not a UBI volume), while `nvconfig.ini` lives on the **system** filesystem
  (`ubi0:ztedata` @ `/usr/zte_web`) — a different region, never copied into EFS2 at
  runtime. The applier (`zte_topsw_nvconfig`) is a **commented-out** daemon-module
  line in `zte_topsw_daemon.conf` (no such binary exists), and `rcS-zte`'s
  `factory_restore` nvconfig step is commented too. `nvconfig.ini` is only the
  factory provisioning recipe, read once — not the live lever.
- Unit A's real unresolved wall was **reception/RF-path**, not the band mask — and
  **Unit B now reproduces this** (unlock verified and persistent, yet still no signal
  at its location; see the next section). Confirming a *camping* router still requires
  a location/antenna with adequate signal.

## Unit B: band-unlock verified live over AT-on-telnet (no USB)
The full unlock was exercised on Unit B using only the telnet root shell — no USB
diag port, no qtools. The modem's AT channel is reachable at `/dev/smd7` (also
`smd8`/`smd11`); `microcom /dev/smd7` gives an interactive AT session, and `ATI`
returns the ZTE/MF253V identity, confirming the channel. **One reader at a time** —
several concurrent `cat /dev/smdN` wedge the SMD channel so every response reads
blank, and `timeout -t N cat` does not reliably kill them; clear stray readers
(`ps | grep /dev/smd`) or reboot.

Before → unlock → after (the after values **persist** across the `CFUN=1,1` reboot):

| query | before | after |
|---|---|---|
| `AT+ZNLOCKBAND?` | `a000000000` (B38+B40) | `1e0080800df` (all bands) |
| `AT+ZSNT?` | `6` (LTE-only) | `0` (auto, all RAT) |
| `AT+ZPAS?` | `No Service` | `No Service` |
| `AT+CEREG?` | `0,2` (searching) | `0,2` (searching) |
| `AT+CSQ` | `99,99` | `99,99` |

Commands (all over telnet): `AT+ZSNT=0,0,0` → `AT+ZNLOCKBAND=1,0,1e0080800df,0` →
`AT+CFUN=1,1`. Rollback: `AT+ZNLOCKBAND=1,0,a000000000,0`.

**Conclusion:** the unlock writes cleanly and **persists** — Unit B is an all-band CPE
at the NV layer, reachable with nothing but the root shell. But with every band open it
**still** reports No Service and `CSQ 99,99` (searching, not rejected): it detects no
usable cell at this location. This reproduces Unit A exactly — once unlocked, the
remaining wall is **reception/coverage/antenna**, not the band lock. Remedies are
physical (external antenna on the MAIN/ANT1 port; a stronger-signal location), not more AT.
