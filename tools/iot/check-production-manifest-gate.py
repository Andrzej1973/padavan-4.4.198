#!/usr/bin/env python3
"""Check that no flashable IoT TRX is built while any composition manifest
says production_installed is not true (router #1526 flashed such an image)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
gate = here / 'production-manifest-gate.py'
stage = here / 'ci-stage-candidate-romfs.sh'
failures = 0


def check(cond, what):
    global failures
    print(('ok    ' if cond else 'FAIL  ') + what)
    failures += 0 if cond else 1


def run_gate(root):
    return subprocess.run([sys.executable, '-B', str(gate), str(root),
                           '--report', str(root / 'gate.json')],
                          capture_output=True, text=True)


def write(root, rel, data):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding='utf-8')


check(gate.is_file(), 'gate tool exists')
if gate.is_file():
    with tempfile.TemporaryDirectory(prefix='wr-gate-') as tmp:
        root = Path(tmp)
        # Shape of the #1526 results: merged manifest and module result say false.
        write(root, 'merged-source-manifest.json', {'production_installed': False,
                                                   'candidate_driver_sha256': {}})
        write(root, 'ra2-no-host-module/target-result.json', {'production_installed': False})
        write(root, 'isolated-installation.json', {'production_installed': False})
        r = run_gate(root)
        report = json.loads((root / 'gate.json').read_text()) if (root / 'gate.json').exists() else {}
        check(r.returncode == 3, '#1526 manifests withhold the TRX (exit 3)')
        check(report.get('trx_allowed') is False and
              set(report.get('blocking', [])) == {'merged-source-manifest.json',
                                                  'ra2-no-host-module/target-result.json',
                                                  'isolated-installation.json'},
              'report names every blocking manifest')
        write(root, 'merged-source-manifest.json', {'production_installed': True})
        write(root, 'ra2-no-host-module/target-result.json', {'production_installed': True})
        write(root, 'nested/deeper/layer.json', {'layer': {'production_installed': False}})
        check(run_gate(root).returncode == 3, 'a nested false flag also withholds')
        write(root, 'nested/deeper/layer.json', {'layer': {'production_installed': True}})
        check(run_gate(root).returncode == 3, 'experimental installation report withholds')
        (root / 'isolated-installation.json').unlink()
        r = run_gate(root)
        check(r.returncode == 3 and 'isolated-installation.json' in
              json.loads((root / 'gate.json').read_text())['blocking'],
              'missing installation report withholds alongside true flags')
        write(root, 'isolated-installation.json', {'production_installed': True})
        r = run_gate(root)
        check(r.returncode == 0 and json.loads((root / 'gate.json').read_text())['trx_allowed'],
              'all manifests true allows the TRX')
        broken = root / 'broken.json'
        broken.write_text('{"production_installed":', encoding='utf-8')
        r = run_gate(root)
        check(r.returncode == 3 and 'broken.json' in json.loads((root / 'gate.json').read_text())['blocking'],
              'malformed manifest withholds even alongside true flags')
        broken.unlink()
        required = root / 'ra2-no-host-module/target-result.json'
        required.unlink()
        r = run_gate(root)
        check(r.returncode == 3 and 'ra2-no-host-module/target-result.json' in
              json.loads((root / 'gate.json').read_text())['blocking'],
              'missing required manifest withholds alongside true flags')
        write(root, 'ra2-no-host-module/target-result.json', {})
        check(run_gate(root).returncode == 3, 'required manifest without flag withholds')
        write(root, 'ra2-no-host-module/target-result.json', {'production_installed': True})

        write(root, 'merged-source-manifest.json', {'production_installed': 'yes'})
        check(run_gate(root).returncode == 3, 'non-boolean flag withholds')
    with tempfile.TemporaryDirectory(prefix='wr-gate-') as tmp:
        check(run_gate(Path(tmp)).returncode == 3, 'no manifest at all withholds')

text = stage.read_text(encoding='utf-8')
gate_at = text.find('production-manifest-gate.py')
installation_at = text.find("results / 'isolated-installation.json'")
check(0 <= installation_at < gate_at,
      'installed artifact identities are recorded before the TRX gate')

make_at = text.find('make -f "$probe/image.mk"')
copy_at = text.find('mkdir "$results/isolated-image"')
check(gate_at != -1 and make_at != -1 and gate_at < make_at,
      'TRX staging runs the gate before the image build')
check(gate_at != -1 and gate_at < copy_at,
      'the gate runs before any TRX is retained in results')

if failures:
    print(f'FAIL production manifest TRX gate: {failures} failure(s)')
    sys.exit(1)
print('PASS production manifest TRX gate: false/missing/nested flags withhold the isolated TRX before image build')
