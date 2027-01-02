#!/usr/bin/env bash
# Validate and bind the final WR1200JS TRX image and its build evidence.
# Keep GitHub Actions' default Bash failure behavior when invoked as a script.
set -e -o pipefail

source tools/ci-negative-checks.sh
images=(padavan-4.4/trunk/images/WR1200JS_*.trx)
test "${#images[@]}" -eq 1
test -f "${images[0]}"
image="${images[0]%.trx}_${SOURCE_SHA:0:8}.trx"
mv -- "${images[0]}" "$image"
python3 - "$image" "$WR_FIRMWARE_EPOCH" <<'PY'
import sys
from pathlib import Path

with Path(sys.argv[1]).open('rb') as image:
    header = image.read(64)
if len(header) != 64 or int.from_bytes(header[8:12], 'big') != int(sys.argv[2]):
    raise SystemExit('uImage timestamp differs from source epoch')
PY
if ci_grep -F 'iot_hwnat_dtb_policy' .internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py; then
  python3 tools/iot/check-hwnat-image-policy.py
fi
python3 .internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py \
  "$image" \
  --report firmware-image-checks.json
case "$SQM_PROFILE" in
  profile) grep -qx 'CONFIG_FIRMWARE_INCLUDE_SQM=y' padavan-4.4/trunk/.config ;;
  excluded) grep -Eqx 'CONFIG_FIRMWARE_INCLUDE_SQM=n|# CONFIG_FIRMWARE_INCLUDE_SQM is not set' padavan-4.4/trunk/.config ;;
  *) echo 'Unknown WR1200JS SQM release profile' >&2; exit 1 ;;
esac
if ci_grep -E '^CONFIG_FIRMWARE_[A-Za-z0-9_]*(IOT|RA2)[A-Za-z0-9_]*=(y|m)$' padavan-4.4/trunk/.config; then
  echo 'Isolated IoT/ra2 must not be selected for a WR1200JS release image' >&2
  exit 1
fi
python3 -B tools/webui-preview/check_trx_gate.py
content_options=(--classic-only)
if ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_DOH=y' .internal/firmware/boards/profiles/wr1200js.config; then
  content_options+=(--with-doh)
fi
if ! ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_EOIP=y' .internal/firmware/boards/profiles/wr1200js.config; then
  content_options+=(--without-eoip)
fi
if [ "$SQM_PROFILE" = excluded ]; then
  content_options+=(--without-sqm)
else
  content_options+=(--with-sqm)
fi
if ! ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_ZAPRET2=y' padavan-4.4/trunk/.config; then
  content_options+=(--without-zapret2)
fi
if ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_WIREGUARD=y' .internal/firmware/boards/profiles/wr1200js.config; then
  content_options+=(--vpn-protocol wg)
  if ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y' .internal/firmware/boards/profiles/wr1200js.config; then
    content_options+=(--vpn-protocol awg)
  fi
fi
if ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y' padavan-4.4/trunk/.config; then
  content_options+=(--with-wg2)
fi
python3 tools/webui-preview/check_trx_contents.py "$image" padavan-4.4/trunk/romfs \
  "${content_options[@]}" --report final-content-check.json
python3 - <<'PY'
import json
import os
from pathlib import Path

image = json.loads(Path('firmware-image-checks.json').read_text())
contents = json.loads(Path('final-content-check.json').read_text())
if image['sha256'] != contents['image_sha256']:
    raise SystemExit('TRX and ROMFS checks refer to different images')
if contents['squashfs_created_epoch'] != int(os.environ['WR_FIRMWARE_EPOCH']):
    raise SystemExit('SquashFS creation time differs from firmware source epoch')
if contents.get('wg2_content_verified'):
    with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as summary:
        summary.write('### WR1200JS wg2 image verification\n\n')
        summary.write("- PASS: packaged wg2 files and modes match ROMFS.\n")
        summary.write(f"- TRX SHA-256: `{contents['image_sha256']}`\n")
        summary.write('- Router runtime: NOT RUN.\n\n')
if contents['sqm_included_verified']:
    cake_path = Path('cake-image-checks.json')
    cake = json.loads(cake_path.read_text())
    cake['image_sha256'] = contents['image_sha256']
    cake_path.write_text(json.dumps(cake, indent=2) + '\n')
PY
python3 - "$image" <<'PY'
import gzip
import lzma
from pathlib import Path
import sys

image = Path(sys.argv[1]).read_bytes()
if image[31] != 3:
    raise SystemExit('Expected an LZMA kernel in the verified uImage')
decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
kernel = decoder.decompress(image[64:], max_length=64 * 1024 * 1024)
if not decoder.eof:
    raise SystemExit('Incomplete or oversized LZMA kernel')
start = kernel.find(b'IKCFG_ST')
end = kernel.find(b'IKCFG_ED', start + 8)
if start < 0 or end < 0:
    raise SystemExit('Embedded kernel configuration missing')
embedded = gzip.decompress(kernel[start + 8:end])
if embedded != Path('kernel-effective.config').read_bytes():
    raise SystemExit('Embedded kernel configuration differs from build evidence')
print('PASS embedded kernel configuration matches kernel-effective.config')
PY
python3 tools/bind-router-guide-image.py "$image" SETUP_WR1200JS.md SETUP_WR1200JS.txt
python3 tools/bind-router-guide-image.py "$image" SETUP_WR1200JS.md SETUP_WR1200JS.txt --check
