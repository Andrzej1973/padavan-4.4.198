#!/usr/bin/env python3
"""Verify iPerf3 status UI and handler are present in the selected image."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('trunk', type=Path)
parser.add_argument('report', type=Path)
parser.add_argument('--requested', type=Path)
args = parser.parse_args()
root = args.trunk / 'romfs'
config = (args.trunk / '.config').read_text().splitlines()
enabled = 'CONFIG_FIRMWARE_INCLUDE_IPERF3=y' in config
if args.requested is not None:
    requested = args.requested.read_text().splitlines()
    if enabled != ('CONFIG_FIRMWARE_INCLUDE_IPERF3=y' in requested):
        raise SystemExit('iPerf3 selector differs between the requested and effective config')
if not enabled:
    paths = ('usr/bin/iperf3', 'usr/bin/iperf3.sh')
    unexpected = [name for name in paths if (root / name).exists() or (root / name).is_symlink()]
    if b'/usr/bin/iperf3.sh' in (root / 'sbin/rc').read_bytes():
        unexpected.append('iPerf3 lifecycle entry in sbin/rc')
    args.report.write_text(json.dumps({
        'enabled': False, 'unexpected': unexpected,
    }, indent=2) + '\n')
    if unexpected:
        raise SystemExit('Disabled iPerf3 is still present: ' + ', '.join(unexpected))
    print('PASS: disabled iPerf3 has no binary or compiled lifecycle entry')
    raise SystemExit(0)

checks = {}
try:
    binary = root / 'usr/bin/iperf3'
    header = binary.read_bytes()[:20]
    checks['target_binary'] = (len(header) == 20 and header[:6] == b'\x7fELF\x01\x01' and
                               int.from_bytes(header[18:20], 'little') == 8 and
                               bool(binary.stat().st_mode & 0o111))
    helper = root / 'usr/bin/iperf3.sh'
    checks['lifecycle_helper'] = (helper.is_file() and
                                  bool(helper.stat().st_mode & 0o111) and
                                  helper.read_bytes().startswith(b'#!/bin/sh'))
    rc = (root / 'sbin/rc').read_bytes()
    checks['compiled_lifecycle_entrypoint'] = b'/usr/bin/iperf3.sh' in rc
    defaults = (args.trunk / 'user/shared/defaults.c').read_text(encoding='utf-8')
    checks['factory_off'] = '{ "iperf3_enable", "0" }' in defaults
    variables = (args.trunk / 'user/httpd/variables.c').read_text(encoding='utf-8')
    checks['http_apply_field'] = ('{"iperf3_enable", "", NULL, EVM_RESTART_IPERF3}' in variables and
                                  'RCN_RESTART_IPERF3' in variables)
    page = (root / 'www/Advanced_Services_Content.asp').read_text()
    checks['observation_expiry_ui'] = all(marker in page for marker in (
        'var wrIperf3Generation = 0', 'generation === wrIperf3Generation',
        '}, 45000)', "document.addEventListener('visibilitychange'",
        'Date.now() - wrIperf3SampledAt >= 45000', 'Math.floor(state) === state'))
    ui_markers = ('wr_iperf3_process_status', 'wrIperf3Refresh',
                  "output:'wr_iperf3_process_state'", 'document.hidden',
                  'window.setInterval(wrIperf3Refresh, 30000)',
                  '<% wr_iperf3_process_state(); %>',
                  'wr_iperf3_observed_at', 'toLocaleTimeString()')
    checks['runtime_status_ui'] = all(marker in page for marker in ui_markers)
    test_markers = (
        'id="wr_iperf3_test_help_row"',
        'iperf3 -c <span id="wr_iperf3_lan_address"></span> -t 10',
        "address.textContent = lan_ipaddr ||",
        "showhide_div('wr_iperf3_test_help_row', 0)",
        'WRIperf3TestInstructions', 'WRIperf3TestLimits',
    )
    checks['bounded_lan_test_instructions'] = all(marker in page for marker in test_markers)
    httpd = (root / 'usr/sbin/httpd').read_bytes()
    checks['runtime_status_backend'] = b'wr_iperf3_process_state' in httpd
    checks['compiled_apply_dispatch'] = b'restart_iperf3' in httpd
    status_keys = ('WRIperf3ObservedTitle', 'WRIperf3Off', 'WRIperf3Present',
                   'WRIperf3Missing', 'WRIperf3Unknown', 'WRIperf3StillPresent',
                   'WRIperf3Refresh', 'WRIperf3LastObservation',
                   'WRIperf3NoObservation', 'WRIperf3ObservedNote',
                   'WRIperf3TestTitle', 'WRIperf3TestInstructions',
                   'WRIperf3TestLimits', 'WRIperf3LanAddressUnknown')
    # ROMFS carries the merged dictionaries flat under www/ as *.dict.
    for locale, dictionary in (('EN', 'EN.dict'), ('UK', 'UK.dict'), ('RU', 'RU.dict')):
        translated = (root / 'www' / dictionary).read_text(encoding='utf-8')
        checks['runtime_status_locale_' + locale.lower()] = all(
            ('\n' + key + '=') in translated for key in status_keys)
except (OSError, UnicodeError) as exc:
    checks['image_files_readable'] = False
    error = str(exc)
else:
    error = None
args.report.write_text(json.dumps({
    'scope': 'iPerf3 MIPS binary, lifecycle/Apply wiring, status UI and bounded LAN client-test instructions; actual client test and throughput remain unverified',
    'checks': checks,
    'error': error,
}, indent=2) + '\n')
failed = [name for name, value in checks.items() if not value]
if failed:
    raise SystemExit('iPerf3 image check failed: ' + ', '.join(failed))
print('iPerf3 binary, lifecycle/Apply wiring, status UI and EN/UK/RU labels found in image; client test remains unverified')
