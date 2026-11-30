#!/usr/bin/env python3
"""Bound main recovery by RTNL time budget and let ndo_open finish a deferred close.

In-place layer for the isolated peer82 candidate (run after prepare-driver-api).
1. The reviewed reaper is replaced: RTNL misses no longer spend execution
   attempts; they spend WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES with a growing delay.
2. ndo_open takes over a pending/retained CLOSE_INCOMPLETE owner: it joins both
   callbacks and runs the exact retained continuation inline, without ever
   releasing the RTNL that ndo_open holds.
3. A close that stops at stage 2 logs the radio shutdown stages.
4. Every worker attempt logs its RTNL miss or its result.
Not production installed, target compiled or runtime verified.
"""
import argparse
import hashlib
import json
from pathlib import Path

MAIN = 'os/linux/rt_main_dev.c'
# Reviewed reaper body; the same digest is approved in reviewed-recovery-predecessor.py.
REVIEWED_REAPER_SHA256 = '94920f104135ea2650db70e639156549e21321100249c13b12abe6397cfa8126'


def function_span(text, signature):
    if text.count(signature) != 1:
        raise ValueError('ambiguous or missing function: ' + signature)
    start = text.index(signature)
    end = text.index('\n}', start) + 2
    return start, end


def one(text, old, new, what):
    if text.count(old) != 1:
        raise ValueError(f'unreviewed anchor ({what}): found {text.count(old)}')
    return text.replace(old, new, 1)


