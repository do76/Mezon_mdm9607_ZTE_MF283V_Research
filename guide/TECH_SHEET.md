# ZTE MF253V (Mezon) — Technical Sheet

A record of the device state, the exact values, and the tools used to remove the
Mezon TDD-only LTE band lock. Reference for anyone repeating this on a Mezon
MF253V. This is a **band-lock** removal — the device is **not** SIM-locked.

## Device
| Field | Value |
|-------|-------|
| Model | ZTE MF253V |
| Firmware (`ATI` revision) | `BD_LRTCMF253VV1.0.0B02` (build 2017-03-15) |
| Web UI title | `MEZON` |
| Platform | Qualcomm MDM9607 (NAND) — see `../MF253V_VERIFICATION_RESULTS.md`; the prior MDM9x45 entry was stale |
| USB composition (unlocked state) | VID `19D2` / PID `0016` (ZTE Modem + Diagnostics + NMEA) |
| IMEI | *per device — read with `AT+CGSN`; not published here* |

## Ports (as enumerated by Windows with the ZTE driver)
| COM | Interface | Use |
|-----|-----------|-----|
| COMx (modem) | ZTE Proprietary USB Modem | **AT commands** (answers `ATI` with `MF253V`) |
| COMx | ZTE Diagnostics Interface | qtools / QPST (EFS/NV backup) |
| COMx | ZTE NMEA Device | GPS/NMEA (also echoes AT) |

The MF253V exposes these by default — **no factory-mode / testpoint needed**.
(Contrast: the ZTE **MF920V** MiFi, firmware `B10`, is hardened — every software
diag/AT switch is blocked, so it would need EDL-via-testpoint instead. Not covered here.)

## Band lock — before and after
The lock lives in the LTE band mask read/written with `AT+ZNLOCKBAND`.

| | Hex mask | Decoded bands |
|--|----------|---------------|
| **Before (Mezon lock)** | `a000000000` | **B38 + B40** (TDD only — the dead Mezon allocation) |
| **After (Option A applied)** | `a0000800c5` | **B1 + B3 + B7 + B8 + B20 + B38 + B40** |

Other candidate masks:
| Option | Hex | Bands |
|--------|-----|-------|
| A (applied) | `a0000800c5` | B1,B3,B7,B8,B20 + B38,B40 |
| B | `1a0080800c5` | A + B28, B41 |
| C | `1e0080800df` | B1-5,7,8,20,28,38,39,40,41 |

Baseline diagnostic reads (before change):
```
ATI            -> ZTE CORPORATION / MF253V / BD_LRTCMF253VV1.0.0B02
AT+ZNLOCKBAND? -> +ZNLOCKBAND: a000000000,0
AT+ZBANDI?     -> +ZBANDI: 0
AT^SYSINFO     -> ^SYSINFO: 4,0,0,0,255   (no SIM / no service)
AT+ZSNT?, AT+ZPAS?  -> ERROR  (not supported on this build)
```

## The command grammar (important — read ≠ write format)
- **Read:**  `AT+ZNLOCKBAND?`  →  `+ZNLOCKBAND: <ltemask>,0`
- **Write:** `AT+ZNLOCKBAND=1,0,<ltemask>,0`  (the 4-argument form)
  - `AT+ZNLOCKBAND=<mask>,0` and `AT+ZNLOCKBAND=<mask>` both return **ERROR**.
- After writing, the change **persists across `AT+CFUN=1,1` / reboot**.

### Bitmask rule
Band *N* sets bit `2^(N-1)`. Add the values to combine bands:
| Band | Hex bit | Band | Hex bit |
|------|---------|------|---------|
| B1 | `1` | B20 | `80000` |
| B3 | `4` | B28 | `8000000` |
| B7 | `40` | B38 | `2000000000` |
| B8 | `80` | B40 | `8000000000` |
| B5 | `10` | B41 | `10000000000` |

Enabling a band the hardware doesn't support is harmless — the modem simply never
uses it (no calibration → it won't come up).

## Tools used
| Tool | Role |
|------|------|
| ZTE USB driver (`tools\drivers`) | Makes the ZTE COM ports appear in Windows |
| Windows PowerShell `System.IO.Ports` | Sent the AT commands (no special app needed for the unlock itself) |
| `qefs.exe` (`tools\qtools`) | Full **EFS image backup** (`qefs -p <diag#> -be` → `efs.mbn`) before writing |
| `qnvram.exe` | NV item read/write over diag (backup helper) |
| QPST 2.7.496 (optional) | Alternative NV backup as QPST `.xqcn` |

## Backup taken before the change
- `efs.mbn` — full EFS image (~750 KB) via the diag port; contains RF calibration,
  IMEI and modern NV items. **Per-device and private — do not share it.**
- `original_mask_<IMEI>.txt` — records the exact pre-change mask for a one-command revert.

## Revert
```
AT+ZNLOCKBAND=1,0,a000000000,0     (or run: unlock_mf253v.ps1 -Revert)
AT+CFUN=1,1
```

## Environment
- Windows 10, native (no WSL). Modem connected by USB, powered on.
- No case opening, no testpoint, no firmware flashing. Fully reversible.

## Why this is legitimate
Right-to-repair of one's own hardware. Mezon (Lithuania) ran LTE only on TDD
B38/B40; when BITE integrated those frequencies the locked modem worked again, but
only on that one allocation. Widening the mask restores the FDD bands the hardware
already supports, so the device isn't dependent on a single band staying alive —
keeping usable hardware out of landfill.
