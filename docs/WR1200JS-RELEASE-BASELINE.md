# WR1200JS release baseline

Owner decision updated 2026-12-15. One GitHub Release contains one ZIP with three Classic images from the same commit.

## Release profiles

| Profile | WebUI | CAKE/SQM | Isolated IoT ra2 |
|---|---|---|---|
| Standard | Classic | Excluded | Excluded |
| SQM | Classic | Included, factory OFF | Excluded |
| IoT | Classic | Excluded | Included, isolated 2.4 GHz |

The shared ZIP contains three TRX images, SHA256SUMS, build verification reports, the router/service guide and Ukrainian and English ra2 instructions. The workflow is the WR1200JS three-image bundle. It builds every profile from one source revision and verifies each image before packaging.

## Verified CI package

Run 49540326707 passed Standard, SQM, IoT and bundle jobs on revision fdf515bdc4f0835532dc51538e2cd41e1667d842. The artifact was downloaded and inspected. All three extracted TRX hashes matched SHA256SUMS.

- Standard WR1200JS_4.4.198.9-15_fdf515bd.trx: 2e123076a8cc29fdf9a9eeba9dfebec3de0cce8162cfe6cdc34b5f4dfc443d26
- SQM WR1200JS_4.4.198.9-15_fdf515bd.trx: 92acd249a6385384a0389396f9dde92a1899fa3a8362e7314c1787cb8050eb00
- IoT diagnostic WR1200JS-IoT-CANDIDATE-fdf515bd.trx: 2fe58b3e6cb845deb635cd4c44123cf8424bde7672ece731e5af9ae9d72143e8

The IoT image is classified as diagnostic in its verification report. The successful bundle job does not itself constitute approval to publish a release.

## IoT physical acceptance on #1696

Firmware 4.4.198.9-1696_1e036a1c was tested on the physical WR1200JS over WG2 on 2026-12-15.

- OFF, Commit and reboot: the new boot ID and IoT boot saved profile disabled were observed. ra2 was DOWN, br-iot absent, and ra0 had carrier.
- ON, Commit and reboot: the first attempt loaded OFF for an undetermined reason. On a repeat with Apply and flash-save confirmation checked separately, the log said IoT boot activation queued. ra2 returned to br-iot with carrier 1, ra0 had carrier 1, and WG2 access returned.
- Editing SSID and password while ON returned stored_in_ram, then OFF reached phase 11 and ra0, ra1 and ra2 stayed DOWN. WebUI reported no response to the IoT authorization request. Reboot restored ra0, ra2 and WG2. The old SSID remained.
- Editing SSID and password with IoT OFF also left all three interfaces DOWN. Commit had no confirmation. After reboot, the new SSID appeared, ra2 remained OFF and ra0 recovered. Password persistence was not verified.

The tested operating rule is Apply, confirm, Commit, confirm, full reboot after every ra2 profile or credential change. Wait until startup completes before changing ra0 or ra1. When ra2 remains saved OFF with an unchanged profile, ordinary ra0/ra1 changes use normal Padavan Apply. See the detailed technical acceptance report and the ra2 guides.

## Source and offline build status

The package preparation tool verified 17 direct and nested dependency
archives in a clean SDK staging tree with a fresh cache. The ZeroTier source
recipe also prepared its pinned Git archive in an isolated network namespace
and reused the prepared tree on the second invocation. Full SDK acquisition,
toolchain setup, firmware compilation and TRX packaging have not been verified
end to end with networking disabled.

## Release gate

Publish the single three-image release after the remaining IoT physical acceptance items pass on the selected release revision. Bind release artifacts to the exact commit, toolchain and effective config. Preserve the three image reports, final ZIP manifest and service/router documentation with the release.
