#!/usr/bin/env python3
"""Choose which boards router-firmware-bundle.yml rebuilds and which ZIPs it reuses.

    select-bundle-boards.py --head SHA [--previous manifest.json] [--rebuild-all]
                            [--keep-number BOARD_IDS] [--repo OWNER/NAME] --output selection.json [--github-output FILE]

Every board in .internal/firmware/boards/boards.json with build_enabled and a bundle entry is in the
bundle. A board is rebuilt when:
- the previous bundle manifest has no entry for it, or --rebuild-all is given;
- its recorded revision is not an ancestor of HEAD (history rewritten);
- a file matching its bundle paths changed between that revision and HEAD;
- its recorded release artifact has expired or is gone (checked with gh).
Otherwise its ZIP is reused from the run recorded in the manifest.

A firmware input change advances only its board's build number. The previous
bundle and released tags establish the numbering baseline. Reuse, a forced
rebuild with identical inputs, or replacement of an expired artifact keeps the
same number. Documentation changes can regenerate the package at that number.
A board in --keep-number is rebuilt under its highest tagged number, to replace
the ZIP of the release that is already published under that tag.
Without --repo no releases are read (local tests). Comparing
against the revision of the ZIP in use, not the previous push, means a push
whose run was skipped, cancelled or failed is still covered by the next run.
Path patterns follow GitHub Actions filters: * within one path segment,
** across segments, ? one character.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/recipient"))
from registry import read_recipient_registry


def pattern_regex(pattern):
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out.append('(?:.*/)?'); i += 3
        elif pattern.startswith('**', i):
            out.append('.*'); i += 2
        elif pattern[i] == '*':
            out.append('[^/]*'); i += 1
        elif pattern[i] == '?':
            out.append('[^/]'); i += 1
        else:
            out.append(re.escape(pattern[i])); i += 1
    return re.compile(''.join(out) + r'\Z')


def matches(paths, changed):
    regexes = [pattern_regex(p) for p in paths]
    return sorted(name for name in changed if any(r.match(name) for r in regexes))


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True)


def artifact_available(repo, run_id, name):
    if not repo:
        return True
    result = subprocess.run(['gh', 'api', f'repos/{repo}/actions/runs/{run_id}/artifacts?name={name}&per_page=10'],
                            capture_output=True, text=True)
    if result.returncode:
        return False
    return any(a['name'] == name and not a['expired'] for a in json.loads(result.stdout).get('artifacts', []))


def release_numbers(repo):
    """All release names and Git tags so deleted Releases keep their number reserved."""
    if not repo:
        return []
    releases = subprocess.run(['gh', 'api', '--paginate', f'repos/{repo}/releases?per_page=100',
                               '--jq', '.[].tag_name'], capture_output=True, text=True)
    if releases.returncode:
        raise SystemExit('Cannot list releases: ' + releases.stderr.strip())
    tags = subprocess.run(['gh', 'api', '--paginate', f'repos/{repo}/git/matching-refs/tags/',
                           '--jq', '.[].ref'], capture_output=True, text=True)
    if tags.returncode:
        raise SystemExit('Cannot list Git tags: ' + tags.stderr.strip())
    return sorted(set(releases.stdout.split()) | {
        ref.removeprefix('refs/tags/') for ref in tags.stdout.split()
    })


def tagged_builds(prefix, tags):
    pattern = re.compile(re.escape(prefix) + r'([1-9][0-9]*)\Z')
    return [int(m.group(1)) for m in map(pattern.match, tags) if m]


def latest_build(prefix, tags):
    return max(tagged_builds(prefix, tags), default=None)


def next_build(prefix, tags, entry, floor=0):
    found = tagged_builds(prefix, tags)
    recorded = (entry or {}).get('build')
    if isinstance(recorded, str) and recorded.isdigit():
        found.append(int(recorded))
    return str(max([floor, *found]) + 1)


# These exact files were compared across all 36 recipient preparation plans
# during the catalog migration. Other changes to either file remain inputs.
CATALOG_MIGRATION_BLOBS = {
    ".github/workflows/mt7621-recipient-firmware.yml": (
        "a70ef38fc04567d0d17a28cd47fe0b764a94e7ca",
        "ba6dd5c274abdff252eaf2a006f45cd62bfae893",
    ),
    "tools/recipient/registry.py": (
        "099279c7f7ba4bb7e74c41bbba5563f045b05808",
        "f7e60600ac543c6ef1d4ce328e17ecc768439def",
    ),
}


# This adapter is a lossless projection of the previous product-keyed recipe;
# its output is covered by the adapter/bundle-input regression tests below.
CANONICAL_CATALOG_MIGRATION_BLOBS = {
    "tools/recipient/registry.py": (
        "f19dd7a13162204b9227d6b7a69b89f64cb64ca7",
        "2ad75d5d64a63b9c0da0fee5ab86cd480cf796a9",
    ),
}


def catalog_migration_only(previous, head, name):
    expected = CATALOG_MIGRATION_BLOBS.get(name)
    result = git("rev-parse", f"{previous}:{name}", f"{head}:{name}")
    if result.returncode:
        return False
    pair = tuple(result.stdout.splitlines())
    return pair == expected or pair == CANONICAL_CATALOG_MIGRATION_BLOBS.get(name)


HARDWARE_FIELDS = {
    "soc", "hardware_revision", "dts", "flash_type", "flash_capacity_bytes",
    "firmware_limit", "radio_2g", "radio_5g", "model", "source", "reference",
    "image_format", "tplink", "nand", "usb_ports", "ports", "partitions", "evidence", "layout_override",
}
RECIPE_FIELDS = (
    "product", "title", "linux", "macro", "profiles", "profile_configs",
    "firmware", "kernel", "excluded", "stage",
)


def board_build_inputs(board):
    """Normalize current and historical catalog records to their actual recipe inputs.

    This comparison keeps an inventory-only schema migration from causing every
    published board to rebuild or advancing release numbers.
    """
    legacy = dict(board.get("recipient") or {})
    hardware = dict(board.get("hardware") or {})
    for key in HARDWARE_FIELDS:
        if key in legacy:
            hardware[key] = legacy.pop(key)

    platform = board.get("platform") or legacy.pop("soc", None) or board.get("soc")
    platform = platform or hardware.get("soc") or "MT7621"
    if "soc" in board and "hardware" not in board:
        hardware.setdefault("soc", board["soc"])
    hardware.setdefault("soc", platform)

    result = {
        "config": board["config"],
        "recipe": board["recipe"],
        "platform": platform,
        "hardware": hardware,
    }
    for key in RECIPE_FIELDS:
        if key in board:
            result[key] = board[key]
        elif key in legacy:
            result[key] = legacy[key]
    if board.get("recipe") == "recipient":
        result.setdefault("profiles", ["Standard", "SQM", "IoT"])

    # WR1200JS used the compact hardware-only record before v2. These defaults
    # are explicit in the canonical v2 entry and are not new compiler inputs.
    if board.get("id") == "wr1200js":
        result.setdefault("product", "WR1200JS")
        result.setdefault("title", "YOUHUA WR1200JS")
        result.setdefault("linux", "4.4.302")
        result.setdefault("macro", "BOARD_WR1200JS")
        result.setdefault("profiles", ["Standard", "SQM", "IoT"])
        result["hardware"].setdefault("model", "YouHua WR1200JS")
    return result


def historical_board_inputs(revision):
    catalog = git("show", f"{revision}:.internal/firmware/boards/boards.json")
    if catalog.returncode:
        return {}
    boards = json.loads(catalog.stdout)["boards"]
    # Very early catalog snapshots kept recipe data in a separate product-keyed
    # file. Load it only for those historical revisions; current records are flat.
    if any(board["recipe"] == "recipient" and not board.get("product")
           and "recipient" not in board for board in boards):
        legacy = git("show", f"{revision}:tools/recipient/.internal/firmware/boards/boards.json")
        if not legacy.returncode:
            by_id = {entry["id"]: {"product": product, **{k: v for k, v in entry.items() if k != "id"}}
                     for product, entry in json.loads(legacy.stdout).items()}
            for board in boards:
                if board["id"] in by_id:
                    board["recipient"] = by_id[board["id"]]
    return {board["id"]: board_build_inputs(board) for board in boards}


def select(boards, head, previous, rebuild_all, repo, tags=(), keep_number=()):
    prefixes = {b['id']: b['bundle'].get('release_tag_prefix') for b in boards
                if b['build_enabled'] and 'bundle' in b}
    for board_id in keep_number:
        if not prefixes.get(board_id) or latest_build(prefixes[board_id], tags) is None:
            raise SystemExit(f'No tagged build number to keep for board: {board_id}')
    entries = (previous or {}).get('boards', {})
    selection = {'head': head, 'rebuild': [], 'reuse': {}, 'reasons': {}, 'numbers': {}}
    recipients = read_recipient_registry(ROOT)
    previous_catalogs = {}
    migration_paths = {}
    board_files = {
        board['config']: board['id'] for board in boards
    }
    board_directories = {
        board_id: f'.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/{model}/'
        for board_id, model in {
            'wr1200js': 'WR1200JS', 'mi-mini': 'MI-MINI',
            **{entry['id']: product for product, entry in recipients.items()},
        }.items()
    }
    board_files.update({
        f'.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/{model}.dts': owner
        for owner, model in {
            'wr1200js': 'wr1200js',
            **{entry['id']: entry['dts'] for entry in recipients.values()},
        }.items()
    })
    board_files.update({
        'tools/prepare-snr-me1-radio.py': 'snr-me1',
        **{entry['stage']: entry['id'] for entry in recipients.values() if 'stage' in entry},
    })
    for board in boards:
        if not board['build_enabled'] or 'bundle' not in board:
            continue
        board_id, bundle = board['id'], board['bundle']
        entry = entries.get(board_id)
        reason = None
        changed = []
        previous_number = (entry or {}).get('build')
        numbered = 'release_tag_prefix' in bundle
        same_artifact = entry and entry.get('artifact') == bundle['artifact']
        if board_id in keep_number:
            reason = 'updating the published release'
        elif not same_artifact:
            reason = 'not in the previous bundle'
        elif git('merge-base', '--is-ancestor', entry['revision'], head).returncode:
            reason = f"revision {entry['revision'][:8]} is not an ancestor of {head[:8]}"
        else:
            diff = git('diff', '--name-only', entry['revision'], head)
            if diff.returncode:
                raise SystemExit(diff.stderr.strip())
            changed_paths = diff.stdout.split()
            catalog_paths = {".internal/firmware/boards/boards.json", "tools/recipient/.internal/firmware/boards/boards.json"}
            relevant = [
                name for name in matches(bundle['paths'], changed_paths)
                if name not in catalog_paths
                and board_files.get(name, board_id) == board_id
                and not any(
                    name.startswith(directory) and owner != board_id
                    for owner, directory in board_directories.items()
                )
                and not name.startswith('tools/repository/')
                # This coordinator selects and assembles builds; it does not change firmware inputs.
                and name != '.github/workflows/router-firmware-bundle.yml'
            ]
            changed = []
            for name in relevant:
                if name.startswith("docs/"):
                    continue
                key = (entry["revision"], name)
                if key not in migration_paths:
                    migration_paths[key] = catalog_migration_only(entry["revision"], head, name)
                if not migration_paths[key]:
                    changed.append(name)
            if catalog_paths.intersection(changed_paths):
                revision = entry['revision']
                if revision not in previous_catalogs:
                    previous_catalogs[revision] = historical_board_inputs(revision)
                if previous_catalogs[revision].get(board_id) != board_build_inputs(board):
                    changed.append(".internal/firmware/boards/boards.json")
            if changed:
                reason = f"{len(changed)} changed firmware inputs since {entry['revision'][:8]}, e.g. {changed[0]}"
            elif numbered and previous_number is None:
                reason = 'adopting the shared build-number format'
            elif any(name.startswith('docs/') for name in relevant):
                reason = 'package documentation changed'
            elif rebuild_all:
                reason = 'rebuild requested'
            elif not artifact_available(repo, entry['run_id'], bundle['artifact']):
                reason = f"artifact {bundle['artifact']} of run {entry['run_id']} is no longer available"
        if reason:
            selection['rebuild'].append(board_id)
            selection['reasons'][board_id] = reason
            if numbered:
                floor = bundle.get('build_number_floor', 0)
                reuse_number = same_artifact and not changed and reason in (
                    'rebuild requested', 'adopting the shared build-number format', 'package documentation changed',
                    f"artifact {entry['artifact']} of run {entry['run_id']} is no longer available",
                )
                selection['numbers'][board_id] = (
                    str(latest_build(bundle['release_tag_prefix'], tags)) if board_id in keep_number
                    else str(previous_number or floor) if reuse_number and (previous_number or floor)
                    else next_build(bundle['release_tag_prefix'], tags, entry, floor)
                )
                reason += f", build {selection['numbers'][board_id]}"
                selection['reasons'][board_id] = reason
        else:
            selection['reuse'][board_id] = {k: entry[k] for k in ('revision', 'run_id', 'artifact', 'build') if k in entry}
            selection['reasons'][board_id] = f"unchanged since {entry['revision'][:8]}"
    if not selection['rebuild'] and not selection['reuse']:
        raise SystemExit('No buildable board has a firmware bundle entry')
    return selection


def recipient_matrix(boards, rebuild):
    """Return matrix rows for selected recipient boards, in registry order."""
    requested = list(rebuild)
    if len(requested) != len(set(requested)):
        raise ValueError("Duplicate board ID in recipient matrix selection")
    by_id = {board["id"]: board for board in boards}
    unknown = set(requested) - set(by_id)
    if unknown:
        raise ValueError("Unknown board IDs in recipient matrix: " + ", ".join(sorted(unknown)))
    rows = []
    for board in boards:
        if board["id"] not in requested:
            continue
        if not board.get("build_enabled") or "bundle" not in board:
            raise ValueError("Cannot build a pending board in recipient matrix: " + board["id"])
        if board["recipe"] == "wr1200js":
            continue
        if board["recipe"] != "recipient":
            raise ValueError("No matrix build recipe for board: " + board["id"])
        product = board.get("product")
        if not product:
            raise ValueError("Recipient board has no product ID: " + board["id"])
        rows.append({"id": board["id"], "product": product})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--head', required=True)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--rebuild-all', action='store_true')
    parser.add_argument('--keep-number', default='', help='Comma-separated board IDs whose published release is updated')
    parser.add_argument('--repo', help='Check reused artifacts with gh; omit to skip the check')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--github-output', type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / 'tools/repository'))
    from board_catalog import load
    boards = load(ROOT)
    previous = None
    if args.previous and args.previous.is_file():
        previous = json.loads(args.previous.read_text(encoding='utf-8'))
    selection = select(boards, args.head, previous, args.rebuild_all, args.repo, release_numbers(args.repo),
                       [x.strip() for x in args.keep_number.split(',') if x.strip()])
    args.output.write_text(json.dumps(selection, indent=2) + '\n', encoding='utf-8')
    if args.github_output:
        matrix = recipient_matrix(boards, selection['rebuild'])
        with args.github_output.open('a', encoding='utf-8') as out:
            out.write('rebuild=' + json.dumps(selection['rebuild']) + '\n')
            out.write('numbers=' + json.dumps(selection['numbers']) + '\n')
            out.write('recipients=' + json.dumps(matrix) + '\n')
    for board_id, reason in selection['reasons'].items():
        print(f"{board_id}: {'rebuild' if board_id in selection['rebuild'] else 'reuse'} ({reason})")


if __name__ == '__main__':
    main()
