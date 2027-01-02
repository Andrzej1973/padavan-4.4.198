#!/usr/bin/env python3
"""Exercise the actual SSP shell fetcher against cache and failure fixtures."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
fetcher = root / "tools/toolchain/fetch-ssp-candidate.sh"
payloads = {
    "mipsel-linux-uclibc-source-candidate.tar.xz": b"verified SSP toolchain fixture",
    "result.json": b'{"generator_revision":"eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67"}\n',
}
manifest = {
    "schema": 1,
    "release": "https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2",
    "generator_revision": "eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67",
    "source_run": 53348899136,
    "files": [
        {
            "filename": name,
            "url": f"https://api.github.com/repos/Andrzej1973/padavan-classic-builder/releases/assets/{index}",
            "download_url": f"https://github.com/Andrzej1973/padavan-classic-builder/releases/download/toolchain-source-ssp-v2/{name}",
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
        }
        for index, (name, data) in enumerate(payloads.items(), start=900001)
    ],
}

with tempfile.TemporaryDirectory(prefix="wr-ssp-fetch-") as temporary:
    base = Path(temporary)
    manifest_path = base / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    fakebin = base / "bin"
    fakebin.mkdir()
    curl = fakebin / "curl"
    curl.write_text(
        """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
url = sys.argv[-1]
manifest = json.loads(Path(os.environ["SSP_TOOLCHAIN_MANIFEST"]).read_text())
item = next(value for value in manifest["files"] if value["download_url"] == url)
Path(os.environ["SSP_FIXTURE_CALLS"]).open("a").write(url + "\\n")
destination = Path(sys.argv[sys.argv.index("--output") + 1])
mode = os.environ["SSP_FETCH_CASE"]
destination.write_bytes(b"partial" if mode in ("failure", "wrong-hash") else
                        Path(os.environ["SSP_FIXTURE_DATA"], item["filename"]).read_bytes())
if mode == "failure":
    sys.exit(22)
""",
        encoding="utf-8",
    )
    curl.chmod(0o755)
    fixture_data = base / "data"
    fixture_data.mkdir()
    for name, data in payloads.items():
        (fixture_data / name).write_bytes(data)
    calls = base / "calls"

    def run(case, name, cache_mode=None):
        destination = base / name
        destination.mkdir()
        if cache_mode in ("hit", "corrupt"):
            for item in manifest["files"]:
                content = payloads[item["filename"]]
                if cache_mode == "corrupt" and item["filename"].startswith("result"):
                    content = b"corrupt"
                (destination / item["filename"]).write_bytes(content)
        calls.write_text("", encoding="utf-8")
        env = dict(os.environ)
        env.update({
            "PATH": str(fakebin) + os.pathsep + env["PATH"],
            "SSP_TOOLCHAIN_MANIFEST": str(manifest_path),
            "SSP_FIXTURE_DATA": str(fixture_data),
            "SSP_FIXTURE_CALLS": str(calls),
            "SSP_FETCH_CASE": case,
        })
        result = subprocess.run(["bash", str(fetcher), str(destination)],
                                cwd=root, env=env, capture_output=True, text=True)
        return result, destination, [line for line in calls.read_text().splitlines() if line]

    result, output, requested = run("download", "download")
    assert result.returncode == 0, result.stderr
    assert len(requested) == 2 and all((output / name).read_bytes() == data for name, data in payloads.items())

    result, output, requested = run("cache", "cache", "hit")
    assert result.returncode == 0, result.stderr
    assert not requested

    result, output, requested = run("download", "corrupt", "corrupt")
    assert result.returncode == 0, result.stderr
    result_url = next(item["download_url"] for item in manifest["files"] if item["filename"] == "result.json")
    assert requested == [result_url]

    for case in ("failure", "wrong-hash"):
        result, output, requested = run(case, case)
        assert result.returncode != 0
        assert not list(output.glob("*.part"))

    bad = dict(manifest, release="https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-candidate-v1")
    bad_path = base / "bad-manifest.json"
    bad_path.write_text(json.dumps(bad), encoding="utf-8")
    calls.write_text("", encoding="utf-8")
    env = dict(os.environ, SSP_TOOLCHAIN_MANIFEST=str(bad_path))
    result = subprocess.run(["bash", str(fetcher), str(base / "rejected")],
                            cwd=root, env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert not calls.read_text(encoding="utf-8").splitlines()

print("PASS SSP manifest pin, verified cache hit/miss/corruption and partial-download cleanup")
