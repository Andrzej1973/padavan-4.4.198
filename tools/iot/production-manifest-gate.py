#!/usr/bin/env python3
"""Withhold a flashable IoT TRX unless every composition manifest is production.

Scans every JSON file under the results directory for production_installed
keys at any depth. Exit 0 only when at least one flag exists and all are the
boolean true; otherwise exit 3 and record why. The candidate ROMFS and all
source/host/target checks still run; only the TRX image is withheld.
"""
import argparse
import json
import sys
from pathlib import Path

WITHHELD = 3
REQUIRED = {"merged-source-manifest.json", "ra2-no-host-module/target-result.json"}


def flags(value, path=()):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == 'production_installed':
                yield path + (key,), item
            yield from flags(item, path + (key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from flags(item, path + (str(index),))


def evaluate(root):
    seen, blocking = [], []
    for manifest in sorted(root.rglob('*.json')):
        rel = manifest.relative_to(root).as_posix()
        try:
            data = json.loads(manifest.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            blocking.append(rel)
            continue
        found = list(flags(data))
        if not found:
            continue
        seen.append(rel)
        if any(value is not True for _, value in found):
            blocking.append(rel)
    blocking = sorted(set(blocking) | (REQUIRED - set(seen)))
    allowed = not blocking
    return {'trx_allowed': allowed, 'manifests_with_flag': seen, 'blocking': blocking,
            'reason': 'all composition manifests production_installed=true' if allowed else
                      ('no composition manifest found' if not seen else
                       'missing or unreadable manifest, or production flag not confirmed')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.results)
    args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if not report['trx_allowed']:
        print('WITHHELD isolated IoT TRX: ' + report['reason'] +
              ''.join('\n  ' + name for name in report['blocking']))
        sys.exit(WITHHELD)
    print('ALLOWED isolated IoT TRX: ' + report['reason'])


if __name__ == '__main__':
    main()
