# Unlock LTE bands on a ZTE MF253V (Mezon) — English guide

Your Mezon-branded **ZTE MF253V** is **band-locked** to the old Mezon TDD bands
(**B38 + B40**) and refuses to use normal FDD bands. It is **not** SIM-locked. This
guide re-enables the normal LTE bands with a single, reversible AT command, so the
router works with any current carrier — no firmware flashing, no soldering.

> **Scope:** This is for the **MF253V** (a desktop CPE router). The **MF920V** MiFi
> uses hardened firmware that blocks this method and needs a different (hardware)
> approach — it is *not* covered here.

> **Disclaimer:** This is right-to-repair of hardware you own. The change is
> reversible and does not touch your IMEI or radio calibration, but you proceed at
> your own risk. A backup is made automatically before any change.

---

## What you need
- The ZTE MF253V, powered on, connected to a **Windows** PC by USB.
- The **ZTE USB driver** — in `tools\drivers\Driver ZTE MF 253V.rar` (extract & install).
- This folder (the scripts and `tools\` must stay together).

## Check it's the right situation (optional but recommended)
Open the router web UI at `http://192.168.0.1`. If a SIM from a normal carrier shows
**"no service"** even with good coverage, that's the band lock.

---

## Method 1 — Automated (easiest)

1. Extract and install the ZTE driver from `tools\drivers\`.
2. Connect the MF253V by USB and power it on. Wait ~30 seconds.
3. **Double-click `run_unlock.bat`.**
4. The script will:
   - find the modem's AT port automatically,
   - show the current band lock,
   - **back up your EFS** (calibration/NV) into `backup\`,
   - save your original band mask for easy revert,
   - ask you to type **YES**,
   - write the new mask, reset the modem, and confirm it stuck.
5. When it finishes, **insert a SIM** and power-cycle. It should now register on a
   normal FDD band.

To choose a wider band set, run from a terminal, e.g.:
```
run_unlock.bat -Mask 1a0080800c5
```

To **undo** everything:
```
run_unlock.bat -Revert
```

---

## Method 2 — Manual (do it yourself with any AT terminal)

1. Install the ZTE driver, connect the modem. In **Device Manager → Ports (COM & LPT)**
   note the **ZTE Proprietary USB Modem** COM number (e.g. COM4). That's the AT port.
2. Open it in PuTTY / a serial terminal at **115200 8N1**.
3. Read the current state:
   ```
   ATI
   AT+ZNLOCKBAND?
   ```
   A locked Mezon unit shows: `+ZNLOCKBAND: a000000000,0`  (that is B38+B40 only).
   **Write this value down** — it's your revert value.
4. (Recommended) Back up EFS from a Command Prompt in this folder, using the diag
   COM number (e.g. 6) shown as **ZTE Diagnostics Interface (COMx)**:
   ```
   cd tools\qtools
   qefs.exe -p 6 -be
   ```
   This creates `efs.mbn` — keep it safe (it's private to your device).
5. Apply the new band mask (Option A = B1+B3+B7+B8+B20 + keep B38/B40):
   ```
   AT+ZNLOCKBAND=1,0,a0000800c5,0
   AT+ZNLOCKBAND?           (should now read a0000800c5,0)
   AT+CFUN=1,1              (reset to apply)
   ```
   > Note: the **write** format `AT+ZNLOCKBAND=1,0,<mask>,0` is different from the
   > **read** reply `+ZNLOCKBAND: <mask>,0`. The 2-argument write form returns ERROR.

### Band mask values
Band *N* = bit `2^(N-1)`; add them up. Common choices:

| Mask | Bands |
|------|-------|
| `a000000000` | B38+B40 (the Mezon lock — your original) |
| `a0000800c5` | **B1+B3+B7+B8+B20** + B38+B40  (recommended) |
| `1a0080800c5` | above + B28 + B41 |
| `1e0080800df` | everything the MF253V may support |

Enabling a band the radio doesn't support is harmless — it just never comes up.

---

## Verify it worked
Insert a SIM (ideally one on an FDD band, e.g. Tele2/BITE), power-cycle, and check
`http://192.168.0.1` status — it should register and show an FDD band (B1/B3/B7/B20),
not only B38/B40, and data should work.

## Revert
```
AT+ZNLOCKBAND=1,0,a000000000,0     (use YOUR saved original value)
AT+CFUN=1,1
```
or `run_unlock.bat -Revert`.

---

## Troubleshooting
- **Script says "No AT port found":** driver not installed, modem not powered, or
  cable is charge-only. Re-check Device Manager for **ZTE Proprietary USB Modem**.
- **`AT+ZNLOCKBAND=...` returns ERROR:** you used the read-style 2-arg form. Use the
  4-arg write form `AT+ZNLOCKBAND=1,0,<mask>,0`.
- **Still "no service" after unlock:** confirm the SIM works in a phone, that your
  carrier actually covers your area, and that the mask includes a band your carrier uses.
- **Windows PowerShell won't run the script:** use `run_unlock.bat` (it bypasses the
  execution policy) instead of double-clicking the `.ps1`.

## Files in this package
- `run_unlock.bat` / `unlock_mf253v.ps1` — the automated tool.
- `TECH_SHEET.md` — exact values, command grammar, tool list.
- `README_EN.md` / `README_LT.md` — this guide (English / Lithuanian).
- `tools\qtools\` — qefs/qnvram etc. (EFS/NV backup) + NAND loaders.
- `tools\drivers\` — ZTE USB driver.
- `backup\` — where your `efs.mbn` and original-mask record are written (keep private).
