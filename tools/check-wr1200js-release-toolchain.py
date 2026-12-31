#!/usr/bin/env python3
"""Verify release packagers bind isolated IoT images to the SSP base build."""
import copy
import ast
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[1]
path = root / "tools/package-wr1200js-three-images.py"
tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
function = next(node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == "verify_iot_build_inputs")
module = ast.Module(body=[function], type_ignores=[])
namespace = {
    "expected_archive_sha": "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f",
    "expected_toolchain_revision": "b029270fd2c2e0eb00b770d34b4237ab76037cc4",
}
exec(compile(module, str(path), "exec"), namespace)

base = {
    "source_sha": "a" * 40,
    "image_sha256": "b" * 64,  # Standard base ROMFS, distinct from isolated IoT TRX.
    "sqm_profile": "excluded",
    "firmware_build_number": "50",
    "toolchain_variant": "ssp",
    "toolchain_archive_sha256": namespace["expected_archive_sha"],
    "toolchain_generator_revision": namespace["expected_toolchain_revision"],
}

# The separate isolated-image report owns its own TRX digest. The base report
# must still identify the same source revision, profile, build and toolchain.
isolated_trx_sha256 = "c" * 64
namespace["verify_iot_build_inputs"](base, "a" * 40, {"sha256": base["image_sha256"]})
assert base["image_sha256"] != isolated_trx_sha256

for field, value in (
    ("source_sha", "d" * 40),
    ("sqm_profile", "profile"),
    ("image_sha256", "c" * 64),
    ("toolchain_variant", "source"),
    ("toolchain_archive_sha256", "0" * 64),
    ("toolchain_generator_revision", "e" * 40),
):
    bad = copy.deepcopy(base)
    bad[field] = value
    try:
        namespace["verify_iot_build_inputs"](bad, "a" * 40, {"sha256": base["image_sha256"]})
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted invalid IoT build provenance " + field)



header = bytes(32) + bytes([4, 4, 302 & 255, 9])


def write_staging(staging, revision):
    """Lay out both artifact sets as the three-image workflow downloads them."""
    toolchain = {
        "toolchain_variant": "ssp",
        "toolchain_archive_sha256": namespace["expected_archive_sha"],
        "toolchain_generator_revision": namespace["expected_toolchain_revision"],
    }
    base_images = {"standard": header + b"standard image", "sqm": header + b"sqm image", "iot": b"iot base image"}
    for profile, base_image in base_images.items():
        folder = staging / ("iot" if profile == "iot" else f"padavan-linux-4.4.198-wr1200js-{profile}")
        folder.mkdir(parents=True)
        base_sha = hashlib.sha256(base_image).hexdigest()

        def write(name, value):
            text = value if isinstance(value, str) else json.dumps(value)
            (folder / name).write_text(text, encoding="utf-8")

        requested_config = 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"\n'
        effective_config = requested_config
        requested_sha = hashlib.sha256(requested_config.encode()).hexdigest()
        effective_sha = hashlib.sha256(effective_config.encode()).hexdigest()
        write("firmware-requested.config", requested_config)
        write("firmware-effective.config", effective_config)
        write("firmware-config-validation.json", {
            "status": "validated", "source_sha": revision, "product": "WR1200JS",
            "profile": {"standard": "Standard", "sqm": "SQM", "iot": "IoT"}[profile],
            "requested_config_sha256": requested_sha,
        })
        write("firmware-config-checks.json", {
            "product": "WR1200JS", "passed": True,
            "requested_config_sha256": requested_sha, "effective_config_sha256": effective_sha,
        })
        write("target-busybox-audit.json", {
            "image_identity": {"model": "WR1200JS"}, "success": True,
            "checks": {"manual_config_propagation": True},
        })

        write("firmware-image-checks.json", {"sha256": base_sha, "bytes": len(base_image)})
        write("wr1200js-build-inputs.json", {
            "source_sha": revision, "image_sha256": base_sha, "firmware_build_number": "50",
            "sqm_profile": "profile" if profile == "sqm" else "excluded",
            "squashfs_created_epoch": 1766500000, **toolchain,
        })
        write("shared-service-versions.json", {"board": "WR1200JS", "success": True})
        write("toolchain-sha256.txt",
              namespace["expected_archive_sha"] + "  mipsel-linux-uclibc-source-candidate.tar.xz\n")
        write("toolchain-loader-revision.txt", namespace["expected_toolchain_revision"] + "\n")
        if profile == "iot":
            isolated = header + b"isolated ra2 image"
            (folder / "WR1200JS-IoT-CANDIDATE.trx").write_bytes(isolated)
            write("isolated-image-verification.json", {
                "source_revision": revision, "bytes": len(isolated),
                "sha256": hashlib.sha256(isolated).hexdigest(),
            })
        else:
            (folder / "WR1200JS.trx").write_bytes(base_image)
            for name in ("SETUP_WR1200JS.md", "SETUP_WR1200JS.txt"):
                write(name, name)


# Run both packagers over a complete artifact layout, not only their helpers.
with tempfile.TemporaryDirectory() as temporary:
    revision = "a" * 40
    staging = Path(temporary) / "staging"
    write_staging(staging, revision)
    bundle = Path(temporary) / "three-images.zip"
    subprocess.run([sys.executable, "-B", str(path), str(staging), str(bundle), revision], check=True)
    with zipfile.ZipFile(bundle) as archive:
        assert archive.testzip() is None
        assert sum(name.endswith(".trx") for name in archive.namelist()) == 3
    collect = runpy.run_path(str(root / "tools/package-wr1200js-release.py"))["collect"]
    build, _, images = collect(staging, revision)
    assert build == "50" and images["IoT"]["trx"] == header + b"isolated ra2 image"
    inputs = staging / "iot/wr1200js-build-inputs.json"
    tampered = json.loads(inputs.read_text(encoding="utf-8"))
    tampered["image_sha256"] = hashlib.sha256(header + b"isolated ra2 image").hexdigest()
    inputs.write_text(json.dumps(tampered), encoding="utf-8")
    try:
        collect(staging, revision)
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted IoT build inputs that do not describe the base image")

    shutil.rmtree(staging)
    good, header = header, bytes(32) + bytes([4, 4, 198, 9])
    write_staging(staging, revision)
    header = good
    try:
        collect(staging, revision)
    except ValueError as error:
        assert "Linux 4.4.302" in str(error)
    else:
        raise AssertionError("Accepted images with the previous kernel")

print("PASS: both WR1200JS packagers accept the complete three-profile artifact layout")
print("PASS: isolated IoT TRX has its own digest while the same revision, build profile and SSP receipt stay enforced")
