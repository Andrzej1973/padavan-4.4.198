#!/usr/bin/env python3
"""Assemble the router firmware bundle from per-board release artifacts.

    assemble-firmware-bundle.py --selection selection.json --repo OWNER/NAME
                                --run-id ID --output DIR

For each board in the selection the release artifact comes from this run when
it was rebuilt, or from the run recorded in the previous manifest when it was
reused. Each lands in DIR/<board id>/. DIR/manifest.json records, per board,
the source revision, the run that built it, its build number (from the
artifact's release.json, checked against the number the selection chose),
whether it was rebuilt now, and the SHA-256 of every file; DIR/SHA256SUMS covers all files. The next run's
select-bundle-boards.py reads that manifest.
"""
import argparse
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]


def gh(*args):
    return subprocess.run(['gh', 'api', *args], check=True, capture_output=True).stdout


def download(repo, run_id, name, target):
    listing = json.loads(gh(f'repos/{repo}/actions/runs/{run_id}/artifacts?name={name}&per_page=10'))
    found = [a for a in listing.get('artifacts', []) if a['name'] == name and not a['expired']]
    if len(found) != 1:
        raise SystemExit(f'Expected one live artifact {name} in run {run_id}, found {len(found)}')
    archive = zipfile.ZipFile(io.BytesIO(gh(f"repos/{repo}/actions/artifacts/{found[0]['id']}/zip")))
    target.mkdir(parents=True)
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        if member.is_dir():
            continue
        if path.is_absolute() or '..' in path.parts:
            raise SystemExit(f'Unsafe path in artifact {name}: {member.filename}')
        destination = target.joinpath(*path.parts)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(archive.read(member))


def verify_public_zip(path, groups):
    with zipfile.ZipFile(path) as archive:
        names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        if len(set(names)) != len(names) or "SHA256SUMS" not in names:
            raise ValueError(f"{path.name}: duplicate paths or missing SHA256SUMS")
        expected_sums = []
        allowed = {"SHA256SUMS"}
        for group in groups:
            images = [name for name in names if PurePosixPath(name).parent.as_posix() == group
                      and name.endswith(".trx")]
            if len(images) != 1:
                raise ValueError(f"{path.name}: expected one TRX in {group}")
            image, = images
            files = {image, image.removesuffix(".trx") + ".config", f"{group}/Інструкція.md"}
            if not files.issubset(names) or any(archive.getinfo(name).file_size == 0 for name in files):
                raise ValueError(f"{path.name}: incomplete profile folder {group}")
            allowed.update(files)
            expected_sums.append(f"{hashlib.sha256(archive.read(image)).hexdigest()}  {image}")
            if group == "IoT":
                for language in ("EN", "UK"):
                    guides = [name for name in names if PurePosixPath(name).parent.as_posix() == group
                              and PurePosixPath(name).name.endswith(f"RA2-{language}.md")]
                    guides += [name for name in names if PurePosixPath(name).parent.as_posix() == group
                               and PurePosixPath(name).name.endswith(f"RA2-USER-GUIDE-{language}.md")]
                    if len(guides) != 1:
                        raise ValueError(f"{path.name}: expected one {language} IoT guide")
                    allowed.update(guides)
        unexpected = [name for name in names if name not in allowed
                      and not (PurePosixPath(name).parent.as_posix() == "Notices"
                               and PurePosixPath(name).name not in {".", ".."})]
        if unexpected:
            raise ValueError(f"{path.name}: unexpected public archive members: {unexpected}")
        if sorted(archive.read("SHA256SUMS").decode().splitlines()) != sorted(expected_sums):
            raise ValueError(f"{path.name}: TRX checksum manifest mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / 'tools/repository'))
    from board_catalog import load
    bundles = {b['id']: b['bundle'] for b in load(ROOT) if b['build_enabled'] and 'bundle' in b}
    selection = json.loads(args.selection.read_text(encoding='utf-8'))
    if set(selection['rebuild']) | set(selection['reuse']) != set(bundles):
        raise SystemExit('Selection does not cover exactly the buildable boards')
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {'schema': 1, 'revision': selection['head'], 'run_id': int(args.run_id), 'boards': {}}
    sums = []
    for board_id in sorted(bundles):
        rebuilt = board_id in selection['rebuild']
        source = ({'revision': selection['head'], 'run_id': int(args.run_id), 'artifact': bundles[board_id]['artifact']}
                  if rebuilt else selection['reuse'][board_id])
        target = args.output / board_id
        download(args.repo, source['run_id'], source['artifact'], target)
        files = []
        for path in sorted(p for p in target.rglob('*') if p.is_file()):
            data = path.read_bytes()
            relative = path.relative_to(args.output).as_posix()
            digest = hashlib.sha256(data).hexdigest()
            files.append({'name': relative, 'bytes': len(data), 'sha256': digest})
            sums.append(f'{digest}  {relative}')
        if not any(f['name'].endswith('.zip') for f in files):
            raise SystemExit(f'No release ZIP in the {board_id} artifact')
        if rebuilt:
            archives = [target / Path(f['name']).relative_to(board_id)
                        for f in files if f['name'].endswith('.zip')]
            if len(archives) != 1:
                raise SystemExit(f'Expected one public ZIP for {board_id}')
            groups = ('MiMini',) if board_id == 'mi-mini' else ('Standard', 'SQM', 'IoT')
            verify_public_zip(archives[0], groups)
        release = target / 'release.json'
        build = json.loads(release.read_text(encoding='utf-8')).get('build') if release.is_file() else None
        expected = selection.get('numbers', {}).get(board_id) if rebuilt else source.get('build')
        if expected is not None and str(build) != expected:
            raise SystemExit(f'{board_id} artifact has build {build}, expected {expected}')
        source = {k: v for k, v in source.items() if k != 'build'}
        if build is not None:
            source['build'] = str(build)
        manifest['boards'][board_id] = {**source, 'rebuilt': rebuilt, 'files': files}
    (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (args.output / 'SHA256SUMS').write_text('\n'.join(sums) + '\n', encoding='utf-8')
    for board_id, entry in manifest['boards'].items():
        build = f", build {entry['build']}" if 'build' in entry else ''
        print(f"{board_id}: {'rebuilt' if entry['rebuilt'] else 'reused'} {entry['revision'][:8]} "
              f"(run {entry['run_id']}{build}), {len(entry['files'])} files")


if __name__ == '__main__':
    main()
