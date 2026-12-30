#!/usr/bin/env python3
"""Regression: same catalogue output, denied pending boards, corrupt paths/profiles."""
import copy,json,shutil,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
from board_catalog import load,select,MT7620_TOOLS,mt7620_files
from audit import links
root=Path(__file__).resolve().parents[2]
original=json.loads((root/'.internal/firmware/boards/boards.json').read_text())
with tempfile.TemporaryDirectory(prefix='wr-phase1-profile-check-') as d:
 out=Path(d)
 paths=[b['config'] for b in original['boards']]+[b['bundle']['workflow'] for b in original['boards'] if 'bundle' in b]+['.github/workflows/router-firmware-bundle.yml']+['.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/'+n for n in ['board.h','board.mk','kernel-4.4.x.config']]
 paths+=['.internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py']+['tools/mt7620/'+n for n in MT7620_TOOLS]+['tools/mt7620/dts','.internal/build-engine/compile/recipient.sh','tools/mt7628','tools/rt3883']+mt7620_files(root)
 paths+=['.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/'+n for n in ['wr1200js.dts','mt7621-spi-16m-wr1200js-layout.dtsi']]
 for name in paths:
  p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
  if (root/name).is_dir():shutil.copytree(root/name,p,dirs_exist_ok=True)
  else:shutil.copyfile(root/name,p)
 def write(data):
  path=out/'.internal/firmware/boards/boards.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data))
 write(original);boards=load(out)
 recipients=[b for b in original['boards'] if b['recipe']=='recipient']
 for message, change in (
  ('Duplicate firmware product ID',lambda b:b.update(product=recipients[1]['product'])),
  ('Missing firmware product',lambda b:b.pop('product')),
  ('canonical hardware record',lambda b:b.update(recipient={'product':b['product']})),
 ):
  variant=copy.deepcopy(original)
  change(next(b for b in variant['boards'] if b['id']==recipients[0]['id']))
  write(variant)
  try:load(out)
  except ValueError as error:assert message in str(error),str(error)
  else:raise AssertionError(message+' was accepted')
 write(original)
 wr,mini,r4=original['boards'][:3]
 snr=next(b for b in original['boards'] if b['id']=='snr-me1')
 asus=next(b for b in original['boards'] if b['id']=='rt-ac1200gu')
 assert select(boards,'all-supported')==original['boards']
 assert select(boards,'mi-4','recipient')==[r4]
 assert select(boards,'all-supported','wr1200js')==[wr]
 assert select(boards,'wr1200js,wr1200js','wr1200js')==[wr]
 assert select(boards,'mi-mini')==[mini] and select(boards,'mi-mini','recipient')==[mini]
 for selection,recipe in [('mi-4','wr1200js'),('rt-ac1200gu','wr1200js'),('future-board',None),('mi-mini','wr1200js'),('wr1200js,mi-mini','wr1200js')]:
  try:select(boards,selection,recipe)
  except ValueError:pass
  else:raise AssertionError('Admitted '+selection)
 variants=[]
 data=copy.deepcopy(original);data['boards'].append(copy.deepcopy(data['boards'][0]));variants.append(data)
 data=copy.deepcopy(original);data['boards'][0]['config']='../outside.config';variants.append(data)
 data=copy.deepcopy(original);data['boards'][2]['bundle']['workflow']='.github/workflows/missing.yml';variants.append(data)
 data=copy.deepcopy(original);data['boards'][1]['recipe']='wr1200js';variants.append(data)
 data=copy.deepcopy(original);data['boards'][0]['build_enabled']='true';variants.append(data)
 for data in variants:
  write(data)
  try:load(out)
  except ValueError:pass
  else:raise AssertionError('Invalid catalogue accepted')
 write(original);profile=out/original['boards'][0]['config'];old=profile.read_text();profile.write_text(old.replace('CONFIG_PRODUCT=MT7621','CONFIG_PRODUCT=MT7620'))
 try:load(out)
 except ValueError:pass
 else:raise AssertionError('Wrong SoC accepted')
 profile.write_text(old)
 assert 'CONFIG_FIRMWARE_INCLUDE_SQM=n' in old
 for invalid_sqm in ('CONFIG_FIRMWARE_INCLUDE_SQM=y', ''):
  profile.write_text(old.replace('CONFIG_FIRMWARE_INCLUDE_SQM=n', invalid_sqm))
  try:load(out)
  except ValueError as error:assert 'Standard WR1200JS profile must exclude CAKE/SQM' in str(error)
  else:raise AssertionError('Invalid Standard SQM policy accepted')
 profile.write_text(old)
 for name,old_value,new_value in [
  ('.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/wr1200js.dts','YouHua WR1200JS','Wrong board'),
  ('.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/mt7621-spi-16m-wr1200js-layout.dtsi','0xf70000','0xf60000'),
  ('.internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py','16187392','16187391')]:
  path=out/name;before=path.read_text();assert old_value in before;path.write_text(before.replace(old_value,new_value))
  try:load(out)
  except ValueError:pass
  else:raise AssertionError('DTS/image drift accepted: '+name)
  path.write_text(before)
 board=out/'.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/board.mk';board.unlink()
 try:load(out)
 except ValueError:pass
 else:raise AssertionError('Missing required board source accepted')
 shutil.copyfile(root/board.relative_to(out),board)
 mini_profile=out/original['boards'][1]['config'];mold=mini_profile.read_text()
 for name,old_value,new_value in [
  (original['boards'][1]['config'],'CONFIG_PRODUCT=MT7620','CONFIG_PRODUCT=MT7621'),
  ('tools/mt7620/dts/mt7620a-padavan.dtsi','0x50000 0xf70000','0x50000 0xf80000'),
  ('tools/mt7620/image.sh','verify-band-steering-image.py','missing-image-gate.py'),
  ('tools/rt3883/dts/rt3883-rt-n56u.dts','0x50000 0x790000','0x50000 0x7a0000'),
  ('tools/rt3883/image.sh','verify-band-steering-image.py','missing-image-gate.py'),
  ('tools/mt7628/dts/mt7628an-mi-4c.dts','0x160000 0xe50000','0x160000 0xea0000'),
  ('.internal/build-engine/compile/recipient.sh','tools/mt7628/image.sh verify','tools/mt7628/image.sh skip')]:
  path=out/name;before=path.read_text();assert old_value in before;path.write_text(before.replace(old_value,new_value))
  try:load(out)
  except ValueError:pass
  else:raise AssertionError('Ralink board drift accepted: '+name)
  path.write_text(before)
 for name in ('tools/mt7620/stage.py','.internal/firmware/overlay/padavan-4.4/candidates/mi-mini/mimini-repeater-plan.h'):
  path=out/name;before=path.read_bytes();path.unlink()
  try:load(out)
  except ValueError:pass
  else:raise AssertionError('Missing Mi Mini source accepted: '+name)
  path.write_bytes(before)
 catalogue=out/'.internal/firmware/boards/boards.json';cbefore=catalogue.read_text()
 for name,change in (('missing bundle',lambda b:b.pop('bundle')),
                     ('bundle without its config',lambda b:b['bundle']['paths'].remove(b['config'])),
                     ('bundle escaping path',lambda b:b['bundle']['paths'].append('../outside')),
                     ('invalid release tag prefix',lambda b:b['bundle'].update(release_tag_prefix='../build')),
                     ('unknown bundle key',lambda b:b['bundle'].update(release_tag='x'))):
  data=json.loads(cbefore);change(data['boards'][1]);catalogue.write_text(json.dumps(data))
  try:load(out)
  except ValueError:pass
  else:raise AssertionError('Firmware bundle drift accepted: '+name)
 data=json.loads(cbefore);data['boards'][2].update(build_enabled=False,recipe=None);catalogue.write_text(json.dumps(data))
 try:load(out)
 except ValueError:pass
 else:raise AssertionError('Pending board admitted to the firmware bundle')
 catalogue.write_text(cbefore)
 recipe=out/'.github/workflows/router-firmware-bundle.yml';rbefore=recipe.read_text()
 for name,old,new in (
  ('missing recipient matrix job','  recipients:\n','  recipient-matrix:\n'),
  ('bundle not waiting for recipient matrix','needs: [select, wr1200js, recipients]','needs: [select, wr1200js]'),
  ('bundle not waiting for WR1200JS','needs: [select, wr1200js, recipients]','needs: [select, recipients]'),
  ('matrix builds a hard-coded product','      board: ${{ matrix.product }}\n','      board: MI-MINI\n'),
  ('matrix build number not passed',"      firmware_build_number: ${{ fromJSON(needs.select.outputs.numbers)[matrix.id] }}\n",''),
  ('matrix fail-fast was enabled','      fail-fast: false\n','      fail-fast: true\n')):
  assert rbefore.count(old)==1,(name,rbefore.count(old))
  recipe.write_text(rbefore.replace(old,new))
  try:load(out)
  except ValueError:pass
  else:raise AssertionError('Bundle workflow drift accepted: '+name)
 recipe.write_text(rbefore)
 recipient_workflow=out/'.github/workflows/mt7621-recipient-firmware.yml'
 recipient_before=recipient_workflow.read_text()
 assert recipient_before.count('        type: string\n')>=1
 recipient_workflow.write_text(recipient_before.replace(
  '        type: string\n','        type: choice\n',1))
 try:load(out)
 except ValueError as error:assert 'free-form Product ID' in str(error),str(error)
 else:raise AssertionError('Manual recipient dispatch retained a hard-coded choice list')
 recipient_workflow.write_text(recipient_before)
 call_start=recipient_before.index('  workflow_call:')
 call_input=recipient_before[call_start:]
 assert call_input.count('        type: string\n')>=1
 call_input=call_input.replace('        type: string\n','        type: choice\n',1)
 recipient_workflow.write_text(recipient_before[:call_start]+call_input)
 try:load(out)
 except ValueError as error:assert 'reusable workflow must accept' in str(error),str(error)
 else:raise AssertionError('Recipient reusable workflow board input is not a string')
 recipient_workflow.write_text(recipient_before)
 assert select(load(out),'rt-ac1200gu','recipient')==[asus]
 recipe.write_text(rbefore.replace('needs: [select, wr1200js, recipients]', 'needs: [select, wr1200js]'))
 try:load(out)
 except ValueError as error:assert 'must wait for select, WR1200JS and the recipient matrix' in str(error),str(error)
 else:raise AssertionError('Recipient matrix admitted without an aggregate bundle dependency')
 recipe.write_text(rbefore)
 write(original)
 (out/'a.md').write_text('[valid](.internal/firmware/boards/boards.json) [missing](absent.md) [external](https://example.com)')
 assert links(out,['a.md'])==['a.md -> absent.md']
