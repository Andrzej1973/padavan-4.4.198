#!/usr/bin/env python3
"""Stage firmware, requested configuration, setup guide and license notices."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

artifact = Path(sys.argv[1])
output = Path(sys.argv[2])
board = sys.argv[3]
if not board.replace('-', '').isalnum():
    raise SystemExit('Invalid board ID')
images = list(artifact.rglob('*.trx'))
configs = list(artifact.rglob('firmware-requested.config'))
guides = list(artifact.rglob('SETUP_*.txt'))
if len(images) != 1 or len(configs) != 1 or len(guides) != 1:
    raise SystemExit('Require exactly one TRX, requested config and setup guide')
subprocess.run([sys.executable, str(Path(__file__).with_name('bind-router-guide-image.py')),
                str(images[0]), str(guides[0]), '--check'], check=True)
if output.exists():
    raise SystemExit('Output must be a fresh directory')
notices = []
if board == 'wr1200js':
    licenses = artifact / 'distribution-notices'
    expected = {
        'dropbear-2024.85-LICENSE': 'a99ce657d790b761c132ee7e0de18edb437ae6361e536d991c6a12f36e770445',
        'tcpdump-4.99.4-LICENSE': '8a54594d257e14a5260ac770f1633516cb51e3fc28c40136ce2697014eda7afd',
        'wr1200js-component-notices.txt': '546c17a865d9a0c309b7f0bc2b09d533e6943cd6f7b1d48ce9dc556e8b3233bf',
    }
    for name, digest in expected.items():
        notice = licenses / name
        if not notice.is_file() or hashlib.sha256(notice.read_bytes()).hexdigest() != digest:
            raise SystemExit('Missing or changed WR1200JS license notice: ' + name)
        notices.append(notice)
output.mkdir(parents=True)
shutil.copyfile(images[0], output / images[0].name)
shutil.copyfile(configs[0], output / (board + '.config'))
shutil.copyfile(guides[0], output / guides[0].name)
for notice in notices:
    shutil.copyfile(notice, output / notice.name)
with open(os.environ['GITHUB_OUTPUT'], 'a') as result:
    result.write('archive_name=' + images[0].stem + '_TEST\n')
print('Staged firmware, configuration and model setup guide')
