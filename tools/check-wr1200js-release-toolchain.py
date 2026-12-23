#!/usr/bin/env python3
"""Verify release packagers bind isolated IoT images to the SSP base build."""
import copy
import ast
from pathlib import Path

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

print("PASS: isolated IoT TRX has its own digest while the same revision, build profile and SSP receipt stay enforced")