print('PASS board catalogue compatibility, Mi Mini recipe admission/drift/missing workflow and #include files, per-workflow recipe filter, pending/unknown denial, bundle build-number drift, duplicate/path/SoC/schema/missing-source failures and moved-link detection')


# Board-private edits increment only the affected board. Repackaging or
# replacing an expired artifact retains the previous firmware number.
import runpy
from types import SimpleNamespace
selector = runpy.run_path(str(root / 'tools/repository/select-bundle-boards.py'))
select_bundle = selector['select']
recipient_matrix = selector['recipient_matrix']
context = select_bundle.__globals__

expected_matrix = [
    {"id": board["id"], "product": board["product"]}
    for board in original["boards"] if board["recipe"] == "recipient"
]
assert recipient_matrix(original["boards"], [board["id"] for board in original["boards"]]) == expected_matrix
assert recipient_matrix(original["boards"], ["mi-4c", "wr1200js", "mi-mini"]) == [
    {"id": "mi-mini", "product": "MI-MINI"},
    {"id": "mi-4c", "product": "MI-4C"},
]
for invalid_matrix in (["missing-board"], ["mi-mini", "mi-mini"]):
    try:
        recipient_matrix(original["boards"], invalid_matrix)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid recipient matrix selection was accepted")
print(f"PASS registry-generated recipient matrix: {len(expected_matrix)} boards, no hand-maintained product list")
previous = {'boards': {
    board['id']: {'revision': 'previous', 'run_id': 1,
                  'artifact': board['bundle']['artifact'], 'build': '105'}
    for board in original['boards']
}}
for changed, available, force, expected in (
    ('.internal/firmware/boards/profiles/snr-me1.config', True, False, {'snr-me1': '106'}),
    ('docs/SNR-ME1-PORT.md', True, False, {'snr-me1': '105'}),
    ('.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/A3004NS/board.h', True, False, {'a3004ns': '106'}),
    ('tools/prepare-mi-r3gv2.py', True, False, {'mi-r3gv2': '106'}),
    ('.github/workflows/router-firmware-bundle.yml', True, False, {}),
    ('', False, False, {board: '105' for board in previous['boards']}),
    ('', True, True, {board: '105' for board in previous['boards']}),
    ('', True, False, {}),
):
    context['git'] = lambda *args: SimpleNamespace(
        returncode=0, stdout=changed if args[0] == 'diff' else '',
    )
    context['artifact_available'] = lambda *_: available
    result = select_bundle(original['boards'], 'next', previous, force, 'example/repo')
    assert result['numbers'] == expected, result
    assert all(entry['build'] == '105' for entry in result['reuse'].values())
