# Router firmware reference inventory

Use these records to identify retained originals and research board variants. SHA-256 values refer to the archives or documents as supplied.

| File | SHA-256 | Evidence |
| --- | --- | --- |
| `tpl-tl-840v4(dump).zip` | `30de488716c73a59bf5bffaadd678388125852055f75c84a90b2d6e4d103c627` | [4PDA post #1408](https://4pda.to/forum/index.php?showtopic=786959&st=1400). 8 MiB full flash dump. Contains U-Boot 1.1.3, a TP-Link v3 header at 0x20000 and HWID 0x08400004. Kyivstar branding is unverified. The author reports partially retained personal settings. |
| `840v4.zip` | `e2c2e2a2277966d034f4818aa5867fef67abff442cc1738c9cbab4572c476aac` | Contains a file named TL-WR840Nv4_RU_0.9.1_3.16_up_boot[170407-rel44306].bin. Origin and image contents are unverified. |
| `tp_recovery.zip` | `f90140328234856d3c081d1f98d4e1801b0816bee5816d47d8fb47520109fa49` | Contains an 8,126,464-byte tp_recovery.bin. Target and origin are unverified. |
| `archer+c20v4_KN-1510_stable_3.8.7.keenetik+city_breed_new.bin.zip` | `81c5cf5c39a636a5cc2b15ba98f668d0680de92571293844097fd364a158b5f6` | [4PDA post #4417](https://4pda.to/forum/index.php?showtopic=715256&st=4400#entry129643880). Full 16 MiB flash dump for a modified Archer C20 v4 with W25Q128, Breed and Keenetic. |
| `breed_manual-en.docx` | `3f54f842e71c5c62aadc078cef33e3a2dea7ebcda886a74bb0ae5b516fc53768` | General English manual. [Official Breed downloads](https://breed.hackpascal.net/). |

| `mtk_openwrt.zip` (in the private archive and Git history; see the [bundle README](../.internal/firmware/reference/router-archives/WR840N-reference-materials/README.md)) | `623369c1a56a1f830f7aae4f60f65f44457ab1295157c65ffdb23adc4183d3cf` | [4PDA post #1592 by kolosok_ev, 2018-07-21](https://4pda.to/forum/index.php?showtopic=786959&st=1580) · [original attachment](https://4pda.to/forum/dl/post/13396472/mtk_openwrt.zip). Contains community OpenWrt images for **TP-Link TL-WR840N v4** and **TL-WR841N v13** (sysupgrade and TFTP-recovery for each). The archive is 18,734,648 bytes and passes ZIP CRC validation. The sysupgrade metadata reports OpenWrt SNAPSHOT `r7490-888a15f`. The author explicitly says that after settings reset calibration is loaded from the unit's own `factory`; selectable alternatives are also described for damaged calibration or an update without reset. Community driver is a comparison reference only, not yet proven identical to the OEM TP-Link module. See [OEM-only driver and per-device calibration task #257](https://github.com/Andrzej1973/padavan-classic-builder/issues/257). Reference only; not a Builder artifact or hardware-validated. |

For future additions record the source, exact board revision, file type and SHA-256. Before committing any binary, verify redistribution terms and check for configuration, credentials and device-specific data. Keep originals containing such data in private storage.
