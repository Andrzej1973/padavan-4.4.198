#!/usr/bin/env bash
# Isolated GitHub-only ROMFS staging. Does not publish a flashable image.
set -euo pipefail
trunk="$(realpath "$1")"
results="$(realpath "$2")"
compiler="$(realpath "$3")"
revision="$4"
evidence_only="${IOT_EVIDENCE_ONLY:-false}"
case "$evidence_only" in
  true|false) ;;
  *) echo "Invalid IOT_EVIDENCE_ONLY value" >&2; exit 2 ;;
esac
test -d "$trunk/romfs"
test -x "$compiler"
test -s "$results/paired-image-inputs.json"
python3 - <<'PY'
import runpy
from pathlib import Path
validate=runpy.run_path('tools/iot/verify-board-layout.py')['validate_wr_layout']
layout=validate(Path.cwd())
print('PASS WR1200JS layout/image-size contract:',layout['firmware'])
PY
probe="$(mktemp -d "$RUNNER_TEMP/wr-iot-romfs.XXXXXX")"
trap 'find "$probe" -depth -delete' EXIT
cross="${compiler%gcc}"
if ! cmp -s "$trunk/linux-4.4.x/.config" "$results/ra2-no-host-module/kernel.config"; then
  diff -u "$trunk/linux-4.4.x/.config" "$results/ra2-no-host-module/kernel.config" \
    > "$results/isolated-romfs-kernel-config.diff" || test "$?" = 1
  echo '::error::Candidate kernel configuration differs from baseline; coherent kernel build required' >&2
  exit 1
fi
python3 -B tools/iot/stage-candidate-romfs.py "$trunk/romfs" "$results" \
  --manifest "$results/paired-image-inputs.json" --revision "$revision" \
  --kernel-config "$trunk/linux-4.4.x/.config" \
  --output "$probe/romfs" --report "$results/isolated-romfs-stage.json"
python3 -B tools/iot/check-classic-config-romfs.py
python3 -B tools/iot/stage-classic-config-romfs.py "$probe/romfs" \
  "$results/runtime-link/iot-edit-view-source.json" \
  --report "$results/isolated-classic-config.json"
# Use the real SDK destinations, rather than the earlier temporary RC probe path.
python3 tools/band-steering/verify-package-closure.py "$probe/romfs" "$probe/romfs" \
  --binary sbin/rc --binary usr/sbin/httpd --readelf "${cross}readelf" \
  --output "$results/isolated-romfs-dependency-closure.json"
# Inspect the exact staged module's modinfo using the selected toolchain.
module="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["module_destination"])' "$results/isolated-romfs-stage.json")"
"${cross}readelf" -p .modinfo "$probe/romfs/$module" > "$results/isolated-romfs-module-info.txt"
grep -Fq "vermagic=$(cut -d/ -f3 <<< "$module") " "$results/isolated-romfs-module-info.txt"
"${cross}readelf" -sW "$probe/romfs/$module" > "$results/isolated-romfs-radio-symbols.txt"
grep -aFq 'MT7603 Main recovery admission refused:' "$probe/romfs/$module" || {
  echo 'The staged MT7603 module is missing the Main recovery admission diagnostic' >&2
  exit 1
}
python3 -B tools/iot/check-candidate-radio-features.py
python3 -B tools/iot/verify-candidate-radio-features.py "$trunk/linux-4.4.x/.config" \
  "$results/isolated-romfs-radio-symbols.txt" --report "$results/isolated-romfs-radio-features.json"

python3 - "$results" <<'PY'
import json,sys
from pathlib import Path
root=Path(sys.argv[1]);stage=json.loads((root/'isolated-romfs-stage.json').read_text())
closure=json.loads((root/'isolated-romfs-dependency-closure.json').read_text())
if not closure['dependency_closure_verified'] or closure['errors']:
 raise SystemExit('Actual-path dependency check failed')
