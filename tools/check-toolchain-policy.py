#!/usr/bin/env python3
"""Fail if firmware workflows or current documentation select a retired MIPS toolchain."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ssp_revision = "b029270fd2c2e0eb00b770d34b4237ab76037cc4"
ssp_release = "toolchain-source-ssp-v1"
legacy_markers = (
    "toolchain-source-candidate-v1",
    "build-toolchains-v1",
    "723466301",
    "723466303",
    "723985597",
    "723985599",
    "de412846a5d057faf132b2463aa29c24f77c79c744f4181c1a287bbeaf1d7256",
    "928db92fb2dd2d9f7cc540a40cbadaa2224b582e7b186f46c743d458ad768dc6",
)


def read(path):
    return (root / path).read_text(encoding="utf-8")


wr = read(".github/workflows/build-padavan-4.4-wr1200js.yml")
three = read(".github/workflows/build-wr1200js-three-images.yml")
multi = read(".github/workflows/build-multiple-boards.yml")
router_bundle = read(".github/workflows/router-firmware-bundle.yml")
asus_workflow = read(".github/workflows/rt-ac1200gu-kernel.yml")

assert "default: ssp" in wr, "WR1200JS must default to the current SSP toolchain"
assert "bash tools/toolchain/fetch-ssp-candidate.sh ssp-toolchain" in wr
assert f"--ssp-revision {ssp_revision}" in wr
assert "default: source" not in wr
assert "toolchain_variant == 'source'" not in wr
assert "toolchain_variant == 'pinned'" not in wr

assert "toolchain_variant: ssp" in three, "Three-profile WR bundle must always use SSP"
assert "inputs.stack_protection" not in three
assert "stack_protection:" not in router_bundle
bundle_triggers = router_bundle.split("permissions:", 1)[0]
assert "workflow_dispatch:" in bundle_triggers and "push:" not in bundle_triggers
assert "publish_releases:" not in router_bundle
assert "default: true" in router_bundle.split("rebuild_all:", 1)[1].split("permissions:", 1)[0]
assert "  release:" not in router_bundle
assert "publish-bundle-releases.py" not in router_bundle
assert "retention-days: 3" in router_bundle
bundle_boards = ("wr1200js", "mi-mini", "mi-4", "rt-ac1200gu", "snr-me1", "mi-r3gv2",
                 "mi-r3g", "newifi", "newifi3", "a3004ns")
for index, board in enumerate(bundle_boards):
    job = router_bundle.split(f"  {board}:\n", 1)[1]
    if index + 1 < len(bundle_boards):
        job = job.split(f"\n  {bundle_boards[index + 1]}:\n", 1)[0]
    else:
        job = job.split("\n  bundle:\n", 1)[0]
    assert "publish_release:" not in job, f"{board}: child build must not publish independently"
    assert "contents: read" in job and "contents: write" not in job, f"{board}: build job has excess permission"
assert "name: router-firmware-bundle" in router_bundle
assert "name: router-firmware-bundle-manifest" in router_bundle
assert "board packager" in router_bundle
assert "actions/runs/$run/artifacts?per_page=100" in router_bundle
assert "Previous bundle manifest is absent or expired" in router_bundle
assert not (root / "tools/repository/publish-bundle-releases.py").exists()
assert not (root / "tools/repository/check-bundle-release-publish.py").exists()
asus_bundle_job = router_bundle.split("  rt-ac1200gu:", 1)[1].split("\n  snr-me1:", 1)[0]
assert "contents: read" in asus_bundle_job and "actions: read" in asus_bundle_job
assert "publish_release:" not in asus_workflow and "  release:" not in asus_workflow
for path in (
    ".github/workflows/package-mi-4-three-images.yml",
    ".github/workflows/snr-me1-kernel.yml",
    ".github/workflows/mt7621-recipient-firmware.yml",
    ".github/workflows/package-mi-r3gv2-three-images.yml",
    ".github/workflows/mi-mini-radio-probe.yml",
    ".github/workflows/build-wr1200js-three-images.yml",
):
    workflow = read(path)
    assert "publish_release:" not in workflow, f"{path}: child release switch must be removed"
    assert "  release:" not in workflow, f"{path}: child workflow must not publish independently"
assert "options: [ssp]" in multi and "default: ssp" in multi
assert "inputs.toolchain_variant || 'source'" not in multi

r4 = read(".github/workflows/mi-4-standard-kernel.yml")
firmware_step = r4.split("- name: Build R4 integration firmware and stage ROMFS", 1)[1].split(
    "- name: Link the R4 ra2 module", 1,
)[0]
assert 'kernel="$PWD/sdk/trunk/linux-4.4.x"' in firmware_step, "R4 firmware step must reinitialize kernel path"
assert 'compiler=$(find "$PWD/toolchain" -path' in firmware_step
assert 'cross=${compiler%gcc}' in firmware_step, "R4 firmware step must reinitialize target compiler prefix"
assert "python3 tools/check-mi-4-iot-source-order.py" in r4

direct_firmware_workflows = (
    ".github/workflows/rt-ac1200gu-kernel.yml",
    ".github/workflows/mi-4-standard-kernel.yml",
    ".github/workflows/snr-me1-kernel.yml",
    ".github/workflows/mi-r3gv2-dtb.yml",
    ".github/workflows/mi-mini-radio-probe.yml",
    ".github/workflows/zapret2-candidate.yml",
    ".github/workflows/band-steering-abi.yml",
    ".github/workflows/build-padavan-4.4-control.yml",
)
for path in direct_firmware_workflows:
    text = read(path)
    assert "bash tools/toolchain/fetch-ssp-candidate.sh" in text, f"{path}: missing SSP fetch"
    assert f"--ssp-revision {ssp_revision}" in text, f"{path}: missing pinned SSP revision"

owned = json.loads(read("configs/owned-ssp-toolchain.json"))
assert owned["release"].endswith("/releases/tag/" + ssp_release)
assert {f["filename"] for f in owned["files"]} == {
    "result.json", "mipsel-linux-uclibc-source-candidate.tar.xz"
}
fetcher = read("tools/toolchain/fetch-ssp-candidate.sh")
assert "owned-ssp-toolchain.json" in fetcher
assert "SSP_TOOLCHAIN_MANIFEST" in fetcher
assert "manifest_rows" in fetcher
assert "916707571" not in fetcher and "916707573" not in fetcher
for path in (
    "tools/package-wr1200js-three-images.py",
    "tools/package-wr1200js-release.py",
    "tools/package-rt-ac1200gu-three-images.py",
    "tools/package-mi-mini-release.py",
):
    packager = read(path)
    assert "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f" in packager, path
assert "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f" in read(
    "tools/package-mi-4-three-images.py"
), "R4 packager must enforce the current SSP archive hash"
assert "hardware_tested\": False" in read("tools/package-mi-mini-release.py")
assert "publish-bundle-releases.py" not in read(".github/workflows/router-firmware-bundle.yml")
snr_capability = json.loads(read("tools/wifi-capabilities/boards/snr-me1.json"))
snr_roaming = snr_capability["features"]["roaming_5ghz"]
assert snr_capability["board"] == "SNR-ME1"
assert snr_roaming["radio"] == "MT7610E" and snr_roaming["build_verified"] is True
assert snr_roaming["runtime_verified"] is False and snr_roaming["extended_capabilities_bit"] == 19
wnm_verifier = read("tools/verify-wifi-5g-wnm-image.py")
assert "mt7610_capability_manifest_checks" in wnm_verifier
assert "tools/wifi-capabilities/boards/snr-me1.json" in read(".github/workflows/snr-me1-kernel.yml")
catalog = json.loads(read("boards.json"))
snr_bundle = next(board["bundle"] for board in catalog["boards"] if board["id"] == "snr-me1")
assert "tools/**" in snr_bundle["paths"]
assert snr_bundle["workflow"] == ".github/workflows/mt7621-recipient-firmware.yml"
service_gate_workflows = (
    ".github/workflows/build-padavan-4.4-wr1200js.yml",
    ".github/workflows/mi-mini-radio-probe.yml",
    ".github/workflows/mi-4-standard-kernel.yml",
    ".github/workflows/rt-ac1200gu-kernel.yml",
    ".github/workflows/snr-me1-kernel.yml",
    ".github/workflows/mi-r3gv2-dtb.yml",
)
for path in service_gate_workflows:
    assert "verify-shared-service-versions.py" in read(path), f"{path}: missing final-ROMFS service version gate"

for path, board in (
    (".github/workflows/mi-4-standard-kernel.yml", "MI-4"),
    (".github/workflows/rt-ac1200gu-kernel.yml", "RT-AC1200GU"),
    (".github/workflows/snr-me1-kernel.yml", "SNR-ME1"),
    (".github/workflows/mi-r3gv2-dtb.yml", "MI-R3Gv2"),
):
    workflow = read(path)
    assert "check-recipient-config-parity.py --board " + board in workflow, f"{path}: service config parity gate is missing"

profile_selector = wr.split("      - name: Select WR1200JS SQM configuration", 1)
assert len(profile_selector) == 2, "WR1200JS profile selector step is missing"
assert "check-owned-toolchains.py" in profile_selector[0], (
    "Recipient parity must read the WR1200JS Standard selectors before SQM mutates the config"
)
source_retry = profile_selector[1].split("      - name: Check source retry timeout and lock regressions", 1)
assert len(source_retry) == 2, "WR1200JS source retry regression step is missing"
assert "check-owned-toolchains.py" not in source_retry[1].split("      - name:", 1)[0], (
    "Recipient parity must not run after WR1200JS SQM config mutation"
)

mini_workflow = read(".github/workflows/mi-mini-radio-probe.yml")
ipset_prepare = mini_workflow.find("python3 tools/ipset/prepare.py")
navigation_prepare = mini_workflow.find("python3 tools/services-nav/prepare-unified-nav.py \"$PWD/kernel-source\"")
assert ipset_prepare >= 0 and navigation_prepare > ipset_prepare, (
    "Mi Mini must stage enabled IPSet UI and service before validating unified navigation"
)
for marker in (
    'test -x "$romfs/sbin/ipset"',
    'test -x "$romfs/usr/sbin/wr-classic-ipset-$action"',
    'Advanced_Services_IPSet.asp',
    'name="wr_classic_ipset_enable"',
    'wr_classic_ipset_result();',
    'wr-classic-ipset-watch',
):
    assert marker in mini_workflow, f"Mi Mini IPSet image gate is missing {marker}"
# Every recipient that enables IPSet must stage its page before the navigation,
# which rejects an enabled service route without a page.
for path, config in (
    (".github/workflows/mi-4-standard-kernel.yml", "configs.build/mi-4.config"),
    (".github/workflows/rt-ac1200gu-kernel.yml", "configs.build/rt-ac1200gu.config"),
    (".github/workflows/snr-me1-kernel.yml", "configs.build/snr-me1.config"),
    (".github/workflows/mi-r3gv2-dtb.yml", "configs.build/mi-r3gv2.config"),
):
    if "CONFIG_FIRMWARE_INCLUDE_IPSET=y" not in read(config).splitlines():
        continue
    workflow = read(path)
    staged = workflow.find("python3 tools/ipset/prepare.py sdk --config " + config)
    navigation = workflow.find("python3 tools/services-nav/prepare-unified-nav.py sdk")
    assert 0 <= staged < navigation, f"{path}: IPSet must be staged before the unified navigation"
# All boards build on the same host. Shared preparers use Python 3.11+ APIs
# such as hashlib.file_digest, which Ubuntu 22.04 does not provide.
for path in service_gate_workflows[1:]:
    assert "runs-on: ubuntu-22.04" not in read(path), f"{path}: firmware must build on Ubuntu 24.04"
for board in catalog["boards"]:
    paths = board.get("bundle", {}).get("paths", [])
    assert not paths or {"tools/ipset/**", "tools/**"} & set(paths), (
        f"{board['id']}: bundle inputs must track IPSet integration files"
    )
mini_bundle = next(board["bundle"] for board in catalog["boards"] if board["id"] == "mi-mini")
assert "tools/ipset/**" in mini_bundle["paths"], "Mi Mini bundle inputs must track IPSet integration files"

mi4_standard_prep = read("tools/prepare-mi-4-standard.sh")
classic_userspace_prep = read("tools/prepare-classic-userspace.sh")
assert "prepare-wifi-kvr-config.py" not in mi4_standard_prep, (
    "MI-4 must not apply the shared KVR source transform before its common userspace preparation"
)
assert "prepare-wifi-kvr-config.py" in classic_userspace_prep, (
    "Common userspace preparation must apply the KVR source transform once"
)

for path in (
    ".github/workflows/build-padavan-4.4-wr1200js.yml",
    ".github/workflows/mi-mini-radio-probe.yml",
    ".github/workflows/mi-4-standard-kernel.yml",
    ".github/workflows/rt-ac1200gu-kernel.yml",
    ".github/workflows/mi-r3gv2-dtb.yml",
):
    assert "mt7612e-wnm.sh" in read(path), f"{path}: MT7612E 802.11v integration is missing"
for path in (
    ".github/workflows/build-padavan-4.4-wr1200js.yml",
    ".github/workflows/rt-ac1200gu-kernel.yml",
    ".github/workflows/mi-r3gv2-dtb.yml",
):
    assert "verify-wifi-5g-wnm-image.py" in read(path), f"{path}: shipped MT7612E 802.11v is not image-gated"
assert "verify-wifi-5g-wnm-image.py" in read("tools/package-mi-4-image.sh")
recipient_packer = read("tools/package-rt-ac1200gu-three-images.py")
assert '"SNR-ME1"' in recipient_packer and '"wifi-5g-wnm-image.json"' in recipient_packer
assert "board 5 GHz 802.11v image gate did not pass" in recipient_packer
assert 'folder / "firmware-image"' in read("tools/package-mi-4-three-images.py")
assert 'evidence/firmware-image/*.trx' in read(".github/workflows/mi-4-standard-kernel.yml")
for path in (
    ".github/workflows/build-padavan-4.4-wr1200js.yml",
    "tools/prepare-classic-userspace.sh",
    ".github/workflows/mi-mini-radio-probe.yml",
):
    assert "prepare-inadyn.py" in read(path), f"{path}: pinned Inadyn 2.13.0 preparation is missing"
for path in (
    ".github/workflows/mi-4-standard-kernel.yml",
    ".github/workflows/rt-ac1200gu-kernel.yml",
    ".github/workflows/snr-me1-kernel.yml",
    ".github/workflows/mi-r3gv2-dtb.yml",
    ".github/workflows/mi-mini-radio-probe.yml",
):
    assert "prepare-unified-nav.py" in read(path), f"{path}: shared Classic service navigation is missing"
registry = json.loads(read("sources.lock.json"))
records = {item.get("id"): item for item in registry["sources"]}
current = records["mipsel-linux-uclibc-ssp-toolchain"]
assert current["owned_asset_api"].endswith("/916707571")
assert current["download_url"].endswith("/toolchain-source-ssp-v1/mipsel-linux-uclibc-source-candidate.tar.xz")
assert current["sha256"] == "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
for old_id in ("mipsel-linux-uclibc-toolchain", "mipsel-linux-uclibc-control-toolchain", "wr1200js-source-candidate-toolchain"):
    old = records[old_id]
    assert old["preservation_status"] == "retired-superseded-by-mipsel-linux-uclibc-ssp-toolchain"
    assert old["superseded_by_release"].endswith("/" + ssp_release)
    assert "owned_copy" not in old and "owned_asset_api" not in old
assert "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f" not in fetcher

for path in (
    ".github/workflows/build-padavan-4.4-wr1200js.yml",
    ".github/workflows/build-wr1200js-three-images.yml",
    ".github/workflows/build-multiple-boards.yml",
    ".github/workflows/compare-toolchain-firmware.yml",
    ".github/workflows/build-padavan-4.4-control.yml",
    ".github/workflows/zapret2-candidate.yml",
    ".github/workflows/band-steering-abi.yml",
    ".github/workflows/build-owned-toolchain.yml",
    "configs/owned-ssp-toolchain.json",
    "docs/BUILD-SYSTEM.md",
    "docs/BUILD-TOOLCHAIN-FROM-SOURCE.md",
    "docs/BUILD-TOOLCHAIN-PRESERVATION.md",
    "docs/WR1200JS-TOOLCHAIN-DEVELOPMENT-SELECTION-2026-11-08.md",
    "docs/WR1200JS-RELEASE-BASELINE.md",
    "docs/PROJECT-STATUS.md",
    "README.md",
    "CHANGELOG.md",
    "tools/package-wr1200js-three-images.py",
    "tools/package-wr1200js-release.py",
    "tools/package-rt-ac1200gu-three-images.py",
    "tools/package-mi-mini-release.py",
    "tools/package-mi-4-three-images.py",
):
    text = read(path)
    for marker in legacy_markers:
        assert marker not in text, f"{path}: retired toolchain reference {marker}"

print("PASS: firmware lanes, compiler manifest and current guidance require the pinned SSP toolchain")
