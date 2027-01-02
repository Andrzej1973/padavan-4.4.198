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
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[3]
# The hardware IDs that the stock TP-Link bootloaders ask for.
TPLINK_BOARDS = {"TL_C20-V4": "0xc200004", "TL_WR840N-V4": "0x8400004"}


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


def verify_board_zip(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            raise ValueError(f"{path}: duplicate ZIP member")
        images = {name for name in names
                  if name.endswith((".trx", ".bin")) and PurePosixPath(name).name != "tp_recovery.bin"}
        verified = set()
        for line in archive.read("SHA256SUMS").decode("utf-8").splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
            if not match:
                raise ValueError(f"{path}: invalid SHA256SUMS entry")
            digest, name = match.groups()
            if name in verified:
                raise ValueError(f"{path}: duplicate checksum for {name}")
            with archive.open(name) as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"{path}: checksum mismatch for {name}")
            verified.add(name)
        if not images or not images <= verified:
            raise ValueError(f"{path}: missing firmware image checksum coverage")
        members = set(names)
        for image in sorted(images):
            profile = PurePosixPath(image).parent
            if image.endswith(".bin"):
                recovery = (profile / "tp_recovery.bin").as_posix()
                image_audit = (profile / "image.json").as_posix()
                tplink_audit = (profile / "tplink-image.json").as_posix()
                required = {recovery, image_audit, tplink_audit}
                if not required <= members or not required <= verified:
                    raise ValueError(f"{path}: TP-Link update is missing recovery/audit checksum coverage")
                report = json.loads(archive.read(image_audit))
                tp_report = json.loads(archive.read(tplink_audit))
                image_digest = hashlib.sha256(archive.read(image)).hexdigest()
                recovery_digest = hashlib.sha256(archive.read(recovery)).hexdigest()
                product = report.get("model")
                if product not in TPLINK_BOARDS or not PurePosixPath(image).name.startswith(product + "-"):
                    raise ValueError(f"{path}: TP-Link update is for an unknown or another board")
                if (report.get("image_sha256"), report.get("image_bytes"),
                    report.get("recovery_sha256")) != (
                    image_digest, len(archive.read(image)), recovery_digest
                ):
                    raise ValueError(f"{path}: TP-Link image audit does not match update/recovery files")
                if (tp_report.get("board"), tp_report.get("success"), tp_report.get("image_sha256"),
                    tp_report.get("recovery_sha256"), tp_report.get("hw_id")) != (
                    product, True, image_digest, recovery_digest, TPLINK_BOARDS[product]
                ):
                    raise ValueError(f"{path}: TP-Link v3 audit does not verify the stock v4 header")
            configs = (
                PurePosixPath(image).with_suffix(".config"),
                profile / "firmware.effective.config",
                profile / "firmware.config",
            )
            if not any(candidate.as_posix() in members for candidate in configs):
                raise ValueError(f"{path}: missing build configuration for {image}")
            guides = ("Instructions.md", (profile / "Інструкція.md").as_posix())
            if not any(guide in members and archive.read(guide).strip() for guide in guides):
                raise ValueError(f"{path}: missing installation instructions for {image}")


def verify_receipt(receipt, revision, archive, digest):
    if (receipt.get('revision'), receipt.get('archive'), receipt.get('archive_sha256')) != (
        revision, archive, digest
    ):
        raise ValueError('archive or revision differs from the build receipt')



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
        archives = [args.output / f['name'] for f in files if f['name'].endswith('.zip')]
        if len(archives) != 1:
            raise SystemExit(f'Expected one release ZIP in the {board_id} artifact')
        try:
            verify_board_zip(archives[0])
        except (ValueError, KeyError, zipfile.BadZipFile) as error:
            raise SystemExit(f'{board_id}: invalid release ZIP: {error}') from error
        try:
            receipt = json.loads((target / 'release.json').read_text(encoding='utf-8'))
            archive = archives[0]
            archive_digest = next(f['sha256'] for f in files if args.output / f['name'] == archive)
            verify_receipt(receipt, source['revision'], archive.name, archive_digest)
        except (ValueError, OSError) as error:
            raise SystemExit(f'{board_id}: invalid build receipt: {error}') from error
        build = receipt.get('build')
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
