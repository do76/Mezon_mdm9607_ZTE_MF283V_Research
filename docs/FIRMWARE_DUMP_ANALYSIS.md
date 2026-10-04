# ZTE MF253V (Mezon) firmware dump — structure & analysis

Analysis of a full raw NAND dump of a Mezon-branded ZTE MF253V (MDM9607), build
`BD_LRTCMF253VV1.0.0B02` (2017). Tooling: WSL + `binwalk` + `ubi_reader` (+`python-lzo`)
+ custom Python parsers. **No private data is included here** (the dump itself contains
IMEI/ICCID/WiFi keys and is NOT published).

## Platform
- SoC: **Qualcomm MDM9607** (`MDM9607.LE.1.0`). ARM Cortex-A7.
- Modem (baseband): **`MPSS.JO.1.2.c1-00145-9607_GEN_PACK-2`** — Qualcomm *generic*
  full-band pack (FDD+TDD), identical to generic stock MF253V.
- RF transceiver: **WTR2965** (full-band FDD+TDD) + QFE front-end modules.
- NAND: 2 KiB pages + 64 B OOB (2112 B/page), 512 MiB usable. UBI/UBIFS + bare partitions.

## Partition layout (from MIBIB)
Primary partitions (in order): `MIBIB, SBL, RPM, aboot, TZ, sec, EFS2, ZTEFLAG, ZTEFOTA,
NVBAK, boot, SCRUB, modem, misc, recovery, fota, recoveryfs, ZTEFILE, system`.
- **SBL/RPM/aboot/TZ/sec**: Qualcomm boot chain (signed ELF/MBN).
- **EFS2**: Qualcomm EFS2 filesystem (NV items, RF cal, IMEI, calibration). `NVBAK` = backup.
- **modem**: UBI volume, UBIFS — the baseband image (`mba` + `modem.bXX` ELF segments).
- **system / ZTEFILE**: UBI volumes — the Linux application rootfs (web UI, ZTE apps).
- **boot / recovery / fota**: Android-style boot images (kernel+ramdisk; 3 `ANDROID!` imgs).
- **recoveryfs**: recovery root filesystem. `ZTEFLAG`/`ZTEFOTA`: ZTE flags + FOTA staging.
Filesystem markers in dump: UBI (`UBI#`) and UBIFS nodes (heavy), squashfs ×2, ELF ×1238,
Android boot ×3, ext4 superblocks (×N, in userdata/cache regions).

## Application rootfs (the web UI runs here, alongside the modem)
From `mdm-image-mdm9607.ubifs`:
- `/WEBSERVER/www` + `/WEBSERVER/www/cgi-bin` — the `http://192.168.0.1` web UI.
- `/usr/zte_web` — ZTE web app logic. `/usr/tr069` — TR-069 CWMP client.
- `/usr/zte/zte_conf/config/` — ZTE runtime configs (incl. the update agent, below).
- `/media/zte/*` — runtime data dirs (zte_wan, zte_reg, zte_nv, zte_omadm, ...).

## Firmware / software update mechanism (answer: where the web UI checks)
**`/usr/zte/zte_conf/config/update_agent.conf`:**
```
ENABLE_UPDATE=1
DEVICE=MF823                                   # config templated from MF823 (ZTE reuse)
ServiceURL=https://upgrade.ztems.com:443/UpdateEntry.aspx   # FOTA update check
ServiceURL_bk=                                 # no backup server
CLIENT_GROUP=1000
RETRY_CONNECT=300 / RETRY_SLEEP=20 / CONNECT_TIMEOUT=20 / RETRY_TIMEOUT=20
UPDATE_PAGE_URL=update_login.asp               # web UI update page
```
So the web UI's "check for update" hits **ZTE's `upgrade.ztems.com`** directly (not Mezon),
and the update agent is **enabled**. FOTA is gated by a `fota_enable` flag in the ZTE WAN
config; the `fota`/`ZTEFOTA` partitions stage downloaded images.

### Other remote endpoints found in the dump
- **`http://dms.ztems.com/zxmdmp/dm`** — ZTE OMA-DM device-management server. Captured live
  session IDs indicate last check-in ~2023-03-15.
- **`http://dl1.ztems.com/zxmdmp/d`** — ZTE firmware download server.
- **`https://ip.ztetcm.cn/cnip/eservlet`** — ZTE IP/geo service.
- GPS assistance: `xtra{1,2,3}.gpsOneXTRA.net`, `xtrapath{1,2,3}.izatcloud.net`.
- **Mezon TR-069 ACS: `http://<ACS-IP>:9090/web/tr069`** with an embedded CWMP auto-config
  credential (PAPSK). The IP + credential are **redacted** here (operator-provisioning
  secret; the ACS belongs to the now-defunct Mezon and is presumed offline). This ACS is a
  plausible reason the unit historically tried to phone home / re-apply operator config.

## EFS / NV — the band lock (summary; full detail in MF253V_VERIFICATION_RESULTS.md)
- `/nv/item_files/modem/mmode/lte_bandpref` is the Qualcomm NAS LTE band bitmask that the
  modem actually searches. On the Mezon unit it was `0xA000000000` = **B38+B40 (TDD only)**.
- ZTE's `AT+ZNLOCKBAND` write **propagates** to `lte_bandpref`; opening it set all bands
  (`0x1E0080800DF`). No `earfcn_lock`/`pci_lock`. ZTE custom-NV re-apply files exist
  (`zte_nv_item.conf`/`zte_nv_file.conf`) but did not re-impose TDD.
- Firmware quirk: `AT+ZNLOCKBAND` **rejects FDD-only masks** (must include a TDD band).

## Band provisioning: `nvconfig.ini` → NV items (how the lock is *written*)
`ztedata/efs_file/nvconfig.ini` is ZTE's **NV provisioning script**, applied at factory/first
boot (and on certain resets). It writes NV items by nvcode; header example (generic image):
`;; LTE(1_3_7_8_20_38)+W(1_8)+GSM`. Key entry:
```
[NV_SYS3]
set=1
type=2
nvcode=6828          # NV 6828 == LTE band preference == lte_bandpref (the band mask)
...
```
So **`nvconfig.ini` is where the band set is baked in**: the generic image provisions FDD bands
(1,3,7,8,20,38); a Mezon unit's copy would provision TDD-only (B38/B40). Together with the ZTE
custom-NV re-apply files (`zte_nv_item.conf`/`zte_nv_file.conf`), this is the "it re-applies the
band config" mechanism. The Mezon unit's actual `nvconfig.ini` lives in its `ztedata` partition
— not cleanly extractable from the OOB-stripped raw dump (see
`extraction_toolkit/notes_OOB_ECC.md`); a clean partition re-dump would recover it.

## Notes
- The popular "FDD-TDD conversion" firmware package == plain stock MF253V firmware
  (byte-identical); its "unlock" step is a SIM-unlock diag script. No special FDD image
  exists; the MF253V is natively FDD+TDD capable.
