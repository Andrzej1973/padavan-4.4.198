# Bundle №54 dependency coverage

[GitHub Actions run 52954617642](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) built source revision `e36a656d34a761ccee587c2c5d20187de38d68c2`. The [dependency audit](../DEPENDENCY-LICENSE-AUDIT.md) links each source record to its observed ROMFS path and evidence scope. This matrix names the exact profiles behind those path counts. A listed path can be a symlink or a data directory. Static and built-in components require separate recipe and linker evidence.

Each board ZIP was matched to the aggregate manifest, and each inner TRX or update BIN was matched to its packaged SHA256SUMS before SquashFS was inspected. The TFTP recovery wrappers are outside the profile count.

## Notices in the board ZIPs

The shared [packager helper](../../tools/package-wr1200js-release.py) selects notices from component versions in the profile reports. These counts describe the 17 board ZIPs in bundle №54. A board ZIP can contain multiple profiles.

| Component notice | Board ZIPs containing it |
| --- | ---: |
| Dropbear core, LibTomCrypt and LibTomMath | 17 each |
| Inadyn and MiniUPnPd | 17 each |
| curl, OpenSSL, Text-Template and PCRE2 | 16 each |
| c-ares and tcpdump/libpcap | 15 each |
| NTFS-3G and fuse-lite | 12 each |
| WR1200JS component notice index | 1 |

All 203 report-selected notices matched the pinned archive members byte for byte. The remaining entry, the WR1200JS notice index, matched the tracked index after the workflow's version substitutions. This accounts for all 204 entries under `Notices/`. See the [dependency audit](../DEPENDENCY-LICENSE-AUDIT.md) for licenses preserved in ROMFS or source archives and for unresolved notice coverage.

## Observed paths

| Source ID | ROMFS path | Profile group |
| --- | --- | --- |
| `amneziawg-tools-build-archive` | `/usr/libexec/wrvpn/awg` | G01 (41) |
| `c-ares-security-update` | `/lib/libcares.so.2.19.8` | G02 (40) |
| `curl-wr1200js-candidate` | `/lib/libcurl.so.4.8.0` | G03 (42) |
| `dosfstools-build-source` | `/sbin/dosfsck` | G04 (32) |
| `dropbear-wr1200js-candidate` | `/usr/bin/dropbearmulti` | G05 (43) |
| `eudev-evidence-build-archive` | `/lib/libudev.so.1.6.3` | G04 (32) |
| `getdns-build-source` | `/usr/sbin/stubby` | G02 (40) |
| `https-dns-proxy-wr1200js-candidate` | `/usr/sbin/https_dns_proxy` | G02 (40) |
| `inadyn-wr1200js-candidate` | `/bin/inadyn` | G05 (43) |
| `libqrencode` | `/usr/bin/qrencode` | G01 (41) |
| `libyaml-build-source` | `/usr/sbin/stubby` | G02 (40) |
| `mbedtls` | `/lib/libmbedtls.so.2.28.8` | G02 (40) |
| `miniupnpd-update` | `/usr/bin/miniupnpd` | G05 (43) |
| `mipsel-linux-uclibc-ssp-toolchain` | `/lib/libuClibc-1.0.48.so` | G05 (43) |
| `mt7628-vendor-radio-donor` | `/lib/modules/4.4.302/kernel/drivers/net/wireless/mediatek/mt7628_ap/mt7628_ap.ko` | G06 (4) |
| `ndisc6-build-source` | `/usr/bin/ndisc6` | G01 (41) |
| `ntfs-3g-security-update` | `/sbin/ntfs-3g` | G04 (32) |
| `openssl35-wr1200js-candidate` | `/lib/libssl.so.3` | G03 (42) |
| `padavan-kernel-userspace-base` | `/bin/busybox` | G05 (43) |
| `pcre2-wr1200js-candidate` | `/lib/libpcre2-8.so.0.17.0` | G01 (41) |
| `privoxy-build-source` | `/usr/sbin/privoxy` | G01 (41) |
| `tcpdump-wr1200js-candidate` | `/usr/sbin/tcpdump` | G02 (40) |
| `usb-modeswitch` | `/bin/usb_modeswitch` | G07 (33) |
| `usb-modeswitch-data` | `/etc_ro/usb_modeswitch.d` | G07 (33) |
| `vlmcsd-svn1113-build-archive` | `/usr/bin/vlmcsd` | G02 (40) |
| `wireguard-tools-build-archive` | `/usr/libexec/wrvpn/wg` | G01 (41) |
| `zerotier-one-build-source` | `/usr/bin/zerotier-one` | G02 (40) |

## Profile groups