for change_kind in ("description", "hardware", "legacy layout"):
    old = copy.deepcopy(original)
    if change_kind == "description":
        old["boards"][1]["name"] = "Old display name"
    elif change_kind == "hardware":
        old["boards"][1]["hardware"]["firmware_limit"] = "0x10000"
    else:
        # Reconstruct the v1 nested recipient format to prove old bundle manifests
        # can still be compared with v2 canonical records without false rebuilds.
        for record in old["boards"]:
            if record["recipe"] != "recipient":
                continue
            hardware = record.pop("hardware")
            recipe = {}
            for key in ("product", "title", "linux", "macro", "profiles",
                        "profile_configs", "firmware", "kernel", "excluded", "stage"):
                if key in record:
                    recipe[key] = record.pop(key)
            recipe["soc"] = record.pop("platform")
            recipe.update(hardware)
            record["recipient"] = recipe

    def catalog_git(*args):
        if args[0] == "show":
            return SimpleNamespace(returncode=0, stdout=json.dumps(old))
        return SimpleNamespace(returncode=0, stdout=".internal/firmware/boards/boards.json" if args[0] == "diff" else "")

    context["git"] = catalog_git
    context["artifact_available"] = lambda *_: True
    result = select_bundle(original["boards"], "next", previous, False, "example/repo")
    expected = ({"mi-mini": "106"} if change_kind == "hardware" else
                {"archer-c20-v4": "106"} if change_kind == "legacy layout" else {})
    assert result["numbers"] == expected, (change_kind, result)
