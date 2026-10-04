# ZTE MF253V (Mezon) reuse project — HANDOFF / CONTINUE HERE
_Last updated: 2026-10-04. Read this first; it's the single source of truth for state._

## TL;DR
A Mezon-branded **ZTE MF253V** LTE CPE (Lithuania) was band-locked to the dead operator
Mezon's **TDD B38/B40**. Goal: reuse it on current carriers (Telia/Tele2/BITE, mostly
**FDD** B1/B3/B7/B8/B20) to avoid e-waste. **The band lock is now fully removed and
verified down to the Qualcomm NV layer.** The device still won't camp — but that is now a
**reception problem** (internal antennas + weak local coverage), **not** a software lock
and **not** dead FDD hardware. See "CURRENT CONCLUSION" and "IF YOU CONTINUE".

**Constraints from the owner (respect these):** no flashing random internet firmware
(stock/model-specific is OK); prefer least-invasive, reversible changes; Windows host with
WSL available. Owner is technical.

## Device facts (CONFIRMED)
- Model **ZTE MF253V**, build `BD_LRTCMF253VV1.0.0B02`, platform **Qualcomm MDM9607**.
- IMEI **REDACTED-IMEI** (keep private). SIM currently used for testing: **Telia LT**
  (APN auto = `omnitel`, PLMN 24601).
- RF transceiver **WTR2965** (full-band FDD+TDD) + QFE front-ends → hardware IS FDD-capable.
- Baseband = generic `MPSS.JO.1.2.c1-00145-9607_GEN_PACK-2` (full-band), identical to stock.
- There is a **second MF253V MiFi, model MF920V** (firmware B10, hardened) — OUT OF SCOPE
  (web USB_MODE_SWITCH is a no-op, no telnet; needs EDL/testpoint).

## What was DEFINITIVELY established (don't re-litigate)
1. **Not SIM/carrier-locked** — a BITE SIM worked once BITE refarmed Mezon's TDD bands.
   It was **band-locked** (owner proved this empirically).
2. **No "FDD conversion firmware" exists.** The popular Hakim "FDD TDD" package is
   byte-identical (MD5) to plain stock MF253V firmware; its "unlock" step is just a
   SIM-unlock diag script (subsys 0x4B/0xAA). Reflashing adds nothing → **do not reflash.**
3. **The band lock lived in NV, below ZTE's `ZNLOCKBAND`.** `lte_bandpref`
   (`/nv/item_files/modem/mmode/lte_bandpref`) was `0xA000000000` (B38+B40 only).
   Opening `ZNLOCKBAND` over AT **propagates** to `lte_bandpref` — it now reads
   `0x1E0080800DF` (all bands). Verified by parsing before/after EFS backups.
4. **No frequency lock** (`earfcn_lock`/`pci_lock` unset).
5. Firmware quirk: it **rejects any FDD-only `ZNLOCKBAND` mask** (B20-only `80000`,
   FDD-only `800c5`, B3-only `4` all silently revert); masks that include a TDD band stick.
   This does NOT block FDD when FDD+TDD are both enabled.
6. `AT+COPS=?` manual scan is firmware-blocked (`+CME ERROR: operation not allowed`).
7. The **528 MB `BD_LRTCMF253VV1.0.0B02.bin` dump IS this unit** (IMEI found at
   `0x10b440e6`). Earlier "different unit" note was WRONG.

## CURRENT CONCLUSION (2026-10-04)
- **Software fully unlocked** (verified to NV). **Hardware FDD-capable** (WTR2965).
- Yet the modem detects **zero** signal: `CSQ 99,99`, `No Service`; narrowing to Telia
  bands and forcing `AT+COPS=1,2,"24601"` → "no network service".
- Owner's Nokia 5G at the same spot: **−106 dBm RSRP / SINR 5** on Telia (B20/B8/B3) —
  cell-edge/weak on a *good* antenna. MF253V has **internal antennas only**.
- → The wall is **reception** (weak coverage + internal antennas), not a lock.

