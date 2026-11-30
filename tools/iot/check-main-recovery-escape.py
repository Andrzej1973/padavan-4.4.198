#!/usr/bin/env python3
"""Run main recovery escape scenarios over the actual composed driver functions.

Extracts ndo_open/ndo_stop, the checked close stages, the deferred executor,
worker, reaper and (when present) the ndo_open takeover from the candidate's
os/linux/rt_main_dev.c, compiles them with a single-threaded host model of RTNL
and the workqueue, and runs the router #1526 down/up scenarios.
Host evidence only: no RF, DMA, IRQ or firmware behaviour is modeled.
"""
import argparse
import runpy
import subprocess
import tempfile
from pathlib import Path

REQUIRED = (
    'static int wr_iot_main_close_continue_checked(',
    'static int wr_iot_main_close_begin_checked(',
    'static int wr_iot_main_close_preclose_once(',
    'static int wr_iot_main_verify_recovery_submit(',
    'int MainVirtualIF_close(IN struct net_device *net_dev)',
    'static int wr_iot_main_recovery_execute(',
    'INT wr_iot_main_recovery_join_complete(RTMP_ADAPTER *adapter)',
    'VOID wr_iot_main_recovery_reap_work_fn(struct work_struct *work)',
    'int MainVirtualIF_open(struct net_device *net_dev)',
    'VOID wr_iot_main_recovery_work_fn(struct work_struct *work)',
)
OPTIONAL = (
    'static void wr_iot_main_recovery_open_takeover(',
)


def function(source, signature):
    if source.count(signature) != 1:
        raise SystemExit('ambiguous or missing function: ' + signature)
    start = source.index(signature)
    opening = source.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        if end >= len(source):
            raise SystemExit('unterminated function: ' + signature)
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return start, source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path, help='composed mt76x3 driver tree')
    parser.add_argument('--keep', type=Path, help='write the generated fixture here')
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    source = (args.candidate / 'os/linux/rt_main_dev.c').read_text(encoding='utf-8')
    failures = 0
    # Later ra2 experiment layers bind inside the executor (optional run
    # 46451954619 failed when this layer renamed it). Keep them composable.
    binding = runpy.run_path(str(here / 'physical-stop-main-binding.py'))
    try:
        binding['compose'](source)
        print('ok    downstream physical-stop Main binding accepts the composed executor')
    except ValueError as error:
        print('FAIL  downstream physical-stop Main binding refused: ' + str(error))
        failures += 1
    # package-candidate-pair.py requires these exact strings in the built module
    # (optional run 46459545287 failed on a stale reaper string). Check the
    # composed C source before any target build.
    pair = runpy.run_path(str(here / 'package-candidate-pair.py'))
    plain = source.replace('KERN_WARNING "', '"').replace('KERN_INFO "', '"')
    missing = [m.decode() for m in pair['RESTART_DIAGNOSTICS']['driver:mt76x3_ap']
               if '"' + m.decode().replace('\n', '\\n') + '"' not in plain]
    if missing:
        print('FAIL  module diagnostics required by packaging are absent: ' +
              '; '.join(s.rstrip('\n') for s in missing))
        failures += 1
    else:
        print('ok    every packaging-required module diagnostic is in the composed source')
    pieces = [function(source, sig) for sig in REQUIRED]
    pieces += [function(source, sig) for sig in OPTIONAL if sig in source]
    attempts = [l for l in source.splitlines()
                if l.startswith('#define WR_IOT_MAIN_RECOVERY_MAX_ATTEMPTS')]
    if len(attempts) != 1:
        raise SystemExit('reaper attempt bound missing')
    # Keep the composed definition order so static calls resolve as in the TU.
    extracted = attempts[0] + '\n\n' + '\n\n'.join(text for _, text in sorted(pieces))
    template = (here / 'main-recovery-escape-fixture.c.in').read_text(encoding='utf-8')
    marker = '/* EXTRACTED_FUNCTIONS */'
    if template.count(marker) != 1:
        raise SystemExit('fixture marker changed')
    fixture = template.replace(marker, extracted)
    with tempfile.TemporaryDirectory(prefix='wr-main-escape-') as tmp:
        c = Path(tmp) / 'check.c'
        c.write_text(fixture, encoding='utf-8')
        if args.keep:
            args.keep.write_text(fixture, encoding='utf-8')
        subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                        '-Wno-unused-function', '-fsanitize=address,undefined',
                        '-fno-pie', '-no-pie',
                        '-I' + str(args.candidate / 'include'), '-I' + str(here),
                        str(c), '-o', str(Path(tmp) / 'check')], check=True)
        result = subprocess.run([str(Path(tmp) / 'check')])
    if failures and not result.returncode:
        print(f'FAIL composed source preconditions: {failures} failure(s)')
    raise SystemExit(1 if failures else result.returncode)


if __name__ == '__main__':
    main()
