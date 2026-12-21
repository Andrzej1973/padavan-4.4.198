#!/usr/bin/env python3
"""Stage firmware, requested configuration, setup guide and license notices."""
import runpy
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
    expected = runpy.run_path(str(Path(__file__).with_name("wr1200js-notices.py")))["expected_notices"](licenses)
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