migration_file, expected_blobs = next(iter(context["CATALOG_MIGRATION_BLOBS"].items()))
for head_blob, expected in ((expected_blobs[1], False), ("different", True)):
    def migration_git(*args):
        if args[0] == "rev-parse":
            return SimpleNamespace(returncode=0, stdout=f"{expected_blobs[0]}\n{head_blob}\n")
        return SimpleNamespace(returncode=0, stdout=migration_file if args[0] == "diff" else "")
    context["git"] = migration_git
    result = select_bundle(original["boards"], "next", previous, False, "example/repo")
    assert bool(result["numbers"]) == expected, result
# The canonical adapter migration changes no recipient recipe/build inputs.
canonical_migration = context["CANONICAL_CATALOG_MIGRATION_BLOBS"]
canonical_path, canonical_pair = next(iter(canonical_migration.items()))
context["git"] = lambda *args: SimpleNamespace(
    returncode=0,
    stdout=f"{canonical_pair[0]}\n{canonical_pair[1]}\n" if args[0] == "rev-parse" else "",
)
assert context["catalog_migration_only"]("previous", "head", canonical_path)
context["git"] = lambda *args: SimpleNamespace(
    returncode=0,
    stdout=f"{canonical_pair[0]}\ndifferent\n" if args[0] == "rev-parse" else "",
)
assert not context["catalog_migration_only"]("previous", "head", canonical_path)

print('PASS independent board numbering and stable numbers for unchanged firmware')

for dependency_input in (
    'tools/prepare-miniupnpd.py',
    'tools/prepare-inadyn.py',
    'tools/prepare-security-sources.py',
):
    context['git'] = lambda *args: SimpleNamespace(
        returncode=0, stdout=dependency_input if args[0] == 'diff' else '',
    )
    result = select_bundle(original['boards'], 'next', previous, False, 'example/repo')
    assert set(result['rebuild']) == set(previous['boards']), (dependency_input, result)
    assert not result['reuse'], (dependency_input, result)
