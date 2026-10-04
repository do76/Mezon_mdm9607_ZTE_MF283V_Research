# Mezon ZTE MF253V — band-lock research & unlock (anti-e-waste)

Reviving a **Mezon-branded ZTE MF253V** LTE CPE router after the operator (Mezon,
Lithuania) shut down. These units were **band-locked** to Mezon's dead TDD allocation
(**B38/B40**) and refuse normal carriers. This repo documents — end to end, honestly —
how the lock works, how to remove it, what the hardware/firmware actually is, and the
limits we hit. Goal: **keep usable hardware out of landfill** (right-to-repair of your
own device), and preserve the knowledge so it isn't lost.

> Model in scope: **ZTE MF253V** (desktop CPE, Qualcomm **MDM9607**). The **MF920V**
> MiFi uses hardened firmware and is **not** covered (needs EDL/testpoint).

## TL;DR — what we found
- **It's a band lock, not a SIM lock.** Proven: a BITE SIM started working once BITE
  re-farmed Mezon's exact TDD frequencies.
- **The lock lives in NV**, in the Qualcomm band preference
  `/nv/item_files/modem/mmode/lte_bandpref`, originally `0xA000000000` = **B38+B40 only**.
- **ZTE's `AT+ZNLOCKBAND` removes it** — and the write *propagates down* to `lte_bandpref`.
  Opening it to all bands (`0x1E0080800DF`) is **reversible, keeps IMEI/calibration, no
  flashing, no soldering**. See [`guide/`](guide/).
- **The MF253V is natively FDD+TDD capable** — baseband is the generic Qualcomm
  `MPSS.JO.1.2.c1-…-9607_GEN_PACK` with a **WTR2965** full-band transceiver.
- **There is no magic "FDD conversion firmware."** The popular "FDD-TDD" package is
  **byte-identical** to plain stock MF253V firmware; its "unlock" step is just a SIM-unlock
  diag script. **Do not reflash expecting FDD** — stock already has it.
- **Honest outcome on our specific unit:** after fully unlocking (verified at the NV
  layer), it still wouldn't camp — traced to **reception**, not a lock: the home is
  cell-edge (a good phone reads ≈ −106 dBm) and the MF253V's internal antennas can't pull
  it in on *any* band (even B40). Documented for transparency — your mileage depends on
  your signal and antennas.

## How to unlock (short version)
Full guide (EN + LT) and a PowerShell helper are in [`guide/`](guide/).
1. Install the ZTE USB driver; connect the modem; find the **ZTE Proprietary USB Modem**
   COM port.
2. In a serial terminal (115200 8N1): `AT+ZNLOCKBAND?` to read the lock.
3. Write a wider mask (**4-arg form**): `AT+ZNLOCKBAND=1,0,1e0080800df,0` (all bands), then
   `AT+CFUN=1,1`. Revert with the original mask (`a000000000`).
   - Band *N* → bit `2^(N-1)`. The read reply is `+ZNLOCKBAND: <mask>,0`; the **write** is
     `AT+ZNLOCKBAND=1,0,<mask>,0` (2-arg form returns ERROR).
   - Quirk: the firmware **rejects FDD-only masks** — the mask must include a TDD band.

## Repo contents
- [`docs/VERIFICATION_RESULTS.md`](docs/VERIFICATION_RESULTS.md) — the authoritative evidence
  log: firmware comparison, NV/EFS forensics, live AT tests, conclusions.
- [`docs/FIRMWARE_DUMP_ANALYSIS.md`](docs/FIRMWARE_DUMP_ANALYSIS.md) — full NAND dump map:
  partitions, filesystems, baseband, web UI, and the **update/FOTA endpoints**.
- [`docs/HANDOFF_CONTINUE_HERE.md`](docs/HANDOFF_CONTINUE_HERE.md) — working notes / how to
  continue (tooling, gotchas, verified commands).
- [`docs/FDD_Conversion_SCOPE_superseded.md`](docs/FDD_Conversion_SCOPE_superseded.md) — an
  early reflash plan, **superseded/rejected** (kept for history).
- [`guide/`](guide/) — step-by-step unlock (EN/LT), a technical sheet, and
  `unlock_mf253v.ps1` / `run_unlock.bat`.
- [`scripts/`](scripts/) — analysis tools used: OOB stripping, magic scanning, URL/FOTA
  extraction, partition mapping, and an **EFS (`qefs` `efs.mbn`) parser/extractor** incl.
  the reverse-engineered record format.

## Firmware update / management endpoints (from the dump)
The web UI's update check and device management point at **ZTE's** servers (not Mezon):
- `https://upgrade.ztems.com:443/UpdateEntry.aspx` — FOTA update check
  (`/usr/zte/zte_conf/config/update_agent.conf`, `ENABLE_UPDATE=1`).
- `http://dms.ztems.com/zxmdmp/dm` — OMA-DM device management.
- `http://dl1.ztems.com/zxmdmp/d` — firmware download.
A Mezon TR-069 ACS reference also exists in the firmware (IP + credential **redacted** here).

## What is deliberately NOT in this repo (and why)
To protect privacy, **no device dumps or NV/EFS data are published.** Excluded:
- Raw NAND dumps (`*.bin`) and any `efs.mbn` / extracted EFS trees — they contain the
  unit's **IMEI, ICCID, Wi-Fi passwords, and RF calibration**.
- Per-device backups.
IMEI and one sudo password have been **redacted** from the notes. The `scripts/` show *how*
to parse these yourself from your **own** device's dump.

## Tools & credits
- [forth32/qtools](https://github.com/forth32/qtools) — `qefs`/`qnvram` over the diag port.
- [ubi_reader](https://github.com/jrspruitt/ubi_reader), `binwalk`, `mtd-utils` (via WSL)
  for UBI/UBIFS extraction (LZO).
- Community references: the "ZTE MF253V FDD TDD" video by Hakim El Massari; 4pda threads.
  (This repo re-examines those claims against the actual firmware.)

## Disclaimer
This is **right-to-repair of hardware you own**. The AT band-mask change is reversible and
does not touch IMEI/calibration, but **you proceed at your own risk**. No warranty. Don't
use it to evade a carrier contract or on hardware that isn't yours. Respect local law.

## License
Documentation: **CC BY 4.0**. Scripts: **MIT**. (Third-party tools keep their own licenses.)
