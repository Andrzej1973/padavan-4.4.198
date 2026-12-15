"""Package one verified WR1200JS TRX per profile and the IoT guides."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile


root, output = map(Path, sys.argv[1:])
repo = Path(__file__).resolve().parents[1]
profiles = {
    "standard": ("padavan-linux-4.4.198-wr1200js-standard", "firmware-image-checks.json"),
    "sqm": ("padavan-linux-4.4.198-wr1200js-sqm", "firmware-image-checks.json"),
    "iot-diagnostic": ("iot", "isolated-image-verification.json"),
}
with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
    checksums = []
    for profile, (directory, report_name) in profiles.items():
        folder = root / directory
        image, = folder.rglob("*.trx")
        report_path, = folder.rglob(report_name)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        digest = hashlib.sha256(image.read_bytes()).hexdigest()
        if digest != report["sha256"] or image.stat().st_size != report["bytes"]:
            raise ValueError(f"{profile}: TRX differs from the CI verification report")
        target = f"{profile}/{image.name}"
        archive.write(image, target)
        archive.write(report_path, f"{profile}/{report_path.name}")
        checksums.append(f"{digest}  {target}")
        for guide in folder.rglob("SETUP_WR1200JS.*"):
            archive.write(guide, f"{profile}/{guide.name}")
    # Standard shares the base services of the IoT image. The separate ra2
    # guides cover the additional feature and its device-specific limitations.
    standard = root / profiles["standard"][0]
    for name in ("SETUP_WR1200JS.md", "SETUP_WR1200JS.txt"):
        guide, = standard.rglob(name)
        archive.write(guide, f"iot-diagnostic/{name}")
    for lang in ("UK", "EN"):
        guide = repo / "docs" / f"WR1200JS-RA2-USER-GUIDE-{lang}.md"
        archive.write(guide, f"iot-diagnostic/{guide.name}")
    archive.writestr("SHA256SUMS", "\n".join(checksums) + "\n")