for name in ['sbin/rc','usr/sbin/httpd']:
 if closure['elf_files']['candidate:'+name]['sha256']!=stage['replacement_sha256'][name]:
  raise SystemExit('Actual-path binary changed: '+name)
stage['dependency_closure_at_image_paths_verified']=True
stage['module_vermagic_checked']=True
stage['main_recovery_admission_diagnostic_verified']=True
(root/'isolated-romfs-stage.json').write_text(json.dumps(stage,indent=2)+'\n')
PY
python3 - "$results" "$probe/romfs" "$revision" <<'PY'
import json
import runpy
import sys
from pathlib import Path

results, romfs = map(Path, sys.argv[1:3])
revision = sys.argv[3]
helpers = runpy.run_path('tools/iot/stage-candidate-romfs.py')
pair = json.loads((results / 'paired-image-inputs.json').read_text())
stage = json.loads((results / 'isolated-romfs-stage.json').read_text())
if pair['source_revision'] != revision or stage['source_revision'] != revision:
    raise SystemExit('IoT installation report inputs refer to different revisions')
report = helpers['installation_manifest'](romfs, pair)
(results / 'isolated-installation.json').write_text(json.dumps(report, indent=2) + '\n')
expected = {name: stage['replacement_sha256'][name]
            for name in (stage['module_destination'], 'sbin/rc', 'usr/sbin/httpd')}
if report['installed_sha256'] != expected:
    raise SystemExit('IoT installation differs from verified staging; see isolated-installation.json')
PY
printf '%s\n' 'PASS isolated real ROMFS staging and actual-path dependencies; no TRX or device acceptance'
# Never produce a flashable TRX from layers that are not production installed
# (router #1526 was flashed from such an isolated candidate). ROMFS staging
# and every check above still run; only the image is withheld.
set +e
python3 -B tools/iot/production-manifest-gate.py "$results" \
  --report "$results/isolated-image-gate.json"
gate=$?
set -e
if [ "$gate" = 3 ] && [ "$evidence_only" = true ] && [ "${IOT_WG2_EXPERIMENT:-false}" = true ]; then
  python3 - "$results/isolated-image-gate.json" "${IOT_PACKAGE_ONLY:-false}" <<'PY'
import json, sys
from pathlib import Path

allowed = set("""isolated-installation.json
isolated-romfs-dependency-closure.json
isolated-romfs-stage.json
mbss-submission-candidate.json
merged-source-manifest.json
paired-image-inputs.json
peer-chain.json
ra2-arbitration-source.json
ra2-no-host-module/source-manifest.json
ra2-no-host-module/target-result.json
ra2-no-host-source-manifest.json
runtime-link/generation-selector-link.json
runtime-link/httpd-dependency-closure.json
runtime-link/rc-dependency-closure.json
target-compile-result.json
vendor-group-key-host.json
""".splitlines())
if sys.argv[2] != "true":
    allowed.update({
        "psm-diagnostics/target-result.json", "reload-feature/result.json",
        "wsc-feature/apcli-probe-source.json", "wsc-feature/result.json",
    })
report = json.loads(Path(sys.argv[1]).read_text())
details = report["blocking_details"]
if (report["trx_allowed"] is not False or set(details) != allowed
        or any(not issues or any(item["issue"] != "experimental" for item in issues)
               for issues in details.values())):
    raise SystemExit("IoT experiment refuses missing, invalid or unexpected manifest results")
PY
  printf '%s\n' 'Authorized experimental manifest exception for IoT + WG2 test TRX'
  gate=0
fi
if [ "$gate" = 3 ]; then
  printf '%s\n' 'WITHHELD isolated candidate TRX: composition is not production installed; ROMFS checks passed'
  if [ "$evidence_only" = true ]; then
    exit 0
  fi
  echo 'Requested IoT TRX was not built; see isolated-image-gate.json' >&2
  exit "$gate"
