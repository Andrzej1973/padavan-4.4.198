#!/usr/bin/env python3
"""Fail if firmware workflows or current documentation select a retired MIPS toolchain."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ssp_revision = "eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67"
ssp_release = "toolchain-source-ssp-v2"
legacy_markers = (
    "toolchain-source-candidate-v1",
    "build-toolchains-v1",
    "723466301",
    "723466303",
    "723985597",
    "723985599",
    "723985600",
    "723985602",
    "de412846a5d057faf132b2463aa29c24f77c79c744f4181c1a287bbeaf1d7256",
    "928db92fb2dd2d9f7cc540a40cbadaa2224b582e7b186f46c743d458ad768dc6",
    "5a9254920f52954b2910ad968086135436e320bfb1360928cf96f4f0bf03870a",
)


def read(path):
    return (root / path).read_text(encoding="utf-8")


wr = read(".github/workflows/build-padavan-4.4-wr1200js.yml")
# The workflow delegates its largest build stages to checked-in CI helpers.
# Include those bodies in source-policy assertions after extracting them from YAML.
wr_sources = "\\n".join([
    wr,
    read("tools/ci/prepare-wr1200js-board.sh"),
    read("tools/ci/verify-wr1200js-firmware.sh"),
    read("tools/ci/verify-wr1200js-image-upload.sh"),
])
three = read(".github/workflows/build-wr1200js-three-images.yml")
multi = read(".github/workflows/build-multiple-boards.yml")
router_bundle = read(".github/workflows/router-firmware-bundle.yml")

assert "default: ssp" in wr, "WR1200JS must default to the current SSP toolchain"
assert "bash tools/toolchain/fetch-ssp-candidate.sh ssp-toolchain" in wr
assert f"bash .internal/build-engine/prepare/install-wr-toolchain.sh {ssp_revision}" in wr
wr_installer = read(".internal/build-engine/prepare/install-wr-toolchain.sh")
assert "tools/toolchain/install-candidate.py ssp-toolchain padavan-4.4/toolchain/toolchain-mipsel" in wr_installer
assert '--ssp-revision "$revision"' in wr_installer
assert '"$revision" > toolchain-loader-revision.txt' in wr_installer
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
# WR1200JS has its own job; one matrix from the board catalogue builds all the others.
bundle_jobs = ("wr1200js", "recipients", "bundle")
for index, job_name in enumerate(bundle_jobs[:-1]):
    job = router_bundle.split(f"\n  {job_name}:\n", 1)[1].split(f"\n  {bundle_jobs[index + 1]}:\n", 1)[0]
    assert "publish_release:" not in job, f"{job_name}: child build must not publish independently"
    assert "contents: read" in job and "actions: read" in job and "contents: write" not in job, (
        f"{job_name}: build job has excess or missing permission")
assert "include: ${{ fromJSON(needs.select.outputs.recipients) }}" in job, "recipients: the matrix is not from the catalogue"
assert "uses: ./.github/workflows/mt7621-recipient-firmware.yml" in job, "recipients: the shared recipe is not used"
assert "name: router-firmware-bundle" in router_bundle
assert "name: router-firmware-bundle-manifest" in router_bundle
assert "board packager" in router_bundle
assert "actions/runs/$run/artifacts?per_page=100" in router_bundle
assert "Previous bundle manifest is absent or expired" in router_bundle
assert not (root / "tools/repository/publish-bundle-releases.py").exists()
assert not (root / "tools/repository/check-bundle-release-publish.py").exists()
for path in (
    ".github/workflows/mt7621-recipient-firmware.yml",
    ".github/workflows/build-wr1200js-three-images.yml",
):
    workflow = read(path)
    assert "publish_release:" not in workflow, f"{path}: child release switch must be removed"
    assert "  release:" not in workflow, f"{path}: child workflow must not publish independently"
assert "options: [ssp]" in multi and "default: ssp" in multi
assert "inputs.toolchain_variant || 'source'" not in multi

direct_firmware_workflows = (
    ".github/workflows/zapret2-candidate.yml",
    ".github/workflows/band-steering-abi.yml",
    ".github/workflows/build-padavan-4.4-control.yml",
)
for path in direct_firmware_workflows:
    text = read(path)
    assert "bash tools/toolchain/fetch-ssp-candidate.sh" in text, f"{path}: missing SSP fetch"
    assert f"--ssp-revision {ssp_revision}" in text, f"{path}: missing pinned SSP revision"

owned = json.loads(read(".internal/firmware/dependencies/manifests/owned-ssp-toolchain.json"))
assert owned["release"].endswith("/releases/tag/" + ssp_release)
assert {f["filename"] for f in owned["files"]} == {
    "result.json", "mipsel-linux-uclibc-source-candidate.tar.xz"
}
fetcher = read("tools/toolchain/fetch-ssp-candidate.sh")
assert "owned-ssp-toolchain.json" in fetcher
assert "SSP_TOOLCHAIN_MANIFEST" in fetcher
assert "manifest_rows" in fetcher
assert "991891702" not in fetcher and "991891703" not in fetcher
for path in (
    "tools/package-wr1200js-three-images.py",
    "tools/package-wr1200js-release.py",
    "tools/package-rt-ac1200gu-three-images.py",
):
    packager = read(path)
    assert "380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44" in packager, path
assert "publish-bundle-releases.py" not in read(".github/workflows/router-firmware-bundle.yml")
snr_capability = json.loads(read("tools/wifi-capabilities/boards/snr-me1.json"))
snr_roaming = snr_capability["features"]["roaming_5ghz"]
assert snr_capability["board"] == "SNR-ME1"
assert snr_roaming["radio"] == "MT7610E" and snr_roaming["build_verified"] is True
assert snr_roaming["runtime_verified"] is False and snr_roaming["extended_capabilities_bit"] == 19
wnm_verifier = read("tools/verify-wifi-5g-wnm-image.py")
assert "mt7610_capability_manifest_checks" in wnm_verifier
catalog = json.loads(read(".internal/firmware/boards/boards.json"))
snr_bundle = next(board["bundle"] for board in catalog["boards"] if board["id"] == "snr-me1")
assert "tools/**" in snr_bundle["paths"]
assert snr_bundle["workflow"] == ".github/workflows/mt7621-recipient-firmware.yml"
# Every recipient board replays the WR1200JS recipe, so its service gates and
# their order are those of the WR1200JS workflow.
recipient = read(".github/workflows/mt7621-recipient-firmware.yml")
assert "check-recipient-config-parity.py --board" in recipient, "service config parity gate is missing"
assert "runs-on: ubuntu-22.04" not in recipient, "firmware must build on Ubuntu 24.04"
for board in catalog["boards"]:
    if board["id"] != "wr1200js" and "bundle" in board:
        assert board["bundle"]["workflow"] == ".github/workflows/mt7621-recipient-firmware.yml", (
            f"{board['id']}: must take the shared recipe")
for gate in ("verify-shared-service-versions.py", "mt7612e-wnm.sh", "verify-wifi-5g-wnm-image.py", "prepare-unified-nav.py"):
    assert gate in wr_sources, f"WR1200JS recipe or extracted CI helper: {gate} is missing"
assert 0 <= wr_sources.find("tools/ipset/prepare.py") < wr_sources.find("tools/services-nav/prepare-unified-nav.py"), (
    "IPSet must be staged before the unified navigation")

cache_restore = wr.split("      - name: Restore compiler cache", 1)[1].split("      - name:", 1)[0]
assert "wr1200js-ccache-v4-${{ inputs.build_host }}-${{ inputs.toolchain_variant }}${{ inputs.artifact_suffix }}-" in cache_restore
assert "wr1200js-ccache-v4-${{ inputs.build_host }}-${{ inputs.toolchain_variant }}-" not in cache_restore, (
    "WR1200JS compiler cache must not fall back across firmware profiles"
)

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

for board in catalog["boards"]:
    paths = board.get("bundle", {}).get("paths", [])
    assert not paths or {"tools/ipset/**", "tools/**"} & set(paths), (
        f"{board['id']}: bundle inputs must track IPSet integration files"
    )
recipient_packer = read("tools/package-rt-ac1200gu-three-images.py")
assert '"SNR-ME1"' in recipient_packer and '"wifi-5g-wnm-image.json"' in recipient_packer
assert "board 5 GHz 802.11v image gate did not pass" in recipient_packer
assert "prepare-inadyn.py" in wr_sources, "WR1200JS recipe or extracted CI helper: pinned Inadyn 2.13.0 preparation is missing"
registry = json.loads(read(".internal/firmware/dependencies/sources.lock.json"))
records = {item.get("id"): item for item in registry["sources"]}
current = records["mipsel-linux-uclibc-ssp-toolchain"]
assert current["owned_asset_api"].endswith("/991891702")
assert current["download_url"].endswith("/toolchain-source-ssp-v2/mipsel-linux-uclibc-source-candidate.tar.xz")
assert current["sha256"] == "380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44"
retired_source_ids = (
    "mipsel-linux-uclibc-toolchain",
    "mipsel-linux-uclibc-control-toolchain",
    "wr1200js-source-candidate-toolchain",
)
assert not (set(records) & set(retired_source_ids)), "Retired toolchains must not re-enter the active source lock"
# These recipe inputs are not retired binaries: the source-build workflow
# still copies them to produce a future SSP candidate.
candidate_builder = read("tools/toolchain/build.sh")
for recipe_path in (
    ".internal/firmware/toolchains/wr1200js/sources.json",
    ".internal/firmware/toolchains/wr1200js/crosstool.config",
):
    assert (root / recipe_path).is_file(), f"Required SSP candidate recipe input missing: {recipe_path}"
    assert f'"$repo/{recipe_path}"' in candidate_builder, f"Candidate builder no longer consumes {recipe_path}"
assert "380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44" not in fetcher

for path in (
    ".github/workflows/build-padavan-4.4-wr1200js.yml",
    ".github/workflows/build-wr1200js-three-images.yml",
    ".github/workflows/build-multiple-boards.yml",
    ".github/workflows/compare-toolchain-firmware.yml",
    ".github/workflows/build-padavan-4.4-control.yml",
    ".github/workflows/zapret2-candidate.yml",
    ".github/workflows/band-steering-abi.yml",
    ".github/workflows/build-owned-toolchain.yml",
    ".internal/firmware/dependencies/manifests/owned-ssp-toolchain.json",
    "docs/BUILD-SYSTEM.md",
    "docs/BUILD-TOOLCHAIN-FROM-SOURCE.md",
    "docs/BUILD-TOOLCHAIN-PRESERVATION.md",
    "docs/WR1200JS-TOOLCHAIN-DEVELOPMENT-SELECTION-2026-11-08.md",
    "docs/WR1200JS-RELEASE-BASELINE.md",
    "docs/PROJECT-STATUS.md",
    "README.md",
    "docs/history/CHANGELOG.md",
    "tools/package-wr1200js-three-images.py",
    "tools/package-wr1200js-release.py",
    "tools/package-rt-ac1200gu-three-images.py",
):
    text = read(path)
    for marker in legacy_markers:
        assert marker not in text, f"{path}: retired toolchain reference {marker}"

print("PASS: firmware lanes, compiler manifest and current guidance require the pinned SSP toolchain")