| Group | Builder IDs and profiles |
| --- | --- |
| G01 | `a3004ns` (IoT, SQM, Standard); `mi-3` (SQM, Standard); `mi-3-spi` (SQM, Standard); `mi-4` (IoT, SQM, Standard); `mi-4c` (SQM, Standard); `mi-mini` (SQM, Standard); `mi-r3g` (IoT, SQM, Standard); `mi-r3gv2` (IoT, SQM, Standard); `newifi` (IoT, SQM, Standard); `newifi-mini` (SQM, Standard); `newifi3` (IoT, SQM, Standard); `rt-ac1200gu` (IoT, SQM, Standard); `rt-n56u` (Standard); `rt-n56ub1` (IoT, SQM, Standard); `snr-me1` (IoT, SQM, Standard); `wr1200js` (IoT, SQM, Standard) |
| G02 | `a3004ns` (IoT, SQM, Standard); `mi-3` (SQM, Standard); `mi-3-spi` (SQM, Standard); `mi-4` (IoT, SQM, Standard); `mi-4c` (SQM, Standard); `mi-mini` (SQM, Standard); `mi-r3g` (IoT, SQM, Standard); `mi-r3gv2` (IoT, SQM, Standard); `newifi` (IoT, SQM, Standard); `newifi-mini` (SQM, Standard); `newifi3` (IoT, SQM, Standard); `rt-ac1200gu` (IoT, SQM, Standard); `rt-n56ub1` (IoT, SQM, Standard); `snr-me1` (IoT, SQM, Standard); `wr1200js` (IoT, SQM, Standard) |
| G03 | `a3004ns` (IoT, SQM, Standard); `archer-c20-v4` (Performance, Standard); `mi-3` (SQM, Standard); `mi-3-spi` (SQM, Standard); `mi-4` (IoT, SQM, Standard); `mi-4c` (SQM, Standard); `mi-mini` (SQM, Standard); `mi-r3g` (IoT, SQM, Standard); `mi-r3gv2` (IoT, SQM, Standard); `newifi` (IoT, SQM, Standard); `newifi-mini` (SQM, Standard); `newifi3` (IoT, SQM, Standard); `rt-ac1200gu` (IoT, SQM, Standard); `rt-n56ub1` (IoT, SQM, Standard); `snr-me1` (IoT, SQM, Standard); `wr1200js` (IoT, SQM, Standard) |
| G04 | `a3004ns` (IoT, SQM, Standard); `mi-3` (SQM, Standard); `mi-3-spi` (SQM, Standard); `mi-mini` (SQM, Standard); `mi-r3g` (IoT, SQM, Standard); `newifi` (IoT, SQM, Standard); `newifi-mini` (SQM, Standard); `newifi3` (IoT, SQM, Standard); `rt-ac1200gu` (IoT, SQM, Standard); `rt-n56ub1` (IoT, SQM, Standard); `snr-me1` (IoT, SQM, Standard); `wr1200js` (IoT, SQM, Standard) |
| G05 | All profiles in the image inventory below |
| G06 | `archer-c20-v4` (Performance, Standard); `mi-4c` (SQM, Standard) |
| G07 | `a3004ns` (IoT, SQM, Standard); `mi-3` (SQM, Standard); `mi-3-spi` (SQM, Standard); `mi-mini` (SQM, Standard); `mi-r3g` (IoT, SQM, Standard); `newifi` (IoT, SQM, Standard); `newifi-mini` (SQM, Standard); `newifi3` (IoT, SQM, Standard); `rt-ac1200gu` (IoT, SQM, Standard); `rt-n56u` (Standard); `rt-n56ub1` (IoT, SQM, Standard); `snr-me1` (IoT, SQM, Standard); `wr1200js` (IoT, SQM, Standard) |

## Image inventory

