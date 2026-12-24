#!/usr/bin/env python3
"""Prepare the complete steering source sequence before the normal build.

Called by the normal build when explicitly selected. Failed preparation must abort the build;
discard that source checkout rather than continuing from partial patches.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('--config', type=Path, required=True)
p.add_argument('--compiler', type=Path, required=True)
a = p.parse_args()
lines = a.config.read_text(encoding='utf-8').splitlines()
if lines.count('CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y') != 1:
    raise SystemExit('Explicit steering build selector required; no preparation performed')
# Use the common service and UI with board-specific driver protocols.
PRODUCTS = ('WR1200JS', 'MI-MINI', 'RT-AC1200GU', 'SNR-ME1', 'MI-4', 'MI-R3Gv2', 'A3004NS')
products = [name for name in PRODUCTS if lines.count(f'CONFIG_FIRMWARE_PRODUCT_ID="{name}"') == 1]
if len(products) != 1:
    raise SystemExit('Complete steering integration requires a supported board profile')
product = products[0]
root = a.source.resolve()
compiler = a.compiler.resolve()
if not compiler.is_file() or not os.access(compiler, os.X_OK):
    raise SystemExit('Executable target compiler required before preparation')
marker = root / 'band-steering-source-integration.json'
abi = root / 'band-steering-source-abi'
if marker.exists() or abi.exists():
    raise SystemExit('Source integration already attempted; use a fresh checkout')
tools = Path(__file__).parent.resolve()
report = {'product': product, 'preparation_complete': False, 'production_installed': False,
          'runtime_verified': False, 'factory_enabled': False, 'steps': []}
def save():
    marker.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
def run(name, *arguments):
    subprocess.run([sys.executable, '-X', 'utf8', str(tools / name),
                    *map(str, arguments)], check=True)
    report['steps'].append(name)
    save()
save()
# Check the exact native persistence inputs before any source mutation.
PERSISTENCE_CHECKS = ('check-native-commit-order.py', 'check-flash-image.py',
              'check-native-flash-readback.py', 'check-native-flash-source.py',
              'check-native-conditional-save.py')
PERSISTENCE_ADAPTER_CHECKS = ('check-native-flash-reader.py', 'check-flash-save-native.py', 'check-flash-save-attempt.py',
                              'check-flash-worker.py', 'check-config-save-owner.py',
                              'check-save-transport.py', 'check-config-save-server.py', 'check-status-channel.py',
                              'check-save-startup.py', 'check-save-route.py')
for check in PERSISTENCE_CHECKS:
    run('../iot/' + check, root/'trunk/linux-4.4.x/drivers/nvram/nvram_linux.c')
for check in PERSISTENCE_ADAPTER_CHECKS:
    run('../iot/' + check)
SOURCE_PREPARERS = ('prepare-idle-aging.py', 'prepare-grant-readback.py',
             'prepare-wps-guards.py', 'prepare-channel-stats.py',
             'prepare-main-bss.py', 'prepare-off-ack.py',
             'prepare-uninitialized-off.py', 'prepare-nvram-snapshot.py',
             'prepare-nvram-commit-order.py', 'prepare-nvram-flash-readback.py',
             'prepare-profile-integration.py', 'prepare-child-reaper.py',
             'prepare-wifi-lifecycle.py', 'prepare-profile-snapshot.py',
             'prepare-wifi-snapshot.py', 'prepare-radio-snapshot.py',
             'prepare-board-defaults.py', 'prepare-web-controls.py',
             'prepare-status-query.py', 'prepare-status-web.py',
             'prepare-status-ui.py', 'prepare-quiet-status-log.py')
for name in SOURCE_PREPARERS:
    if name == 'prepare-board-defaults.py':
        run(name, root, '--board', product)
    else:
        run(name, root)
run('prepare-abi-probe.py', root, '--output', abi)
for radio in ('mt76x2', 'mt76x3'):
    subprocess.run([str(compiler), '-std=gnu11', '-mips32r2', '-mabi=32',
                    '-msoft-float', '-O2', '-c', str(abi / (radio+'-abi.c')),
                    '-o', str(abi / (radio+'-abi.o'))], check=True)
run('read-abi-probe.py', abi)
package_options = []
if product == 'SNR-ME1':
    run('prepare-mt7610-grant-readback.py',
        root / 'trunk/linux-4.4.x/drivers/net/wireless/mediatek/mt7610')
    package_options = ['--mt7610-5g']
run('prepare-package-integration.py', root, '--layout', abi / 'protocol-layout.h', *package_options)
report['preparation_complete'] = True
save()
print('Complete source preparation succeeded; image compilation and runtime remain unverified')