fi
test "$gate" = 0
# Use the pinned vendor image rules with isolated output directories. Do not run
# top-level romfs (which would reinstall/strip into the normal baseline tree).
mkdir "$probe/images"
cat > "$probe/image.mk" <<'MAKE'
.EXPORT_ALL_VARIABLES:
include $(ROOTDIR)/versions.inc
.DEFAULT_GOAL := isolated-image
.PHONY: isolated-image
isolated-image:
	$(MAKE) -C $(ROOTDIR)/vendors romfs.post image ROOTDIR=$(ROOTDIR) LINUXDIR=linux-4.4.x LINUX_CONFIG=$(ROOTDIR)/linux-4.4.x/.config PROJECT_CONFIG=$(ROOTDIR)/.config ARCH_CONFIG=$(ROOTDIR)/config.arch FIRMWARE_KERNEL_VER=4.4 CROSS_COMPILE=$(CROSS_COMPILE) ROMFSDIR=$(IOT_ROMFS) IMAGEDIR=$(IOT_IMAGES)
MAKE
sha256sum "$trunk/linux-4.4.x/vmlinux" "$trunk/linux-4.4.x/.config" \
  "$trunk/.config" "$trunk/config.arch" > "$results/isolated-image-baseline.sha256"
make -f "$probe/image.mk" ROOTDIR="$trunk" CROSS_COMPILE="$cross" \
  IOT_ROMFS="$probe/romfs" IOT_IMAGES="$probe/images" \
  2>&1 | tee "$results/isolated-image-build.log"
shopt -s nullglob
images=("$probe/images/"*.trx)
test "${#images[@]}" = 1
python3 .internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py "${images[0]}" \
  --report "$results/isolated-trx-board-gates.json"
python3 -B tools/iot/verify-isolated-trx.py "${images[0]}" "$probe/romfs" \
  --unsquashfs "$trunk/tools/mksquashfs_xz/unsquashfs" \
  --report "$results/isolated-trx-content.json"
python3 - "$results" "$probe/romfs" <<'PY'
import hashlib,json,sys
from pathlib import Path
root,romfs=map(Path,sys.argv[1:])
classic=json.loads((root/'isolated-classic-config.json').read_text())
content=json.loads((root/'isolated-trx-content.json').read_text())
if not content.get('isolated_trx_contents_verified') or not classic.get('classic_configuration_staged') or classic.get('classic_navigation_staged') is not True or classic.get('activation_control') is not True:
 raise SystemExit('Classic candidate TRX verification missing')
expected_classic = {
 'www/Advanced_IoT_Content.asp', 'www/classic-iot-config.js', 'www/state.js',
 'www/classic-iot-navigation.js',
}
labels = json.loads(Path('tools/iot/classic-config-labels.json').read_text(encoding='utf-8'))
expected_classic.update(f'www/{lang}.dict' for lang in labels)
if set(classic['sha256']) != expected_classic:
 raise SystemExit('Classic configuration/navigation payload incomplete')
for name,digest in classic['sha256'].items():
 path=romfs/name
 if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
  raise SystemExit('Classic payload changed before image verification: '+name)
iot_page=(romfs/'www/Advanced_IoT_Content.asp').read_bytes()
if iot_page.count(b'WPA2-Personal (PSK), AES (CCMP)')!=1:
 raise SystemExit('Classic IoT page must display its fixed WPA2/AES mode once')
for name in ('www/modern','www/hybrid'):
 if (romfs/name).exists() or (romfs/name).is_symlink():
  raise SystemExit('Classic-only candidate contains retired WebUI: '+name)
httpd=(romfs/'usr/sbin/httpd').read_bytes()
pair=json.loads((root/'paired-image-inputs.json').read_text())
classic['httpd_sha256']=hashlib.sha256(httpd).hexdigest()
if classic['httpd_sha256']!=pair['files']['usr/sbin/httpd']['sha256']:
 raise SystemExit('Classic IoT httpd changed after pairing')