| Builder ID / profile | Image SHA-256 |
| --- | --- |
| `a3004ns/IoT` | `b4a4cde4f60fd20c10a450bbcc7f32d7f3f5558ed73bee6e309ae07db9486f05` |
| `a3004ns/SQM` | `2fdf89de30e48c85b58c9e7843dbc5347a6f7628d1d3e4b76a65063fa22aa6b2` |
| `a3004ns/Standard` | `2c2425c89dcd8c306a8c702b37936462b8a16584fabec261d791fc649359808b` |
| `archer-c20-v4/Performance` | `25b2df1a278f02cc749072e7ff7bff88f354469d5ca0f2cf66c3363b808bf2bd` |
| `archer-c20-v4/Standard` | `cb0f473a73925d1814f708081ebc74884b1dc3c3ca65357ccc961eac68db2e3f` |
| `mi-3-spi/SQM` | `bb5c1baaceb7bddbcd40056614997fc5f2d66b8efcafd02ec77c73b3ba046c08` |
| `mi-3-spi/Standard` | `69eb17c93c93a0a72c1ba7f1836ab0620990f312542cd31638ba45237d3bae8d` |
| `mi-3/SQM` | `725bfe38a06c07a42c179ff1215b7aa5d55356dcbd00e0daab23309c095cedfa` |
| `mi-3/Standard` | `a70a470d256a2672670a9afdc20a799b60086ac82343d39990855a26b666a94f` |
| `mi-4/IoT` | `a2d0257c9557ae084d5f016e7c0c7c32eadad1b4a9cc9f1f74705f7e5ef9a83b` |
| `mi-4/SQM` | `26bd6f7c92b5984281745cf5ce4c8492535675bdaf5f45875e0a847e01ed126d` |
| `mi-4/Standard` | `af883eb5b7d309bc79bcd5b814ad4d7043572a625d70f4e6ab8bac70e0a352a7` |
| `mi-4c/SQM` | `9de357f275add8196c4d51b6b91bd4f170f3cd2808d51de3308433ea1a7b7ef1` |
| `mi-4c/Standard` | `2026cc749e676c37bf20ce08e5597cecfb08c0b009b902fabcb75eb0c196d41e` |
| `mi-mini/SQM` | `21fab26eadaa2e7902913eaa58645cb86af8e186c1ee95590ba467f4f803b8c9` |
| `mi-mini/Standard` | `afe2319b2e75e543863d07627adaa9ed4f207360dc006abdf34288a93540cc2d` |
| `mi-r3g/IoT` | `7212f1492345794c694cee5b21ffe49263eca10dd878f46fd5de6f87f7612554` |
| `mi-r3g/SQM` | `7ffbbf4723d1223bff5c1a20c4636de1841ef83f0464b18a26a5661675515f12` |
| `mi-r3g/Standard` | `8f9efb170a66a6eb41e2353544a42702e9319c24f31664f192510918dcdda460` |
| `mi-r3gv2/IoT` | `33d97b113057f03efbc44e795469c31bb52d28925037c24d6aeab7bcb83b4e5b` |
| `mi-r3gv2/SQM` | `f0e087a7dfd5f0c554f63cab03e88fbe17b795011a0c710d5fc7a94e97c3f2c0` |
| `mi-r3gv2/Standard` | `ddbd47eec78ec0756fe607386d39e156dbde4941d791d8acfaa6c65865eeb708` |
| `newifi-mini/SQM` | `5b242883d07fbf7dae06d1ca42ea0a539144ae1f9aa3419a4dc7b879b6937c43` |
| `newifi-mini/Standard` | `450241e64e43ce62e5656e441c85fb424b83d9b129dced87924958cca978f9f9` |
| `newifi/IoT` | `536bda486f24759f06d9d38cb6ff3c7611268012463b9224fcafe8c4d251e561` |
| `newifi/SQM` | `e69495635e5cfb94a3851ca1f29395c4f075380b37336438e210074aacb3145b` |
| `newifi/Standard` | `b007f2ae69e5a130999405bc837c9e6463fe7ec29adceae6d5fcc3737e9d0073` |
| `newifi3/IoT` | `05ba6868fcb20f8aa5315d78b016c40f22029c4fe9b0f638e8bc55b8e8ebc924` |
| `newifi3/SQM` | `31083b55d8050abc7e2df8a227c944096bafdf3f4ae62de1306b39018abf5502` |
| `newifi3/Standard` | `3e8397cc2c4f3e634b97200534086d5667b20e6b771c0507e6b00bfa68a0dc93` |
| `rt-ac1200gu/IoT` | `baa8101dcdbcf23136e13600f468598fd22e67f46cfdd98c3c6af11828599ebd` |
| `rt-ac1200gu/SQM` | `5439669c047aedb12b47ce294f2599a0736b013afca4a3f309f5ffd55e3a1c7e` |
| `rt-ac1200gu/Standard` | `2671f3eea22ec7dd587cb182bf4564557de6455b8079af36a006c7ae7aef1be5` |
| `rt-n56u/Standard` | `3a9ebabb70a31ce76f57b180897270bdc2466f1d91920959ab4aff266ca52820` |
| `rt-n56ub1/IoT` | `e76c5bd24d639f08955da00fa4095cae51e05fe140912db90e02ae8523e2a52f` |
| `rt-n56ub1/SQM` | `881a6b715adbe65f11f6e60f30b322b8508e94c48e0693cb46b1000ba5ccd401` |
| `rt-n56ub1/Standard` | `ca54fbca922da6349966de4b7fb1d7c49a1f202a2f48875af2355a3dd44950c6` |
| `snr-me1/IoT` | `feac3210c7a1802e727b6506312b825fb67954e5540a5e4ae40c5f6701d3365b` |
| `snr-me1/SQM` | `e102e57646413e4a7ffdc84f7859a62a57956534439509e92f56dbd43012f50e` |
| `snr-me1/Standard` | `a022a74fbd3ad2fc448583c130000611b2743caa002516ce6384cb6ae332f273` |
| `wr1200js/IoT` | `1b726997068d46735537a3d7d1589a8a9310fe663d2b17dd1e229ca6a57ae79c` |
| `wr1200js/SQM` | `b22559a8f18d00f98d2103756b504bf3a9f3b57a27edf81fb027e8a8a47d6560` |
| `wr1200js/Standard` | `2e42918847de25bf5955d3a1a2deec98e2eba6cdef3e521d914b819e54b1221f` |