print('PASS shared dependency preparation changes rebuild all bundled boards')

# Deleted GitHub Release pages must not make previously used Git tags available
# for reuse. The owner deliberately retains those tags as historical records.
release_numbers = selector['release_numbers']
selector_subprocess = release_numbers.__globals__['subprocess']
original_run = selector_subprocess.run
calls = []

def fake_gh_run(args, capture_output, text):
    calls.append(args[3])
    if '/releases?' in args[3]:
        return SimpleNamespace(returncode=0, stdout='rt-ac1200gu-classic-build101\n', stderr='')
    if '/git/matching-refs/tags/' in args[3]:
        return SimpleNamespace(returncode=0, stdout='refs/tags/rt-ac1200gu-classic-build102\n', stderr='')
    raise AssertionError('Unexpected GitHub API request: ' + args[3])

try:
    selector_subprocess.run = fake_gh_run
    all_tags = release_numbers('example/repo')
finally:
    selector_subprocess.run = original_run
assert all_tags == ['rt-ac1200gu-classic-build101', 'rt-ac1200gu-classic-build102']
assert selector['next_build']('rt-ac1200gu-classic-build', all_tags, None, 100) == '103'

# Read each board's numbering baseline from the catalog.
untagged = select_bundle(original['boards'], 'next', None, True, None)
for board_id in ('mi-4', 'rt-ac1200gu', 'snr-me1'):
    assert untagged['numbers'][board_id] == '101', untagged
assert untagged['numbers']['wr1200js'] == '1', untagged

# Updating a published release rebuilds the board under its tagged number.
context['git'] = lambda *args: SimpleNamespace(returncode=0, stdout='')
context['artifact_available'] = lambda *_: True
tags = ['wr1200js-classic-build39', 'wr1200js-classic-build55', 'mi-mini-r1cm-build100', 'snr-me1-classic-build102']
fresh = select_bundle(original['boards'], 'next', None, True, 'example/repo', tags, ['wr1200js', 'mi-mini'])
assert {b: fresh['numbers'][b] for b in ('wr1200js', 'mi-mini', 'snr-me1')} == {
    'wr1200js': '55', 'mi-mini': '100', 'snr-me1': '103'}, fresh
kept = select_bundle(original['boards'], 'next', previous, False, 'example/repo', tags, ['wr1200js'])
assert kept['rebuild'] == ['wr1200js'] and kept['numbers'] == {'wr1200js': '55'}, kept
for bad in ('no-such-board', 'a3004ns'):
    try:
        select_bundle(original['boards'], 'next', previous, False, 'example/repo', tags, [bad])
    except SystemExit as error:
        assert bad in str(error)
    else:
        raise AssertionError('Kept a number that was never tagged: ' + bad)
print('PASS a published release keeps its number when its board is updated')
print('PASS deleted Releases retain monotonically increasing firmware build numbers through Git tags')