classic['http_routes_verified']=pair['classic_iot_routes']
if any(marker in httpd for marker in
       (b'wr_modern.json', b'modern/index.html', b'hybrid/index.html')):
 raise SystemExit('Classic-only candidate httpd contains retired WebUI routes')
classic['trx_verified']=True
classic['image_sha256']=content['image_sha256']
(root/'isolated-classic-config.json').write_text(json.dumps(classic,indent=2)+'\n')
PY
if [ "${IOT_WG2_EXPERIMENT:-false}" = true ]; then
  python3 -B tools/webui-preview/check_trx_contents.py "${images[0]}" "$probe/romfs" \
    --classic-only --with-iot --without-sqm --with-wg2 --vpn-protocol wg --vpn-protocol awg \
    --report "$results/isolated-wg2-content.json"
fi
sha256sum -c "$results/isolated-image-baseline.sha256"
candidate_name="WR1200JS-IoT-CANDIDATE-${revision:0:8}.trx"
python3 - "$results" "$revision" "${images[0]}" "$candidate_name" "$evidence_only" <<'PY'
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]);revision=sys.argv[2]
board=json.loads((root/'isolated-trx-board-gates.json').read_text())
content=json.loads((root/'isolated-trx-content.json').read_text())
stage=json.loads((root/'isolated-romfs-stage.json').read_text())
image=Path(sys.argv[3]);candidate_name=sys.argv[4]
digest=hashlib.file_digest(image.open('rb'),'sha256').hexdigest()
if board['sha256']!=digest or content['image_sha256']!=digest or not all(board['checks'].values()):
 raise SystemExit('Image reports do not describe the retained candidate')
if stage['source_revision']!=revision or not stage['baseline_unchanged'] or not stage['dependency_closure_at_image_paths_verified']:
 raise SystemExit('Staging proof does not match this source')
features=json.loads((root/'isolated-romfs-radio-features.json').read_text())
if not features['radio_feature_code_verified']:raise SystemExit('Radio feature code check failed')
module_path=stage['module_destination']
module_sha256=stage['replacement_sha256'][module_path]
linked_module=json.loads((root/'ra2-no-host-module/target-result.json').read_text())
if not linked_module['target_module_linked'] or linked_module['module_sha256']!=module_sha256:
 raise SystemExit('Verified ROMFS module does not match the isolated target link')
if content['isolated_trx_contents_verified'] is not True:
 raise SystemExit('Candidate ROMFS verification did not pass')
report={'source_revision':revision,'candidate_image':candidate_name,'sha256':digest,
        'evidence_only':sys.argv[5]=='true',
        'embedded_module_path':module_path,'embedded_module_sha256':module_sha256,
        'bytes':image.stat().st_size,'firmware_partition_bytes':16187392,
        'remaining_partition_bytes':16187392-image.stat().st_size,
        'isolated_image_build_verified':True,'board_structure_and_hwnat_policy_verified':True,'radio_feature_code_verified':True,
        'complete_romfs_extraction_verified':content['isolated_trx_contents_verified'],
        'dependency_closure_at_image_paths_verified':True,'production_promoted':False,
        'main_recovery_admission_diagnostic_verified':stage['main_recovery_admission_diagnostic_verified'],
        'physical_runtime_verified':False}
(root/'isolated-image-verification.json').write_text(json.dumps(report,indent=2)+'\n')
PY
digest="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["sha256"])'   "$results/isolated-image-verification.json")"
candidate_path="isolated-image/$candidate_name"
printf '%s  %s\n' "$digest" "$candidate_path" > "$results/isolated-image.sha256"
if [ "$evidence_only" = false ] || [ "${IOT_WG2_EXPERIMENT:-false}" = true ]; then
  mkdir "$results/isolated-image"
  cp "${images[0]}" "$results/$candidate_path"
  (cd "$results" && sha256sum -c isolated-image.sha256)
fi
printf '%s\n' 'PASS isolated candidate TRX built/extracted; NOT runtime accepted or promoted to release'
