#!/usr/bin/env bash
# Fetch the current owned SSP compiler and its pinned verification report.
set -euo pipefail

destination=${1:?output directory required}
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
manifest=${SSP_TOOLCHAIN_MANIFEST:-$repo/.internal/firmware/dependencies/manifests/owned-ssp-toolchain.json}
mkdir -p "$destination"

mapfile -t manifest_rows < <(python3 - "$manifest" <<'PY'
import json
import re
import sys
from pathlib import Path

manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
release = "https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2"
download_root = "https://github.com/Andrzej1973/padavan-classic-builder/releases/download/toolchain-source-ssp-v2"
revision = "eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67"
expected = {"result.json", "mipsel-linux-uclibc-source-candidate.tar.xz"}
if (manifest.get("schema") != 1 or manifest.get("release") != release
        or manifest.get("generator_revision") != revision
        or manifest.get("source_run") != 53348899136):
    raise SystemExit("Unreviewed owned SSP toolchain manifest")
files = manifest.get("files", [])
if {item.get("filename") for item in files} != expected or len(files) != 2:
    raise SystemExit("Unexpected owned SSP toolchain asset set")
for item in files:
    if (not re.fullmatch(r"https://api.github.com/repos/Andrzej1973/padavan-classic-builder/releases/assets/[0-9]+", item["url"])
            or item.get("download_url") != download_root + "/" + item["filename"]
            or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
            or type(item["bytes"]) is not int or item["bytes"] <= 0):
        raise SystemExit("Invalid owned SSP toolchain asset pin")
    print("\t".join((item["filename"], item["download_url"], item["sha256"], str(item["bytes"]))))
PY
)
test "${#manifest_rows[@]}" -eq 2
cd "$destination"
cleanup_parts() {
  for row in "${manifest_rows[@]}"; do
    IFS=$'\t' read -r filename _ digest bytes <<< "$row"
    rm -f -- "$filename.part"
  done
}
trap cleanup_parts EXIT

verify() {
  for row in "${manifest_rows[@]}"; do
    IFS=$'\t' read -r filename _ digest bytes <<< "$row"
    test -f "$filename"
    test "$(stat -c %s -- "$filename")" = "$bytes"
    printf '%s  %s\n' "$digest" "$filename" | sha256sum --check --status -
  done
}

if verify >/dev/null 2>&1; then
  for row in "${manifest_rows[@]}"; do
    IFS=$'\t' read -r filename _ digest bytes <<< "$row"
    printf '%s  %s\n' "$digest" "$filename" | sha256sum --check -
  done
  exit 0
fi

for row in "${manifest_rows[@]}"; do
  IFS=$'\t' read -r filename url digest bytes <<< "$row"
  if [ -f "$filename" ] && [ "$(stat -c %s -- "$filename")" = "$bytes" ] &&
     printf '%s  %s\n' "$digest" "$filename" | sha256sum --check --status -; then
    continue
  fi
  rm -f -- "$filename.part"
  curl --fail --location --retry 3 --connect-timeout 20 --max-time 600 \
    --header 'Accept: application/octet-stream' --output "$filename.part" "$url"
  test "$(stat -c %s -- "$filename.part")" = "$bytes"
  printf '%s  %s\n' "$digest" "$filename.part" | sha256sum --check -
  mv -- "$filename.part" "$filename"
done
verify
