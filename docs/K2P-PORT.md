# Phicomm K2P A1/A2 port

Target Linux 4.4.302 on the unmodified MediaTek K2P A1/A2. This
candidate is at hardware-contract review. B-series and USB variants
require their own hardware contracts.

| Item | Evidence and integration checkpoint |
| --- | --- |
| SoC and RAM | The preserved K2P profile selects MT7621 and 128 MiB. Compare the MT7621 recipient recipe before adding board-specific preparation. |
| Radio | The donor selects MT7615 DBDC with 2x2 antennas in each band and preserves its board-specific L1 profile and SKU data. Locate and verify the corresponding OEM driver, firmware and license at the pinned SDK revision. Check the two AP interfaces and the steering ABI independently before enabling steering. |
| Ethernet | Verify the physical LAN/WAN order against the board reference and adapt it to the Linux 4.4 switch backend. |
| Flash | The hardware reference shows SPI NOR, protected boot/environment and Factory partitions, and a firmware region starting at 0xA0000. Establish the Padavan writable boundaries, storage needs and OEM image header separately before setting a package size limit. |
| Calibration and MAC | The hardware reference uses Factory data and documents separate MAC handling for 5 GHz. Verify OEM offsets and address derivation for both APs and Ethernet. Preserve Factory as read-only. |
| USB | The stock donor identifies zero USB ports. Use the existing no-USB image checks. |

