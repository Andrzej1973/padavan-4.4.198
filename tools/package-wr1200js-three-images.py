"""Package one verified WR1200JS TRX per profile and the IoT guides."""
import hashlib
import json
import re
from pathlib import Path
import sys
import zipfile


root, output = map(Path, sys.argv[1:3])
revision = sys.argv[3]
if not re.fullmatch(r"[0-9a-f]{40}", revision):
    raise ValueError("Expected the full source revision for the bundle")
repo = Path(__file__).resolve().parents[1]
profiles = {
    "standard": ("padavan-linux-4.4.198-wr1200js-standard", "firmware-image-checks.json"),
    "sqm": ("padavan-linux-4.4.198-wr1200js-sqm", "firmware-image-checks.json"),
    "iot": ("iot", "isolated-image-verification.json"),
}
expected_archive_sha = "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
expected_toolchain_revision = "b029270fd2c2e0eb00b770d34b4237ab76037cc4"


def verify_toolchain(folder, inputs, profile):
    receipt, = folder.rglob("toolchain-sha256.txt")
    receipt_fields = receipt.read_text(encoding="utf-8").split()
    loader, = folder.rglob("toolchain-loader-revision.txt")
    if (len(receipt_fields) != 2 or receipt_fields[0] != expected_archive_sha
            or receipt_fields[1] != "mipsel-linux-uclibc-source-candidate.tar.xz"
            or loader.read_text(encoding="utf-8").strip() != expected_toolchain_revision
            or inputs.get("toolchain_variant") != "ssp"
            or inputs.get("toolchain_archive_sha256") != expected_archive_sha
            or inputs.get("toolchain_generator_revision") != expected_toolchain_revision):
        raise ValueError(f"{profile}: firmware was not built with the pinned SSP toolchain")
    return receipt


def verify_iot_build_inputs(inputs, revision, base_image_report):
    """Validate IoT build provenance independently from the isolated TRX digest."""
    if (inputs.get("source_sha") != revision or inputs.get("sqm_profile") != "excluded"
            or inputs.get("image_sha256") != base_image_report.get("sha256")):
        raise ValueError("IoT base build inputs differ from the requested revision or profile")
    if inputs.get("toolchain_variant") != "ssp" or inputs.get("toolchain_archive_sha256") != expected_archive_sha:
        raise ValueError("IoT base firmware was not built with the pinned SSP toolchain")
    if inputs.get("toolchain_generator_revision") != expected_toolchain_revision:
        raise ValueError("IoT base firmware uses an unexpected toolchain generator revision")


with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
    checksums = []
    build_numbers = set()
    for profile, (directory, report_name) in profiles.items():
        folder = root / directory
        image, = folder.rglob("*.trx")
        report_path, = folder.rglob(report_name)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        if digest != report["sha256"] or image.stat().st_size != report["bytes"]:
            raise ValueError(f"{profile}: TRX differs from the CI verification report")
        if profile == "iot":
            if report["source_revision"] != revision:
                raise ValueError(f"{profile}: verified TRX belongs to a different revision")
            inputs_path, = folder.rglob("wr1200js-build-inputs.json")
            inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
            base_report_path, = folder.rglob("firmware-image-checks.json")
            base_report = json.loads(base_report_path.read_text(encoding="utf-8"))
            verify_iot_build_inputs(inputs, revision, base_report)
            build_numbers.add(str(inputs.get("firmware_build_number")))
            receipt = verify_toolchain(folder, inputs, profile)
            archive.write(inputs_path, f"{profile}/{inputs_path.name}")
            archive.write(receipt, f"{profile}/toolchain-sha256.txt")
        else:
            inputs_path, = folder.rglob("wr1200js-build-inputs.json")
            inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
            sqm = "profile" if profile == "sqm" else "excluded"
            if (inputs["source_sha"], inputs["image_sha256"], inputs["sqm_profile"]) != (
                revision, digest, sqm
            ):
                raise ValueError(f"{profile}: build inputs differ from expected revision, TRX or SQM profile")
            build_numbers.add(str(inputs["firmware_build_number"]))
            receipt = verify_toolchain(folder, inputs, profile)
            archive.write(inputs_path, f"{profile}/{inputs_path.name}")
            archive.write(receipt, f"{profile}/toolchain-sha256.txt")
        target = f"{profile}/{image.name}"
        archive.write(image, target)
        archive.write(report_path, f"{profile}/{report_path.name}")
        checksums.append(f"{digest}  {target}")
        if profile != "iot":
            for name in ("SETUP_WR1200JS.md", "SETUP_WR1200JS.txt"):
                guide, = folder.rglob(name)
                archive.write(guide, f"{profile}/{guide.name}")
    if len(build_numbers) != 1 or "None" in build_numbers:
        raise ValueError("Standard, SQM and IoT builds must share one firmware number")
    for lang in ("UK", "EN"):
        guide = repo / "docs" / f"WR1200JS-RA2-USER-GUIDE-{lang}.md"
        archive.write(guide, f"iot/{guide.name}")
    archive.writestr("SHA256SUMS", "\n".join(checksums) + "\n")