# Every locked source needs an explicit license-review disposition. An SPDX
# expression is required only when the project-level license has been identified.
from audit import license_inventory_errors
with tempfile.TemporaryDirectory(prefix='dependency-license-audit-') as d:
    fixture = Path(d)
    lock_dir = fixture/'.internal/firmware/dependencies'
    lock_dir.mkdir(parents=True)
    lock_path = lock_dir/'sources.lock.json'
    valid_source = {
        'id': 'example',
        'license_inventory_status': 'archive-license-files-retained; reviewed',
        'archive_license_files': ['example/COPYING'],
        'license_review': {
            'status': 'identified',
            'spdx_expression': 'MIT',
            'scope_note': 'Main source license identified from its retained notice.',
            'reviewed_on': '2026-12-29',
            'evidence': ['archive:example/COPYING', 'url:https://example.org/LICENSE'],
        },
    }
    def write_license_fixture(sources):
        lock_path.write_text(json.dumps({'sources': sources}), encoding='utf-8')
        return license_inventory_errors(fixture)
    assert write_license_fixture([copy.deepcopy(valid_source)]) == []
    bad = copy.deepcopy(valid_source)
    bad.pop('license_inventory_status')
    assert any('no license_inventory_status' in e for e in write_license_fixture([bad]))
    bad = copy.deepcopy(valid_source)
    bad.pop('license_review')
    assert any('no structured license_review' in e for e in write_license_fixture([bad]))
    bad = copy.deepcopy(valid_source)
    bad['license_review']['status'] = 'complete'
    assert any('Unsupported dependency license review status' in e for e in write_license_fixture([bad]))
    bad = copy.deepcopy(valid_source)
    bad['license_review'].pop('spdx_expression')
    assert any('needs an SPDX expression' in e for e in write_license_fixture([bad]))
    bad = copy.deepcopy(valid_source)
    bad['license_review']['evidence'] = []
    assert any('no license evidence' in e for e in write_license_fixture([bad]))
    bad = copy.deepcopy(valid_source)
    bad['license_review']['evidence'] = ['archive:missing/COPYING']
    assert any('not registered in archive_license_files' in e for e in write_license_fixture([bad]))
    bad = copy.deepcopy(valid_source)
    bad['license_review']['status'] = 'pending'
    bad['license_review'].pop('spdx_expression')
    bad['license_review']['evidence'] = []
    assert write_license_fixture([bad]) == []
    bad = copy.deepcopy(valid_source)
    bad['license_review']['status'] = 'pending'
    assert any('must not claim an SPDX expression' in e for e in write_license_fixture([bad]))
    assert any('Duplicate dependency source ID' in e for e in write_license_fixture([
        copy.deepcopy(valid_source), copy.deepcopy(valid_source)
    ]))
print('PASS dependency license inventory schema, evidence, pending/excluded handling and missing-status regression checks')


# The active SSP toolchain is an asset set, not just its installed compiler.
# Keep build-source and package-source release assets represented in the lock,
# and do not collapse kernel/userspace or restricted radio donors into one SPDX.
from collections import Counter
license_lock = json.loads((root/'.internal/firmware/dependencies/sources.lock.json').read_text())
license_by_id = {item['id']: item for item in license_lock['sources']}
assert len(license_lock['sources']) == 40
assert Counter(item['license_review']['status'] for item in license_lock['sources']) == {
    'identified': 22, 'partial': 14, 'pending': 1, 'excluded': 3,
}
for source_id in (
    'padavan-kernel-userspace-base',
    'mipsel-linux-uclibc-ssp-toolchain',
    'mipsel-linux-uclibc-ssp-build-sources',
    'mipsel-linux-uclibc-ssp-package-sources',
):
    record = license_by_id[source_id]
    assert record['license_review']['status'] == 'partial'
    assert record['license_review'].get('spdx_expression') is None
    assert record['license_review']['evidence']
retired_toolchain_ids = {
    'mipsel-linux-uclibc-toolchain',
    'mipsel-linux-uclibc-control-toolchain',
    'wr1200js-source-candidate-toolchain',
}
assert not (set(license_by_id) & retired_toolchain_ids), "Retired toolchains must not return to the active source lock"
for source_id in (
    'nilabsent-package-and-mt7620-radio-donor',
    'mt7628-vendor-radio-donor',
    'vlmcsd-svn1113-build-archive',
):
    record = license_by_id[source_id]
    assert record['license_review']['status'] == 'excluded'
    assert record['license_review'].get('spdx_expression') is None
for source_id, digest, size in (
    ('mipsel-linux-uclibc-ssp-build-sources',
     'aa61d9249855ac10359fde16714ffa5019b26905bc88f1590c9963e8f4f94c7d', 110257280),
    ('mipsel-linux-uclibc-ssp-package-sources',
     'e5ae36a80ba83f4ad36bbbf5e6dde1c1067ea257658f7da4c6c58f2f2324b027', 135189936),
):
    record = license_by_id[source_id]
    assert record['sha256'] == digest and record['size_bytes'] == size
    assert record['owned_copy'] and record['owned_asset_api']
    assert record['license_review']['status'] == 'partial'
print('PASS deep dependency license scope: current SSP asset set pinned, kernel/userspace baseline scoped, retired/restricted sources excluded without SPDX claims')