The primary Padavan reference is the preserved K2P board directory
from vipshmily/padavan-4.4 revision
c25283e915a2a00a763774dd255b14aff997285e. The [pinned OpenWrt
DTS](https://github.com/openwrt/openwrt/blob/3ea6125c501e3adc81227cc69fb9e28eec69f2b8/target/linux/ramips/dts/mt7621_phicomm_k2p.dts)
is hardware cross-check evidence. Its driver and image format are
outside this recipe.

The next gate is a K2P-specific kernel/radio probe. After the probe,
verify Classic AP control, ROMFS, image header and size, then use
the existing packager and artifact checks for the supported profiles.
No image or physical test evidence exists for this Builder port yet.

## Pinned SDK and flash findings

The pinned SDK contains the MediaTek vendor MT7615 driver and its
MT7615_AP build entry. The Makefile selects PCI support for
CONFIG_CHIP_MT7615E and has a CONFIG_DBDC_MODE path. The identity
match to firmware supplied for K2P A1/A2 remains unverified. The
pinned driver file chips/mt7615.c (Git blob
ee7332c88a345656bf77cab4d2be0ca3ab3cb124) carries a prior-written-consent
notice for source changes. Review applicable permissions before any
driver adaptation. No replacement driver has been selected.

The pinned DTS gives the following half-open ranges for 16 MiB SPI NOR.

| Region | Start | End | DTS policy |
| --- | ---: | ---: | --- |
| U-Boot | 0x000000 | 0x030000 | Read-only |
| U-Boot environment | 0x030000 | 0x040000 | Read-only |
| Factory | 0x040000 | 0x050000 | Read-only |
| permanent_config | 0x050000 | 0x0A0000 | Read-only |
| firmware | 0x0A0000 | 0x1000000 | uImage split |

The firmware region is 0xF60000 bytes (16,121,856 bytes). That is the
OpenWrt partition size. The Padavan image cap and OEM upgrade container
remain open until the stock loader and persistent storage layout are verified.

## Padavan donor layout divergence

The pinned Padavan SDK already supplies k2p.dts. Its K2P kernel
configuration selects that DTB, the MT7615E first radio, DBDC and
MT7615_AP as a module. This is a candidate for an isolated compile
probe with the driver sources unchanged.

The donor DTB includes mt7621-spi-16m-layout.dtsi. This layout treats
0x030000 as Config where the pinned OpenWrt DTS protects U-Boot
environment. The donor firmware starts at 0x050000, overlapping the
entire permanent_config region reserved in the OpenWrt DTS. The donor
then reserves 0x0F80000–0x1000000 for Storage, inside the OpenWrt
firmware region. The donor table does not mark its Bootloader, Factory
or whole-flash partition read-only. Consequently the donor layout does
not establish a safe writable map for stock A1/A2. Verify the actual
stock partition table and loader header before enabling image packaging
or persistent writes. A compile probe may inspect the existing DTB
without publishing a flashable image.

The [original K2P board support commit](https://github.com/openwrt/openwrt/commit/a4c84b2d734f0cba40b3d0a2183dbf221e7356e5)
already uses these same five SPI regions and identifies the PCIe MT7615D
as a single chip serving both bands concurrently in DBDC mode. This
corroborates the boundary conflict with the Padavan donor. The original
commit describes U-Boot UART/TFTP loading, which does not establish the
stock WebUI upgrade container or a safe placement for Padavan Config
and Storage on an unmodified A1/A2.

A [community K2P report](https://ericclose.github.io/phicomm-k2p-Padavan.html)
records the device MTD table before bootloader replacement. It lists
permanent_config as 0x50000 bytes and firmware as 0xF60000 bytes, matching
the OpenWrt partition sizes. It labels the 64 KiB region after Bootloader
as Config, whereas OpenWrt labels that region U-Boot environment. Keep
that region protected until its contents and use are confirmed for each
supported stock revision. This report does not verify the stock WebUI
container or the persistence layout for Padavan.

### Image capacity and recovery evidence

The [OpenWrt image recipe at the same pinned revision](https://github.com/openwrt/openwrt/blob/3ea6125c501e3adc81227cc69fb9e28eec69f2b8/target/linux/ramips/image/mt7621.mk)
sets `IMAGE_SIZE := 15744k`, exactly `0xF60000`. This is the entire firmware
partition in that DTS. The original OpenWrt support commit describes a
UART-selected TFTP operation that writes to flash. Its board recipe
does not define a separate OEM WebUI factory container. The description
therefore supplies evidence for the OpenWrt recovery path, but leaves the
stock loader erase length and the OEM WebUI format unresolved.

Use the lower candidate cap of `0xED0000` for Padavan size checks: the
difference is exactly nine 64 KiB erase blocks for the proposed Config
and Storage regions. Acceptance needs the write length and address for the
specific loader revision and upgrade method: verify whether they are
derived from the upload or fixed to the whole firmware partition. The
proposed tail cannot be assumed to survive an upgrade that erases that
whole partition.

## Persistence layout candidate

The SDK NVRAM driver opens the MTD partition named Config, and
mtd_storage.sh writes and erases the partition named Storage. Do not
reuse the factory Config/U-Boot environment address for Padavan NVRAM.

One candidate reserves nine 64 KiB erase blocks at the end of the
documented firmware region. The proposed half-open ranges are firmware
[0x0A0000, 0xF70000), Padavan Config [0xF70000, 0xF80000), and Padavan
Storage [0xF80000, 0x1000000). The resulting candidate firmware cap is
0xED0000 (15,532,032 bytes). This leaves all regions below 0x0A0000
outside the Padavan writable ranges. The proposal requires verification
of fixed bootloader erase bounds, the image header and upgrade path,
and unambiguous MTD lookup for the relocated Config. Do not use the
candidate as an installable layout until those checks pass.

## Classic radio integration evidence

The pinned K2P board.mk defines BOARD_MT7615_DBDC. Its l1profile.dat
selects a 16 KiB EEPROM window at offset zero within the radio data and
lists main interfaces ra0 and rax0. The SDK shared/netutils.h maps 2.4 GHz
to rax0 (guest rax1) and 5 GHz to ra0 (guest ra1) for this board. The
SDK rc/net_wifi.c already has MT7615 DBDC branches for interface
lifecycle. Preserve these names and the two board-specific SKU tables
when staging Classic, and verify both main and guest interfaces in the
final image. Runtime operation and the steering ABI remain unverified.

The local Linux 4.4.302 probe produced and decoded k2p.dtb, SHA-256
7488e78d28dfff57c97cc3b8e4f0d7ae57c7a8f234101865db3303d9280a834e.
It retains the conflicting donor layout described above. This establishes
DTB construction with the pinned SDK and SSP toolchain only.

## Wired and image integration checkpoints

The donor DTS includes mt7621-raeth-gmac2.dtsi. It stages two gigabit
GMACs and uses eth2 for LAN and eth3 for WAN. The pinned OpenWrt DTS
maps LAN1 through LAN4 to switch ports 0 through 3 and WAN to PHY 4.
Use those as explicit port-order checks when adapting the Classic switch
backend. The name mapping alone does not establish physical port behavior.

The SDK vendors/Ralink/Makefile invokes mkimage to put a U-Boot uImage
header before the aligned compressed kernel and rootfs, even though its
output filename ends in .trx. The effective K2P kernel enables the
uImage MTD parser, which bounds rootfs to the firmware partition.
Check the actual container header and rootfs offset before packaging.
The SDK format does not establish acceptance by the stock WebUI.

## Probe configuration correction

The first pinned-SDK kernel/modules probe reached target compilation
but failed at xt_FULLCONENAT.o. The donor config enables
NETFILTER_XT_TARGET_FULLCONENAT without NF_CONNTRACK_EVENTS, while
the implementation requires the conntrack event notifier API.
Use NF_CONNTRACK_EVENTS=y, consistent with the Builder recipient
binding, so the existing Full Cone NAT selection is preserved. The
retry reuses the same SDK and compiler after the first make terminates.

Run the corrected compile probe through
[Phicomm K2P kernel probe](../.github/workflows/k2p-kernel-probe.yml).
The workflow verifies the pinned SDK archive and SSP toolchain, applies
the Linux 4.4.302 update, enables NF_CONNTRACK_EVENTS, checks the
effective K2P/AP/DBDC selectors and compiles with ccache. The evidence
artifact contains the build log, effective kernel configuration, decoded
DTB, ELF and module metadata, checksums and ccache statistics when the
corresponding steps succeed. This workflow does not assemble ROMFS or
produce an installable image.

The [first corrected CI run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52608093610)
uses revision dc4462af771f0ed66f8da9dfbb8836aa97223944.

The corrected CI run passed. Its evidence records a MIPS32 R2
mt_7615e.ko with vermagic 4.4.302 and linked BndStrg_MsgHandle and
BndStrg_send_BTM_req symbols. The recorded SHA-256 values are
b78f666f7a9f5350288fda8c21e0c8509e36e7498992476b41a59be6cab681e6
for vmlinux and
d89104359b01cef61a0f52baf721787228ea6d9f72b07981748954b713a3028c
for mt_7615e.ko. The decoded DTB retained the donor layout and matched
the preceding local DTB checksum. ccache recorded 50 hits from 1,691
cacheable calls. This closes the corrected compile probe. No ROMFS,
installable image, or physical runtime is covered by this run.

## Standard ROMFS candidate

The [candidate configuration](../.internal/firmware/boards/profiles/reference/k2p.config)
starts from the existing USB-free MT7621 Classic profile of Mi Router
3G v2, with the K2P product ID selecting its own SDK board files.
It retains the existing shared service selectors, including Zapret2,
IPSet and HTTPS feed retrieval via curl. Band Steering remains excluded
from this initial ROMFS candidate pending the MT7615 service ABI check.
The candidate is outside the admitted board catalog. The ROMFS evidence below
does not establish the compressed firmware size.

## Standard ROMFS verification

[Run 52611362590](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52611362590)
at c0de4d91f7 staged the MT7615 module, board radio data, Classic
WebUI, nfqws2 and the IPSet refresh script. The run failed kernel
parity because it compared the MT7615-specific radio selection, client
limit and MAC handling against the WR1200JS radio configuration.
[Run 52711721644](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52711721644)
tests the adjusted parity rules at b686819251. Commit 153ebe5c9e adds
byte-for-byte checks of the vendor radio files for a subsequent run.
Neither staged file evidence nor kernel parity proves radio operation
or the size of the compressed firmware image.

The adjusted run passed. The downloaded kernel-parity.json reports success with empty missing-services and hardware-difference lists. The ROMFS inventory contains mt_7615e.ko, l1profile.dat, nfqws2, wr-classic-ipset-refresh and the Classic index page. Packaging was skipped as intended. A separate run at the current revision is needed for the byte-for-byte assertions. Stock loader write bounds, upgrade format and compressed image size remain open.

[Run 52743895443](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52743895443) passed at 0f7da9f3dde2c13fefa5191753ef7a222f820bc4 with the K2P ROMFS file comparisons from 153ebe5c9e enabled. The downloaded kernel-parity.json reports success with empty missing-services and hardware-difference lists. This completes the Standard ROMFS check for that revision. Image packaging was skipped. It does not establish flash compatibility or runtime behavior.

## Independent Padavan TRX reference

The [TW641 K2P build](https://github.com/TW641/padavan-4.4/releases/tag/build-K2P-20261110-0127)
at `13b0257cafa68624179096126cf88f37145f4759` is a comparison fixture for the
build reports and TRX structure. The supplied ZIP matched the release asset
SHA-256 `5fdad43f4ffadbd9785f38e5bf785287ca56aa3491fa815228fd8d2c15fbe403`.
Its 8,308,496-byte TRX has uImage magic `0x27051956`, board identifier
`K2P`, and SquashFS magic at image-relative offset `0x192680`. Use these as
reference observations for the image parser, not as fixed expected sizes or
offsets for a different build.

The [TW641 board directory](https://github.com/TW641/padavan-4.4/tree/13b0257cafa68624179096126cf88f37145f4759/trunk/configs/boards/K2P)
has identical Git blobs for board.h, board.mk, l1profile.dat and both MT7615
SKU tables compared with our pinned vipshmily SDK. Retain the current files.
The kernel configuration differs. Compare relevant selections independently
against Linux 4.4.302, retaining the current toolchain and service profile.

The TW641 DTS inherits the donor map with firmware at flash offset
`0x050000`, which overlaps stock permanent_config. Keep the separately
researched `0x0A0000` layout and its own acceptance checks. The release
provides build evidence and does not document hardware acceptance or a
matching stock U-Boot upgrade path.

### Breed installation reference

[EricClose's K2P report](https://ericclose.github.io/phicomm-k2p-Padavan.html)
documents an A2 unit originally on stock 22.7.8.5, the K2P-specific
`breed-mt7621-phicomm-k2p.bin`, and an older Padavan TRX uploaded through the
Breed WebUI. Use it as evidence for a separate Breed installation route.
It does not establish a write address or erase window for the exact loader
used with the TW641 TRX. Before distributing our Breed variant, match the
loader version and layout, verify the firmware-only write window and Factory
access, then independently verify our Linux 4.4.302 image. Keep the existing
Builder and stock-layout candidate separate from any Breed-specific recipe.

## Compressed Standard image measurement

[Run 52747482110](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52747482110)
failed because ROMFS compression and TRX assembly used different image
directories. Fix b2660fbb85 shares the directory between both SDK targets.

[Run 52766077174](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52766077174)
passed with board K2P and romfs_only=true at
9eed48593376e03b27277d67e5a3983a3949f7dd. The downloaded
K2P-Standard-evidence artifact contains size-probe.json and
kernel-parity.json. Kernel parity passed with no missing services or
reported hardware differences. The compressed Standard candidate measured
12,433,173 bytes, leaving 3,098,859 bytes under the provisional 15,532,032-byte
limit. The candidate uses the donor DTB for measurement. Only the diagnostic
evidence was uploaded. No installable TRX, installer ZIP or physical
acceptance is established by this run.

### Stock and Breed acceptance

The [archived K2P U-Boot SPI implementation](https://github.com/jwangac/u-boot/blob/7f2a9afed0f4492aafa73e87da48e6962f6d11f5/Phicomm-K2P/drivers/spi_flash.c#L1165-L1261)
limits the SPI image write to the transferred byte count, while its separate
[erase command](https://github.com/jwangac/u-boot/blob/7f2a9afed0f4492aafa73e87da48e6962f6d11f5/Phicomm-K2P/drivers/spi_flash.c#L1329-L1346)
erases the whole firmware window, including the proposed settings tail.
Match those paths to the actual stock loader revision before claiming
settings survival. Build and verify the protected stock DTB and exact
installer format before packaging. The Breed route described above needs its
own verified loader and layout. The TW641 image remains a format reference.