def patch(text, reaper, takeover):
    # Replace the reviewed reaper; the open takeover follows it, before ndo_open.
    marker = 'VOID wr_iot_main_recovery_reap_work_fn(struct work_struct *work)'
    if reaper.count(marker) != 1 or 'open_takeover' in reaper or takeover.count(
            'static void wr_iot_main_recovery_open_takeover(') != 1:
        raise ValueError('escape fragments changed')
    start, end = function_span(text, marker)
    reviewed = text[start:end].encode()
    if hashlib.sha256(reviewed).hexdigest() != REVIEWED_REAPER_SHA256:
        raise ValueError('reaper is not the reviewed predecessor')
    text = (text[:start] + reaper.rstrip('\n') + '\n\n' + takeover.rstrip('\n') +
            text[end:])

    # Inline mode never releases the caller's RTNL.
    text = one(text,
        'static int wr_iot_main_recovery_execute(PRTMP_ADAPTER adapter, int *rtnl_released)\n{',
        'static int wr_iot_main_recovery_execute_mode(PRTMP_ADAPTER adapter,\n'
        ' int *rtnl_released, int keep_rtnl)\n{', 'executor signature')
    start, end = function_span(text, 'static int wr_iot_main_recovery_execute_mode(')
    body = one(text[start:end], ' if (!bound) goto retain;\n rtnl_unlock();\n *rtnl_released=1;\n',
        ' if (!bound) goto retain;\n'
        ' if (!keep_rtnl) {\n'
        '  rtnl_unlock();\n'
        '  *rtnl_released=1;\n'
        ' }\n', 'executor RTNL release')
    body += ('\n\nstatic int wr_iot_main_recovery_execute(PRTMP_ADAPTER adapter, int *rtnl_released)\n'
             '{\n return wr_iot_main_recovery_execute_mode(adapter, rtnl_released, 0);\n}')
    text = text[:start] + body + text[end:]

    # ndo_open: take over before the reopen admission check.
    start, end = function_span(text, 'int MainVirtualIF_open(struct net_device *net_dev)')
    body = one(text[start:end],
        ' adapter = (PRTMP_ADAPTER)pAd;\n RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);\n'
        ' admitted = net_dev == adapter->net_dev &&\n',
        ' adapter = (PRTMP_ADAPTER)pAd;\n'
        ' /* RTNL held: finish a deferred last-user close before admission. */\n'
        ' if (net_dev == adapter->net_dev)\n'
        '  wr_iot_main_recovery_open_takeover(adapter);\n'
        ' RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);\n'
        ' admitted = net_dev == adapter->net_dev &&\n', 'main open admission')
    text = text[:start] + body + text[end:]

    # Close continuation: log the shutdown stages when stage 2 cannot finish.
    start, end = function_span(text, 'static int wr_iot_main_close_continue_checked(')
    body = text[start:end]
    body = one(body,
        ' if (close_stage == 2U &&\n'
        '     wr_iot_virtual_down_checked(adapter, ticket) != NDIS_STATUS_SUCCESS)\n'
        '  return -1;\n',
        ' if (close_stage == 2U) {\n'
        '  int down_status = (int)wr_iot_virtual_down_checked(adapter, ticket);\n'
        '  if (down_status != (int)NDIS_STATUS_SUCCESS) {\n'
        '   RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '   shutdown_stage = adapter->wr_iot_transition.shutdown_stage;\n'
        '   radio_off_stage = adapter->wr_iot_transition.mt_radio_off_stage;\n'
        '   down_stage = adapter->wr_iot_transition.virtual_down_stage;\n'
        '   RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '   printk(KERN_WARNING "MT7603 main close stopped at stage 2: virtual_down=%d op=%u shutdown_stage=%u mt_radio_off_stage=%u virtual_down_stage=%u\\n",\n'
        '     down_status, (unsigned int)ticket->operation, shutdown_stage,\n'
        '     radio_off_stage, down_stage);\n'
        '   return -1;\n'
        '  }\n'
        ' }\n', 'continuation virtual down')
    body = one(body,
        '       &release_pin)) {\n'
        '  RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  return -1;\n'
        ' }\n',
        '       &release_pin)) {\n'
        '  shutdown_stage = adapter->wr_iot_transition.shutdown_stage;\n'
        '  radio_off_stage = adapter->wr_iot_transition.mt_radio_off_stage;\n'
        '  down_stage = adapter->wr_iot_transition.virtual_down_stage;\n'
        '  RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  printk(KERN_WARNING "MT7603 main close stopped at stage %u: physical_receipt=%d op=%u shutdown_stage=%u mt_radio_off_stage=%u virtual_down_stage=%u\\n",\n'
        '    close_stage, physical_receipt, (unsigned int)ticket->operation,\n'
        '    shutdown_stage, radio_off_stage, down_stage);\n'
        '  return -1;\n'
        ' }\n', 'continuation completion')
    body = one(body, ' unsigned int close_stage;\n',
        ' unsigned int close_stage;\n'
        ' unsigned int shutdown_stage, radio_off_stage, down_stage;\n', 'continuation locals')
    text = text[:start] + body + text[end:]

    # Worker: log every RTNL miss and every executed attempt.
    start, end = function_span(text, 'VOID wr_iot_main_recovery_work_fn(struct work_struct *work)')
    body = text[start:end]
    body = one(body,
        ' if (!rtnl_trylock()) {\n'
        '  ULONG flags;\n'
        '  RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  wr_iot_main_recovery_rtnl_unavailable(&adapter->wr_iot_main_recovery);\n'
        '  RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  return;\n'
        ' }\n'
        ' {\n'
        '  int rtnl_released=0;\n'
        '  (void)wr_iot_main_recovery_execute(adapter, &rtnl_released);\n'
        '  if (!rtnl_released) rtnl_unlock();\n'
        ' }\n',
        ' if (!rtnl_trylock()) {\n'
        '  ULONG flags;\n'
        '  unsigned int rtnl_misses;\n'
        '  RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  wr_iot_main_recovery_rtnl_unavailable(&adapter->wr_iot_main_recovery);\n'
        '  rtnl_misses = adapter->wr_iot_main_recovery.rtnl_misses;\n'
        '  RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  printk_ratelimited(KERN_INFO "MT7603 main recovery deferred: RTNL busy, rtnl_misses=%u\\n",\n'
        '    rtnl_misses);\n'
        '  return;\n'
        ' }\n'
        ' {\n'
        '  ULONG flags;\n'
        '  int rtnl_released=0, result;\n'
        '  unsigned int attempts, phase;\n'
        '  result = wr_iot_main_recovery_execute(adapter, &rtnl_released);\n'
        '  if (!rtnl_released) rtnl_unlock();\n'
        '  RTMP_IRQ_LOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  attempts = adapter->wr_iot_main_recovery.attempts;\n'
        '  phase = adapter->wr_iot_main_recovery.phase;\n'
        '  RTMP_IRQ_UNLOCK(&adapter->wr_iot_transition_lock, flags);\n'
        '  printk(KERN_WARNING "MT7603 main recovery attempt %u: result=%d phase=%u\\n",\n'
        '    attempts, result, phase);\n'
        ' }\n', 'recovery worker')
    return text[:start] + body + text[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('driver', type=Path)
    args = parser.parse_args()
    root = args.driver
    manifest_path = root.with_name(root.name + '.manifest.json')
    manifest = json.loads(manifest_path.read_text())
    actual = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in root.rglob('*') if p.is_file()}
    if (manifest.get('production_installed') is not False or
            manifest.get('target_compiled') is not False or
            manifest.get('merged_driver_sha256') != actual or
            'main_recovery_escape_layer' in manifest):
        parser.error('Expected unchanged isolated candidate with full source inventory')
    here = Path(__file__).resolve().parent
    reaper = (here / 'main-recovery-reaper-budget.inc').read_text(encoding='utf-8')
    takeover = (here / 'main-recovery-open-takeover.inc').read_text(encoding='utf-8')
    path = root / MAIN
    updated = patch(path.read_text(encoding='utf-8'), reaper, takeover)
    digest = hashlib.sha256(updated.encode()).hexdigest()
    manifest['main_recovery_escape_layer'] = {
        'input_sha256': actual[MAIN], 'output_sha256': digest,
        'rtnl_miss_budget': 'separate from execution attempts',
        'open_takeover': 'CLOSE_INCOMPLETE continuation under caller RTNL',
        'target_compiled': False, 'runtime_verified': False}
    manifest['merged_driver_sha256'][MAIN] = digest
    manifest['candidate_driver_sha256'][MAIN] = digest
    path.write_text(updated, encoding='utf-8', newline='\n')
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print('Staged main recovery RTNL budget, ndo_open takeover and per-attempt diagnostics; not runtime verified')


if __name__ == '__main__':
    main()
