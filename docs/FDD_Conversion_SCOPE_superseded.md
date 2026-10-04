# ZTE MF253V (Mezon) → FDD↔TDD firmware conversion — SCOPE / plan

> **⚠️ SUPERSEDED (2026-10-04) by [`VERIFICATION_RESULTS.md`](VERIFICATION_RESULTS.md).**
> The pre-flight verification DISPROVED this doc's core premise. The baseband is NOT
> TDD-only — the user's dump runs the same generic full-band `9607_GEN_PACK` modem as
> stock, and Hakim's "FDD firmware" is byte-identical to plain stock. **A reflash
> cannot add FDD and is rejected.** The remaining barrier is reversible NV/EFS config
> (`AT+ZSNT`/`AT+ZNLOCKBAND`). Kept below for history only.

**Status: planning only. No flashing without explicit go-ahead.**
Goal: give the MF253V real FDD capability (Tele2/BITE FDD bands), which the band-mask
unlock alone can't do because the *baseband firmware* on the Mezon build is TDD-only.

## What we've established
- **Platform: MDM9607** — confirmed from the dump (`mdm9607` ×1855; no real 9x45/9x40).
  The Hakim firmware is also `MDM9607.LE.1.0` with `NPRG9x07/ENPRG9x07` loaders → **match**.
- **The band-mask unlock (`AT+ZNLOCKBAND`) works but is not sufficient**: FDD enabled in the
  mask + strong Tele2 FDD signal + modem receives −125 dBm → the baseband can't do FDD.
- **Firmware on hand:** `...\Copy of ZTE MF253V FDD TDD - RoHS by Hakim EL MASSARI\...\Etape 2
  Firmware\3- original firmware zte mf253v\` — a complete MDM9607 MF253V image
  (`sbl1/rpm/tz/appsboot.mbn`, `NON-HLOS.ubi`, `mdm-image-mdm9607.ubifs`, `mdm9607-sysfs.ubi`,
  `ztedata.ubifs`, `efs.mbn`, `partition.mbn`, `partition_nand.xml`, `contents.xml`) + a ZTE
  **SUF** flasher (`Setup.exe` + `SUF_DL_MF253VV1.00.00.zas`).
- **Backups already taken (this unit):** live `efs.mbn` (753,905 B, IMEI REDACTED-IMEI) in
  `MF253V_backup_REDACTED-IMEI_*`. The 528 MB `BD_LRTCMF253VV1.0.0B02.bin` is a 4pda download
  and its TAC ≠ this unit — treat it as a *reference*, not this unit's restore image.

## Open questions to resolve BEFORE flashing (blocking)
1. **Does the Hakim firmware actually add FDD?** It's labeled "original firmware" — we must
   confirm its `NON-HLOS.ubi` (modem) is FDD-capable, not the same TDD-only baseband.
   → Best done by extracting/inspecting it (see "Pre-flight verification"). If it's the same
   baseband, a reflash won't help and we stop.
2. **Is the limitation baseband or config/EFS?** If FDD is actually gated by an EFS/mcfg item
   rather than the baseband binary, a targeted config change (reversible) beats a full reflash.
   Extraction + comparison answers this.
3. **EDL entry method on this unit** — diag→download (`qcommand -e -c "c 4b 65 1 0"` then
   `qdload`) vs testpoint 9008. Diag route preferred (no case opening) if it works.

## Pre-flight verification (do first — de-risks everything)
- Extract and compare three modems: **your live dump's `modem` volume**, the **Hakim
  `NON-HLOS.ubi`**, and (optional) a known-stock MF253V. Look for FDD band support / RF band
  capability differences. Needs LZO-capable tooling → **WSL** (binwalk + ubireader) or Python 3.11.
- If the Hakim modem clearly supports FDD and your Mezon modem doesn't → conversion is justified.
- If they're identical → the limit is config/EFS; pursue a reversible EFS/mcfg edit instead.

## Backups required before any write (belt + suspenders)
1. **Fresh full NAND dump of THIS live unit** via qtools over EDL (9607 loaders) — the true
   per-unit restore image (the 4pda dump is not it).
2. **EFS**: keep the live `efs.mbn` (done) **and** a QPST **xQCN** (IMEI + calibration).
3. Record `AT+CGSN` (IMEI), `AT+ZNLOCKBAND?`, all baseline AT reads (done).

## IMEI / calibration preservation (hard requirement)
A full flash of the Hakim package **includes its `efs.mbn`** → would replace your IMEI +
RF calibration. Mitigation, pick one:
- **Preferred:** flash everything **except EFS** (skip `efs.mbn` / EFS2 partition), keeping your
  EFS intact.
- Or flash all, then **restore your EFS** from `efs.mbn`/xQCN immediately after.
Verify IMEI (`AT+CGSN`) after conversion matches REDACTED-IMEI.

## Conversion procedure (once verified + backed up)
1. Enter EDL/download: from the diag port, `qcommand -e -c "c 4b 65 1 0"`; then `qdload` the
   **9607** programmer (`ENPRG9x07.mbn`/`NPRG9x07.mbn`). (Fallback: testpoint → 9008.)
2. Flash the FDD firmware partitions per `partition_nand.xml`, **excluding EFS**, using the ZTE
   **SUF** tool (`Setup.exe` + `.zas` plugin) or `qwflash`/`qrflash`. Order: sbl1, rpm, tz,
   appsboot, NON-HLOS, mdm images, sysfs, ztedata, boot.
3. Reboot normally; verify it boots, web UI up, IMEI intact.
4. Re-apply the band mask if needed (`AT+ZNLOCKBAND=1,0,a0000800c5,0`).

## Verification (success = real FDD)
- Insert the **Tele2 SIM** (FDD-only in LT). If it now **registers and passes data**, FDD works.
- Confirm camped band is FDD (B1/B3/B7/B20) via web UI `lte_band` / `AT^SYSINFO`.
- Confirm IMEI unchanged.

## Brick recovery
- Enter EDL (diag cmd or testpoint 9008, VID:PID 05c6:9008).
- Restore from the **fresh full NAND dump** of this unit (or re-flash the Hakim firmware), then
  restore EFS/xQCN. Validate ECC/OOB before a bit-level flash-back.

## Risks
- Reflash carries real **brick risk**; mitigated by matched platform (MDM9607), EDL recovery,
  and full backups.
- Wrong-EFS flash → IMEI/calibration loss (mitigated by EFS preservation above).
- If the Hakim baseband is *not* FDD-capable, the effort yields nothing → hence pre-flight
  verification first.

## Recommendation
Do the **pre-flight verification via WSL first** (extract + compare the modems/config). Only if it
confirms the Hakim firmware adds FDD do we proceed to the backed-up, EFS-preserving reflash.
