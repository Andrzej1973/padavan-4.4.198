#!/usr/bin/env python3
"""Capture selected manifest-verified candidate source inputs for diagnostics.

Usage: capture-prepared-source.py MANIFEST DRIVER OUTPUT
Source/host evidence only; compilation and runtime are verified separately.
"""
import argparse, hashlib, json, pathlib

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('manifest', type=pathlib.Path)
parser.add_argument('driver', type=pathlib.Path)
parser.add_argument('snapshot', type=pathlib.Path)
parser.add_argument('--variant', choices=('legacy', 'peer82'), default='peer82')
args = parser.parse_args()
manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
driver = args.driver
snapshot = args.snapshot
selected = {
    'mac/mt_mac.c', 'tx_rx/txs.c', 'common/cmm_data_pci.c',
    'ap/ap_connect.c', 'ap/ap_mbss.c', 'hw_ctrl/cmm_asic_mt.c',
    'os/linux/rt_main_dev.c',
    'include/wr-iot-beacon-producer-kernel.h',
    'include/ra2-software-off.h', 'include/beacon-filter-owner-kernel.h',
    'common/mlme.c', 'common/cmm_wpa.c', 'ap/ap_wpa.c',
    'mgmt/mgmt_entrytb.c', 'include/mlme.h',
    'include/ra2-rekey-admission.h', 'include/rtmp.h',
    'ap/ap_assoc.c', 'ap/ap_repeater.c',
    'include/assoc-generation.h', 'include/assoc-generation-kernel.h',
    'include/ra2-gtk-request-kernel.h', 'ap/ap_auth.c', 'ap/ap_cfg.c',
    'include/ra2-association-owner.h','include/ra2-mutation-admission-kernel.h',
    'include/ra2-rekey-peer-scope.h','include/wr-iot-peer-normal-insert.inc',
}
captured = {}
captured_bytes = 0
if manifest['target_compiled'] or manifest['production_installed']:
    raise SystemExit('Candidate manifest makes an unsupported claim')
for name, expected in manifest['candidate_driver_sha256'].items():
    path = driver / name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit('Isolated source copy mismatch: ' + name)
hashes = manifest['candidate_driver_sha256'] if args.variant == 'legacy' else manifest['merged_driver_sha256']
if args.variant == 'legacy':
    selected &= hashes.keys()
    if not selected:
        raise SystemExit('No legacy diagnostic sources recorded in manifest')
pending = {}
for name in sorted(selected):
    expected = hashes.get(name)
    # Earlier producer stages have not installed all successor headers yet.
    if expected is None:
        if name in {'include/ra2-rekey-admission.h', 'include/assoc-generation.h',
                    'include/assoc-generation-kernel.h','include/ra2-gtk-request-kernel.h',
                    'include/ra2-association-owner.h','include/ra2-mutation-admission-kernel.h',
                    'include/ra2-rekey-peer-scope.h','include/wr-iot-peer-normal-insert.inc'}:
            continue
        raise SystemExit('Required diagnostic source absent from manifest: ' + name)
    path = driver / name
    if path.is_symlink() or not path.is_file():
        raise SystemExit('Regular diagnostic source required: ' + name)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit('Diagnostic source differs from merged manifest: ' + name)
    captured_bytes += len(data)
    if captured_bytes > 6 * 1024 * 1024:
        raise SystemExit('Focused prepared-source snapshot exceeds budget')
    pending[name] = data
    captured[name] = {'sha256': expected, 'bytes': len(data)}
for name, data in pending.items():
    target = snapshot / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
snapshot.mkdir(parents=True, exist_ok=True)
(snapshot / 'index.json').write_text(json.dumps({
    'scope': 'Hash-checked prepared source inputs; compilation/runtime recorded separately',
    'files': captured, 'bytes': captured_bytes,
}, indent=2) + '\n', encoding='utf-8')