## UPDATE 2026-10-04 (later): even BITE/B40 fails at the window
Owner retested at the window with an external antenna on ONE of the two ports, trying Telia,
BITE, and (inactive) Mezon SIMs: **no signal, no service on any — including BITE, which uses
B40**, the TDD band this modem always worked on. → The limit is **broad reception across ALL
bands**, not FDD-specific and not a lock. Consistent with weak coverage at this home on every
band (Telia −106, B40 weak, Mezon dead). Caveats: (a) one antenna on a 2-port (MAIN+AUX)
device is suboptimal and, if on a *switched* AUX jack, may disconnect an internal antenna —
use the MAIN/ANT1 port, ideally add a 2nd antenna; (b) owner reports "no change" with the
antenna, so coverage/RX is the dominant factor.
**Decisive remaining test:** try the modem at a genuinely strong-LTE location. Camps there =
unlock succeeded, just needs signal (home too weak for this modem's RX). Nothing anywhere
even in strong signal = degraded receiver, likely not salvageable.

## CURRENT DEVICE STATE (left in best permissive state)
- `AT+ZNLOCKBAND?` = `1e0080800df` (all MF253V bands). `AT+ZSNT?` = `0,0,0` (auto).
  `AT+COPS?` = `0` (auto). IMEI intact. Normal mode (USB PID_0016).

## IF YOU CONTINUE — ranked next steps
1. **Reception fixes (most likely to actually work), no software needed:**
   - External antennas on the 2 TS-9/SMA ports. **Correction:** a later test did use one
     external antenna (port/cable condition not recorded); the earlier “owner currently
     has none” statement is stale. A known-good antenna on MAIN/ANT1, with port verified,
     would make a cleaner test.
   - Much stronger-signal placement, or use where BITE **B40** is strong (worked before).
2. **Definitive H2 check (only if certainty wanted):** audit FDD RF calibration from the
   full dump — extract EFS2 `/rfc` + per-band `/nv/item_files/rfnv/` cal and confirm FDD
   bands are calibrated. Low priority given WTR2965 + behavior. The small `qefs` efs.mbn
   does NOT contain the RF-cal blobs (only `/nv` settings + pointers); use the full dump.
3. If owner wants to retry live after improving reception: re-read
   `AT+CSQ / AT+ZPAS? / AT^SYSINFO / AT+CEREG?`; success = `CSQ` better than 99 and camps
   on an FDD band (B1/B3/B7/B20).

## Independent review note (2026-10-04)
- “Weak coverage is the wall” is a working hypothesis, **not a demonstrated conclusion**.
  The later no-service result on BITE/B40—even though B40 historically worked—also fits an
  antenna/RF-path fault or modem state issue. A phone-confirmed strong-signal location is
  the best next discriminator; no more band-mask changes are indicated.
- Antenna history conflicts: the later report says one external antenna was tried, but
  does not identify port, cable, or antenna condition. Do not repeat “no external antenna
  was fitted” as current fact.
- The old `MF253V_Mezon_Unlock/TECH_SHEET.md` labels the platform MDM9x45; the dump/firmware
  investigation identifies MDM9607. Treat the old platform field as stale.
- An independent read-only extraction attempt from `dump_work/ubi_part.bin` failed at
  `LEB: 275` with “Node size smaller than expected”; per-band RF calibration has not yet
  been audited from this attempt. No device settings or project files were changed.

## HOW-TO (verified working commands)

### AT port over USB (Windows, PowerShell)
AT modem = ZTE Proprietary USB Modem (Modem class). Find its COM:
```powershell
(Get-CimInstance Win32_POTSModem | ? {$_.Name -match 'ZTE'} | Select -First 1).AttachedTo  # -> COM4
```
Diag port = "ZTE Diagnostics Interface" (COM6). Each PowerShell call is a fresh shell
(no state persists). Serial = 115200 8N1, DtrEnable/RtsEnable true, NewLine="`r".
`System.IO.Ports.SerialPort`. Read with a ReadExisting loop + small sleeps.
**Gotcha:** `AT+CFUN=4/1`, `AT+CFUN=1,1`, and `AT+COPS=0` make the modem **re-enumerate
USB** (COM drops ~10–40 s) — re-detect the port after. `AT+ZNLOCKBAND=...` writes apply
without re-enum.

### Key AT commands
- Read band lock: `AT+ZNLOCKBAND?`  → `+ZNLOCKBAND: <hexmask>,0`
- **Write band lock (4-arg form):** `AT+ZNLOCKBAND=1,0,<hexmask>,0` (2-arg form = ERROR).
  Band N → bit 2^(N-1). All bands = `1e0080800df`. B38+B40 (orig) = `a000000000`.
- Network mode: `AT+ZSNT?` / `AT+ZSNT=0,0,0` (auto). Range `(0-16),(0-2),(0-3)`.
- Status: `AT+CSQ` (99,99=no signal), `AT+ZPAS?`, `AT^SYSINFO`, `AT+CEREG?`, `AT+CPIN?`.

### WSL toolchain (already installed)
Ubuntu, venv at `~/ztenv` with `ubi_reader` + working `python-lzo 1.15`; apt `binwalk`,
`mtd-utils`, `python3-dev`, `liblzo2-dev`. sudo password: `<your-sudo-password>`.
UBIFS LZO extraction works here (Windows/Py3.14 can't). Run scripts via
`wsl -e bash -lc "..."`. Write script files BOM-free:
`[System.IO.File]::WriteAllText($p,$s,(New-Object System.Text.UTF8Encoding($false)))`.
**Gotcha:** the sandbox blocks `rm -rf $VAR`; use `mktemp -d` instead.

### qtools (forth32) — EFS/NV over diag port
Located: `MF253V_Mezon_Unlock\tools\qtools\` (`qefs.exe`, `qnvram.exe`, ...). Russian
cp866 output. Port arg is a NUMBER (tool prepends "COM"): `qefs -p 6 -be` = full EFS
backup to `efs.mbn` (WORKS, read-only, ~1–2 min). **`qnvram -ri <path>` HANGS** (wrong
syntax) — avoid; kill with `Stop-Process -Name qnvram` if stuck. Prior qtools/ZSNT
experiments once pushed the modem into diag-only mode **PID_0076** — recover by
power-cycling the modem.

### Parsing a `qefs` efs.mbn (container format)
Data record = `<name>` + `6e`('n') + `ff 01` + `<value>`. Example: `lte_bandpref` value
is the 8 bytes after `lte_bandprefn\xff\x01`, little-endian = LTE band bitmask. Scripts in
the session scratchpad (`efs_parse.py`, `cmp_bandpref.py`, `locks.py`). Note: path strings
also appear in a `\r\n`-separated manifest — those are the directory index, not values.

## FILES & LOCATIONS
- **This handoff:** `HANDOFF_CONTINUE_HERE.md` (project root).
- **Findings:** `MF253V_VERIFICATION_RESULTS.md` (full evidence log, authoritative).
- **Superseded:** `MF253V_FDD_Conversion_SCOPE.md` (reflash plan — rejected, kept for history).
- **Shareable unlock package (band-lock only):** `MF253V_Mezon_Unlock\` (README_EN/LT,
  TECH_SHEET, `unlock_mf253v.ps1`, `run_unlock.bat`, tools\qtools, tools\drivers).
- **Full NAND dump of THIS unit (PRIVATE):**
  `ZTELAV\ZTE\MF253v_4pda.ru-1\MF253v_4pda.ru\BD_LRTCMF253VV1.0.0B02.bin` (528 MB, with OOB)
  and OOB-stripped `dump_work\mf253v_nospare.bin` (512 MB). Contains IMEI, WiFi pw, ICCID.
- **EFS backups of THIS unit (PRIVATE):**
  `MF253V_backup_REDACTED-IMEI_20260924_145118\efs.mbn` (orig, TDD-locked state) and
  `...\efs_20261004_allbands.mbn` (current, all-bands). Per-unit IMEI/cal — never share.
- **Reference firmware trees:** `ZTELAV\ZTE MF253V\03. Original Firmware...` and the Hakim
  package under `ZTELAV\Copy of ZTE MF253V FDD TDD ...` (stock images; Hakim == stock).
- **Memory:** `.claude\projects\...\memory\mf253v-fdd-is-config-not-baseband.md`.

## PRIVACY / SECURITY (do not ignore)
- Never share/upload: the NAND dumps, `mf253v_nospare.bin`, or any `efs.mbn` (plaintext
  WiFi password, ICCID, IMEI, per-unit RF calibration).
- `ZTELAV\rcm.txt` contains a **plaintext Hetzner storagebox password** (unrelated to the
  modem) — owner should rotate/remove it.
