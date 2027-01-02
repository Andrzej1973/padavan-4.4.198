"""Probe capacity using flags from the kernel's actual compiled object records."""
import argparse
import json
import re
import subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('--compiler', required=True, type=Path)
p.add_argument('--output', required=True, type=Path)
p.add_argument('--first-radio', choices=('mt76x3', 'mi-mini', 'mt7628', 'mt7615', 'rt3883/rt2860v2'), default='mt76x3')
p.add_argument('--second-radio', choices=('mt76x2', 'mt7610', 'rt3883/rt3090', 'none'), default='mt76x2')
a = p.parse_args()
kernel = a.source / 'trunk/linux-4.4.x'
config = (kernel / '.config').read_text(encoding='utf-8')
selector = re.findall(r'^CONFIG_RT_MAX_CLIENTS=(\d+)$', config, re.M)
# The MT7615 driver has a fixed table of 75 stations and no client selector.
if selector != ([] if a.first_radio == 'mt7615' else ['64']):
    raise SystemExit('Unexpected WR kernel client selector')
allowed = {'MT7603', 'MT76x2', 'MT7610', 'BB_SOC', 'MT7603_FPGA', 'MT7628_FPGA',
           'MT7636_FPGA', 'MAC_REPEATER_SUPPORT', 'MULTI_APCLI_SUPPORT',
           'ECONET_ALPHA_RELEASE', 'CONFIG_RT_MAX_CLIENTS'}
result = {}
work = a.output.parent
work.mkdir(parents=True, exist_ok=True)
# The driver sizes its table from CONFIG_RT_MAX_CLIENTS or, on MT7603E, from the chip.
configured = {a.second_radio, 'mi-mini', 'mt7628', 'rt3883/rt2860v2'}
for radio in (a.second_radio, a.first_radio):
    if radio == 'none':
        continue
    directory = kernel / 'drivers/net/wireless/mediatek' / radio
    records = list(directory.rglob('.cmm_info.o.cmd'))
    if len(records) != 1:
        raise SystemExit(f'{radio}: require one actual cmm_info object command')
    flags = []
    defines = re.findall(r'(?:^|\s)(-D[^\s]+)', records[0].read_text(encoding='utf-8'))
    for token in defines:
        if token[2:].split('=', 1)[0] in allowed:
            flags.append(token)
    roaming_flags = sorted({token for token in defines if re.search(
        r'DOT11[KR]|WNM|RRM|80211[KVR]', token, re.I)})
    flags.append('-DCONFIG_RT_MAX_CLIENTS=64')
    if radio == 'mt76x3' and '-DMT7603' not in flags:
        raise SystemExit('MT7603 chipset flag missing from actual object command')
    text = (directory / ('embedded/include' if radio in ('mt7628', 'mt7615') else 'include') / 'oid.h').read_text(encoding='utf-8')
    anchor = '#ifdef CONFIG_RT_MAX_CLIENTS' if radio in configured else '#ifdef BB_SOC'
    if text.count(anchor) != 1 or text.count('#define MAX_NUMBER_OF_ACL') != 1:
        raise SystemExit(f'{radio}: capacity anchors changed')
    block = text[text.index(anchor):text.index('#define MAX_NUMBER_OF_ACL')]
    probe = work / f"{radio.replace('/', '-')}-actual-capacity.c"
    assertion = 'MAX_NUMBER_OF_MAC == 64' if radio in configured else '(MAX_NUMBER_OF_MAC == 75 || MAX_NUMBER_OF_MAC == 58 || MAX_NUMBER_OF_MAC == 41)'
    probe.write_text(block + '\n_Static_assert(' + assertion + ', "unsupported station export capacity");\nunsigned char wr_capacity[MAX_NUMBER_OF_MAC];\n', encoding='utf-8')
    subprocess.run([str(a.compiler.resolve()), '-std=c11', '-mips32r2', '-mabi=32',
                    '-msoft-float', *flags, '-c', str(probe.resolve()), '-o',
                    str(probe.with_suffix('.o').resolve())], check=True)
    out = subprocess.run([str(a.compiler.resolve()), '-E', '-P', *flags, str(probe.resolve())],
                         check=True, capture_output=True, text=True).stdout
    expression = re.findall(r'wr_capacity\[([^\]]+)\]', out)
    # Retain the compiler-expanded expression as evidence; do not eval source text.
    if len(expression) != 1:
        raise SystemExit(f'{radio}: missing compiler capacity expression')
    result[radio] = {'object_command': str(records[0]), 'capacity_expression': expression[0],
                     'flags': flags, 'roaming_compile_flags': roaming_flags}
a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
