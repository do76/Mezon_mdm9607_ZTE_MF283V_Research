# MF253V FDD pre-flight verification — RESULTS (firmware-grounded)

**Date:** 2026-10-04 · Done in WSL (Ubuntu) with binwalk + ubi_reader + python-lzo.
**Verdict: DO NOT REFLASH. The FDD barrier is configuration (NV/EFS), not the baseband.**

This supersedes the premise of `FDD_Conversion_SCOPE_superseded.md` ("baseband is
TDD-only"). That assumption was behavioral inference and is now **disproven by the
firmware itself.**

## What was checked and found

### 1. Hakim's "FDD TDD" firmware == plain stock MF253V firmware (byte-identical)
MD5 of every modem-relevant file matches between Hakim's "Etape 2 Firmware" and the
separate plain "Original Firmware ZTE MF253V" tree:

| File | Size | Match |
|------|------|-------|
| `NON-HLOS.ubi` | 36,569,088 | IDENTICAL (`9d18676d`) |
| `mdm-image-mdm9607.ubifs` | 38,219,776 | IDENTICAL (`a7c67421`) |
| `efs.mbn` | 710,656 | IDENTICAL (`dd70fefb`) |
| `sbl1.mbn` / `tz.mbn` / `rpm.mbn` / `appsboot.mbn` | — | IDENTICAL |

→ There is **no special "FDD baseband."** A reflash just restores generic stock.

### 2. Hakim's "unlock" (Etape 4) is a SIM-unlock, not a band change
`MF823_MF825_unlock.cmd` sends diag commands:
`qcommand -e -c "c 27 40 1f 46 30 41 41"`, `"c 4b aa 00 00 00"`, `"c 29 02 00"`
= ZTE factory SIM-unlock / back-from-factory (subsys `0x4B`/`0xAA`) + mode reset.
**Nothing touches LTE band config.** Its loaders are 9x00/9x15/9x25 — wrong platform
for our 9x07 anyway.

### 3. The MF253V baseband is a generic full-band modem
Stock modem build banner: `MPSS.JO.1.2.c1-00145-9607_GEN_PACK-2_20160803_171833`.
`GEN_PACK` = Qualcomm **generic** MDM9607 modem (full FDD+TDD band support, full LTE
ML1 stack). ZTE ships one baseband for this model; "Mezon" was branding + a band-lock
**config**, not a crippled binary.

### 4. The USER'S DUMP has the SAME baseband
Grepping the raw 512 MiB dump (`mf253v_nospare.bin`) finds the identical build string
`MPSS.JO.1.2.c1-00145-9607_GEN_PACK-2_20160803_171833` (plus newer `...-00223/00227
-9607_GEN_PACK` copies in the recovery/FOTA regions — still generic full-band).
→ Your Mezon unit already runs the FDD-capable generic baseband.

### 5. No swappable multi-carrier mcfg on this build
No `mcfg_sw/*.mbn` carrier-config framework in the modem rootfs. Band/RAT policy is
baked into **NV/EFS** — the same layer `AT+ZNLOCKBAND` writes to.

## Consequence
- A firmware reflash **cannot add FDD** (the capable baseband is already installed) and
  would only add brick risk + IMEI-wipe risk (Hakim's `efs.mbn` is a default). **Rejected.**
- The reason Tele2 didn't register after the `AT+ZNLOCKBAND=1,0,a0000800c5,0` change is a
  **second config layer**, most likely the network/RAT mode (`AT+ZSNT`) or the modem
  being stuck in diag-only mode (PID_0076) during that test — all **reversible config.**

## Next steps (config-only; when the modem is reconnected) — no flashing
1. **Power-cycle** so the modem is in normal mode (expect PID_0016, not diag-only 0076).
2. Baseline reads on the AT port (115200 8N1):
   `ATI` · `AT+ZNLOCKBAND?` · `AT+ZSNT?` · `AT^SYSINFO` · `AT+ZPAS?` · `AT+COPS?` ·
   `AT+CEREG?` (note the exact `ZSNT` reply format before writing).
3. Confirm band mask is open: `AT+ZNLOCKBAND=1,0,a0000800c5,0` (or wider `1e0080800df`).
4. **Set RAT to automatic** — mirror the format `AT+ZSNT?` returns; typically
   `AT+ZSNT=0,0,0` (auto, all RATs). This is the prime suspect for the remaining lock.
5. `AT+CFUN=1,1`, insert the **Tele2** SIM, test **in a good-signal spot**.
6. If still no FDD: `AT+COPS=?` (scan), check camped band via `AT^SYSINFO`/web UI
   `lte_band`; try `AT+COPS=1,2,"<Tele2 PLMN>"` manual select to force registration.
7. Everything is reversible: restore original mask `a000000000` and `AT+ZSNT` default.

## LIVE on-device test (2026-10-04, Telia SIM, AT port COM4)
Modem PID_0016 (normal mode), IMEI REDACTED-IMEI intact, `CPIN: READY`,
APN auto = `omnitel` (Telia LT). Confirmed:
- `AT+ZSNT? = 0,0,0` (fully auto/all-RAT) — **network mode is NOT the lock.**
- `AT+COPS? = 0` (auto). `AT+CEREG?/CREG?/CGREG? = 0,2` (searching, all domains).
- `AT+ZNLOCKBAND?` started at `a0000800c5`; writes DO work — set to the widest
  `1e0080800df` (**every band the MF253V supports**, FDD+TDD) and it applied.
  (A B20-only mask `80000` was silently rejected — firmware refuses a mask with no
  home/TDD band; B20 itself is fine within the full set.)
- **`AT+CSQ = 99,99` (no measurable signal) on EVERY configuration**, including after
  forced re-scans (`CFUN=4/1`, `COPS=2`→`0`) and with the all-bands mask. `ZPAS = "No
  Service"`, `^SYSINFO = 4,0,0,0,1` (srv_status 4 = radio in power-save; sys_mode 0).
- `AT+COPS=?` (manual scan) is firmware-blocked (`+CME ERROR: operation not allowed`);
  `COPS=0` emits `ZREFRESH: "",145` and re-enumerates USB.

### Conclusion of the live test
Config is now **maximally permissive** (all bands on, RAT auto, SIM ready, correct
APN) — there is nothing left to unlock in software. Yet the modem sees **zero signal
on ALL bands — including B40, which historically worked in the good spot, and B20
(800 MHz, best penetration).** No-signal on every band (not just FDD) means the
current blocker is **signal/placement, not a software lock and not an FDD-capability
limit.** FDD vs TDD cannot be judged while the radio receives nothing.

### Required next test (user action)
Place the modem in the **known-good spot** (near the window / where Mezon B40 used to
register) with the **Telia SIM**, confirm its **external antennas are attached**, then
re-read `AT+CSQ` / `AT+ZPAS?` / `^SYSINFO`. With all bands enabled, any usable signal
will let it register; if it then camps on an FDD band (B1/B3/B7/B20) → fully solved.
Band mask currently left at `1e0080800df` (all bands) for this test.

## DEEP NV/EFS forensics (2026-10-04) — band config is fully open, verified
Parsed the device EFS backups (forth32 `qefs` container) offline. Record format:
`<name>` + `6e`('n') + `ff 01` + `<value>`. Key item
`/nv/item_files/modem/mmode/lte_bandpref` (the Qualcomm NAS-layer LTE band bitmask that
the modem actually searches, below ZTE's ZNLOCKBAND):

| EFS snapshot | lte_bandpref | Bands |
|---|---|---|
| OLD backup (2026-09-24, pre-change) | `0xA000000000` | **38, 40 (TDD only)** |
| FRESH (today, after opening ZNLOCKBAND) | `0x1E0080800DF` | **1,2,3,4,5,7,8,20,28,38,39,40,41** |

→ Opening `ZNLOCKBAND` over AT **does** propagate to the Qualcomm `lte_bandpref`. The NAS
band mask now includes all FDD bands. So the original TDD-only `lte_bandpref` WAS the
deep lock, but it is now cleared.

Also checked (fresh EFS): `earfcn_lock` and `pci_lock` = **unset** (no stored value →
no frequency lock); `band_priority`/`acq_db` not customized; `rat_acq_order` present
(normal). ZTE custom-NV re-apply files exist (`zte_nv_item.conf`/`zte_nv_file.conf`) but
did not re-impose TDD (fresh lte_bandpref is all-bands).

Fresh all-bands EFS backup saved:
`MF253V_backup_REDACTED-IMEI_20260924_145118/efs_20261004_allbands.mbn` (PRIVATE).

### Where this leaves the diagnosis
Band config is now fully open and **verified at the deepest (NV) layer** — there is
nothing left to unlock in software. Yet FDD still won't acquire near (user-reported)
strong Telia FDD coverage, with `CSQ 99`. Two hypotheses remain, indistinguishable from
config alone:
- **H2 — RF front-end/calibration for FDD not functional on this unit** (e.g., Mezon
  production only calibrated TDD B38/B40, or a hardware variant). Likely NOT fixable by
  config.
- **H4 — coverage genuinely insufficient at this spot** for the CPE's built-in antennas
  (no externals fitted). Fixable by placement.

### The one decisive test (user)
**Put the Telia SIM in a phone at the modem's exact spot; note signal + LTE band.**
- Phone gets strong Telia FDD here → coverage fine → it's H2 (RF side; config can't fix).
- Phone also weak here → H4 (placement/coverage).

Note: the firmware also refuses any FDD-ONLY ZNLOCKBAND mask (B20-only `80000`, FDD-only
`800c5`, B3-only `4` all silently revert; only masks containing a TDD band stick) — a
structural TDD-floor quirk, but it does not block FDD when FDD+TDD are both enabled.

## CORRECTION: the 528 MB dump IS this unit (2026-10-04)
Earlier notes called `BD_LRTCMF253VV1.0.0B02.bin` (528 MB) a "different unit / 4pda
download (TAC mismatch)". **That was wrong.** The user's IMEI `REDACTED-IMEI` is present
in the dump at offset `0x10b440e6` → it is a **full NAND dump of THIS unit**, including
its real RF calibration. (The small `qefs` efs.mbn is EFS-only and lacks the RF-cal blobs;
the full dump has them if a definitive RF-cal audit is ever needed.)

## RF hardware (from the full dump)
Transceiver = **WTR2965** (Qualcomm full-band FDD+TDD RF transceiver) + QFE front-end
modules + rfc_card config. → The RF hardware is genuinely **FDD-capable**; this argues
against "dead FDD RF" (H2) and toward reception (H4).

## FINAL live attempts (2026-10-04, Telia SIM, near window)
- Narrowed mask to Telia's bands + TDD floor (`0x8000080084` = B3+B8+B20+B40): accepted,
  reset, focused search → still `CSQ 99`, `CEREG 0,0`, No Service.
- Forced manual operator select `AT+COPS=1,2,"24601"` (Telia LT) → `+CME ERROR: no network
  service` — the modem cannot detect Telia's cells at all.
- Reference coverage: user's Nokia 5G at the same location reads **−106 dBm RSRP / SINR 5
  dB** on Telia (bands B20/B8/B3) — i.e. cell-edge, weak-moderate, on a good 5G CPE.
- Restored to best permissive state: mask `1e0080800df` (all bands), `COPS=0`, `ZSNT=0,0,0`,
  IMEI intact.

## CONCLUSION
1. **Software is fully unlocked**, verified to the Qualcomm NV layer (`lte_bandpref` = all
   bands, no earfcn/pci lock). Nothing left to unlock.
2. **Hardware is FDD-capable** (WTR2965 full-band transceiver).
3. **Cause of no reception is unresolved.** The phone's −106 dBm/SINR 5 result is a weak-
   moderate reference, not a controlled comparison. A later single-external-antenna test
   also failed on BITE/B40, but the port and antenna/cable condition were not recorded.
   Weak coverage, antenna/RF-path fault, and modem state remain possible; this is not
   evidence of a remaining band lock.

### To actually get it on-air (reception fixes, not software)
- Test at a phone-confirmed strong-signal location on a supported band, using a known-good
  antenna/cable on the verified MAIN/ANT1 port. The previous one-antenna trial did not
  record the port or cable/antenna condition.
- If the modem still reports `CSQ 99` there, prioritize antenna/RF-path and modem-state
  diagnosis. Do not infer a fix from the antenna component count alone.

### Optional (only if certainty on H2 is wanted)
A definitive FDD RF-cal audit is possible from the full dump (extract EFS2 `/rfc` + `/rfnv`
per-band cal). Given WTR2965 + behavior, low priority.

## Tooling now in place (WSL)
`~/ztenv` venv with `ubi_reader` + working `python-lzo 1.15`; `binwalk`, `mtd-utils`
via apt. UBIFS LZO extraction works (the thing Windows/Py3.14 couldn't do).

## Independent review and follow-up (2026-10-04)
- **Correction to diagnosis:** “reception is the wall” is not proven. The modem showed no
  service on BITE/B40 (a band it historically used) and one later test with an external
  antenna also failed. The antenna port and cable/antenna condition were not recorded.
  Weak coverage, an antenna/RF-path fault, and a modem-state issue remain possible. A
  phone-confirmed strong-signal test on a supported LTE band is the best discriminator.
- The device has WTR2965 RF silicon that supports FDD/TDD, but this alone does not prove
  the individual unit's antenna path, front-end, or per-band calibration is working.
- An independent read-only extraction attempt from `dump_work/ubi_part.bin` recognized
  modem and recoveryrootfs UBI volumes, then stopped at `LEB: 275` with “Node size smaller
  than expected.” This attempt did **not** verify per-band RF calibration.
- The OpenWrt [ZTE MF283V page](https://openwrt.org/inbox/toh/zte/mf283v) describes another
  MDM9607-based model and says it retains factory MBA/MPSS modem firmware. This is a
  platform research lead only; it is not evidence MF283V firmware is compatible with
  MF253V, nor that OpenWrt fixes this unit's RF problem. Do not cross-flash.
- A separate older `TECH_SHEET.md` in the working materials incorrectly said MDM9x45;
  the dump/firmware analysis identifies this unit as MDM9607. The public guide's platform
  field should be checked against the primary verification evidence before relying on it.
