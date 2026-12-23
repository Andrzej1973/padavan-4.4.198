#!/usr/bin/env python3
"""Prepare board build support and explicit factory-OFF service defaults.

Run only in the complete steering integration sequence, before kernel config
generation. This does not supply the driver patches, daemon, rc or WebUI.
MI-MINI and SNR-ME1 generate and verify their kernel selectors separately.
"""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('--board', choices=('WR1200JS', 'MI-MINI', 'RT-AC1200GU', 'SNR-ME1', 'MI-R3Gv2', 'MI-4'), default='WR1200JS')
args = p.parse_args()
root = args.source
configure_kernel = args.board in ('WR1200JS', 'RT-AC1200GU', 'MI-R3Gv2', 'MI-4')
board = root / 'trunk/configs/boards' / args.board / 'kernel-4.4.x.config'
defaults = root / 'trunk/user/shared/defaults.c'
original_defaults = defaults.read_bytes()
text = defaults.read_text(encoding='utf-8')
if configure_kernel:
    original_board = board.read_bytes()
    config = board.read_text(encoding='utf-8')
    for required in (f'CONFIG_RALINK_BUILTIN_DTB_NAME="{args.board.lower()}"',
                     'CONFIG_FIRST_IF_MT7603E=y', 'CONFIG_RT_SECOND_IF_MT7612E=y',
                     'CONFIG_MT76X3_AP=m', 'CONFIG_MT76X2_AP=m'):
        if config.splitlines().count(required) != 1:
            raise ValueError(f'{args.board} board selection changed; no files written')
    for symbol in ('MT7603E_BAND_STEERING_7603', 'RT_BAND_STEERING'):
        disabled = '# CONFIG_'+symbol+' is not set'
        if config.splitlines().count(disabled) != 1:
            raise ValueError('Expected disabled steering selector; no files written')
        config = config.replace(disabled, 'CONFIG_'+symbol+'=y')
anchor = '\t{ "wl_band_steering", "0" },'
if text.count(anchor) != 1 or text.count('{ "rt_band_steering", "0" }') != 1 or 'wr_bs_enable' in text:
    raise ValueError('Factory-OFF defaults changed; no files written')
array_anchor = 'struct nvram_pair router_defaults[] = {\n'
if text.count(array_anchor) != 1:
    raise ValueError('Defaults array anchor changed; no files written')
text = text.replace(array_anchor, array_anchor+
                    '\t{ "wr_bs_enable", "0" }, /* coordinated WR steering: factory OFF */\n')
changed = [(defaults, original_defaults)]
if configure_kernel:
    board.write_text(config, encoding='utf-8')
    changed.insert(0, (board, original_board))
defaults.write_text(text, encoding='utf-8')
report = {'board': args.board, 'runtime_verified': False, 'factory_enabled': False,
          'files': {str(path.relative_to(root)): {
              'before_sha256': hashlib.sha256(before).hexdigest(),
              'after_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
              for path, before in changed}}
(root / 'band-steering-board-defaults.json').write_text(json.dumps(report, indent=2)+'\n')
print('Prepared WR steering build selectors and factory-OFF defaults')
