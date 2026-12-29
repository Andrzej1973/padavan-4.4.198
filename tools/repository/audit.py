#!/usr/bin/env python3
"""Read-only architecture inventory and scoped path/profile validation (stdlib)."""
import argparse,collections,hashlib,json,re,subprocess,sys
import tarfile
from pathlib import Path
from board_catalog import load
ROOT=Path(__file__).resolve().parents[2]
NAVIGATION_DOCS = ['README.md', 'docs/README.md', 'docs/LOCAL-NIM-HELPER-NOTES.md',
                   '.internal/firmware/boards/profiles/README.md']
DOCS=['REPOSITORY-ARCHITECTURE.md','REPOSITORY-STRUCTURE.md','PADAVAN-NG-TRANSFORMATION-PLAN.md','REPOSITORY-MIGRATION-REPORT.md','BUILD-SYSTEM.md','BOARD-PROFILE-ARCHITECTURE.md']
GROUPS={'.internal/firmware/overlay':'Active overlay, package ports, isolated candidates; application is explicit','.internal/firmware/boards/profiles':'Requested board profiles; admission only through .internal/firmware/boards/boards.json','.internal/firmware/dependencies/manifests':'Owned dependency manifests','.internal/firmware/reference':'Donor snapshots, never auto-selected as board targets','docs':'Contracts, evidence, historical records and navigation','tools':'Source transformations, checks and stable entry points','.internal/firmware/dependencies/sources':'Preserved archives governed by .internal/firmware/dependencies/sources.lock.json','.internal/firmware/toolchains':'Compiler source recipe profiles, no generated compiler trees','.internal/firmware/third_party':'Vendored components with their upstream notices','.github/workflows':'Build, diagnostics and publication recipes'}

def run(*args):return subprocess.check_output(args,cwd=ROOT,text=True).strip()
def links(root,docs):
 errors=[]
 for doc in docs:
  p=root/doc
  if not p.is_file():errors.append('Missing documentation: '+doc);continue
  for target in re.findall(r'\]\(([^\s)]+)(?:\s+"[^"]*")?\)',p.read_text()):
   if re.match(r'^[a-zA-Z][\w+.-]*:',target) or target.startswith('#'):continue
   target=target.split('#',1)[0]
   if target and not (p.parent/target).exists():errors.append(doc+' -> '+target)
 return errors

def navigation_errors():
 return links(ROOT, NAVIGATION_DOCS + ['docs/'+name for name in DOCS])

def inventory():
 tracked=run('git','ls-files','-z').split('\0');tracked=[x for x in tracked if x]
 untracked=run('git','ls-files','--others','--exclude-standard','-z').split('\0');untracked=[x for x in untracked if x]
 existing=[n for n in sorted(set(tracked+untracked)) if (ROOT/n).is_file() and not (ROOT/n).is_symlink()]
 hashes=collections.defaultdict(list);mentions={};sizes=collections.Counter();counts=collections.Counter()
 for n in existing:
  p=ROOT/n;size=p.stat().st_size;group=n.split('/')[0];sizes[group]+=size;counts[group]+=1
  b=p.read_bytes();hashes[hashlib.sha256(b).hexdigest()].append(n)
  if b'\0' not in b:
   text=b.decode('utf-8',errors='replace');rows=[i+1 for i,l in enumerate(text.splitlines()) if 'nilabsent' in l.lower()]
   if rows:mentions[n]=rows
 duplicates=[{'sha256':h,'paths':paths} for h,paths in hashes.items() if len(paths)>1]
 return {'head':run('git','rev-parse','HEAD'),'branch':run('git','branch','--show-current'),'tracked_files':len(tracked),'untracked_files':untracked,'directories':{g:{'purpose':v,'files':counts[g],'bytes':sizes[g]} for g,v in GROUPS.items()},'nilabsent_mentions':mentions,'duplicate_groups':duplicates,'scratch_policy':'No files deleted/moved based on duplicate/untracked status; historical/reference ownership preserved','path_dependency_counts':{prefix:sum((ROOT/n).read_bytes().count(prefix.encode()) for n in existing if (ROOT/n).stat().st_size<2000000 and not n.startswith(('.internal/firmware/dependencies/sources/','.internal/firmware/reference/','.internal/firmware/overlay/'))) for prefix in ['.internal/firmware/boards/profiles/','.internal/firmware/overlay/padavan-4.4/','.internal/firmware/reference/boards/','tools/board-catalog.py']}}

def source_archive_errors():
    """Check all tracked source archives against the canonical source lock."""
    prefix = ".internal/firmware/dependencies/sources/archives/"
    tracked = set(run("git", "ls-files", "-z", "--", prefix).rstrip("\0").split("\0")) - {""}
    registry = json.loads((ROOT / ".internal/firmware/dependencies/sources.lock.json").read_text())["sources"]
    by_path = collections.defaultdict(list)
    for record in registry:
        for path in {record.get("repository_archive"), record.get("owned_copy")} - {None}:
            if path.startswith(prefix):
                by_path[path].append(record)
    errors = [f"Locked source archive is not tracked: {name}" for name in sorted(by_path.keys() - tracked)]
    for name in sorted(tracked):
        records = by_path[name]
        if len(records) != 1:
            errors.append(f"Expected one source lock record for {name}, found {len(records)}")
            continue
        try:
            with (ROOT / name).open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        except OSError as error:
            errors.append(f"Cannot read source archive {name}: {error.strerror}")
            continue
        if digest != records[0].get("sha256"):
            errors.append(f"Source archive SHA-256 mismatch: {name}")
            continue
        license_files = records[0].get("archive_license_files", [])
        if license_files:
            try:
                with tarfile.open(ROOT / name) as archive:
                    for license_name in license_files:
                        member = archive.getmember(license_name)
                        if not member.isfile() or member.size == 0:
                            errors.append(f"Invalid archive license file {name}: {license_name}")
            except (tarfile.TarError, KeyError, OSError) as error:
                errors.append(f"Cannot inspect archive license files {name}: {error}")
    return errors


def license_inventory_errors(root=ROOT):
    """Require every locked source to state its license-review scope and evidence."""
    lock_path = root / ".internal/firmware/dependencies/sources.lock.json"
    try:
        sources = json.loads(lock_path.read_text(encoding="utf-8"))["sources"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        return ["Cannot read dependency license inventory: " + str(error)]
    errors = []
    allowed = {"identified", "partial", "pending", "excluded"}
    seen = set()
    for source in sources:
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id:
            errors.append("Dependency license inventory has a source without an ID")
            continue
        if source_id in seen:
            errors.append("Duplicate dependency source ID in license inventory: " + source_id)
        seen.add(source_id)
        legacy_status = source.get("license_inventory_status")
        if not isinstance(legacy_status, str) or not legacy_status.strip():
            errors.append("Dependency has no license_inventory_status: " + source_id)
        review = source.get("license_review")
        if not isinstance(review, dict):
            errors.append("Dependency has no structured license_review: " + source_id)
            continue
        status = review.get("status")
        if status not in allowed:
            errors.append("Unsupported dependency license review status for " + source_id + ": " + str(status))
            continue
        note = review.get("scope_note")
        if not isinstance(note, str) or not note.strip():
            errors.append("Dependency license review needs a scope_note: " + source_id)
        expression = review.get("spdx_expression")
        if expression is not None and (not isinstance(expression, str) or not expression.strip()):
            errors.append("Invalid SPDX expression for dependency: " + source_id)
        evidence = review.get("evidence", [])
        if not isinstance(evidence, list) or any(not isinstance(item, str) or not item.strip() for item in evidence):
            errors.append("Invalid license evidence list for dependency: " + source_id)
            continue
        if status in {"identified", "partial"} and not evidence:
            errors.append("Reviewed dependency has no license evidence: " + source_id)
        if status == "identified" and not expression:
            errors.append("Identified dependency needs an SPDX expression: " + source_id)
        if status in {"pending", "excluded"} and expression:
            errors.append("Unreviewed/excluded dependency must not claim an SPDX expression: " + source_id)
        archive_files = set(source.get("archive_license_files", []))
        for item in evidence:
            if item.startswith("archive:") and item[8:] not in archive_files:
                errors.append("License evidence is not registered in archive_license_files for " + source_id + ": " + item)
            elif item.startswith("url:") and not item[4:].startswith("https://"):
                errors.append("License evidence URL must use HTTPS for " + source_id + ": " + item)
            elif item.startswith("local:"):
                local_path = root / item[6:]
                if not local_path.is_file():
                    errors.append("Missing local license evidence for " + source_id + ": " + item[6:])
            elif not item.startswith(("archive:", "url:", "local:")):
                errors.append("Unknown license evidence kind for " + source_id + ": " + item)
    return errors


def validate():
 errors=[]
 try:boards=load(ROOT)
 except (ValueError,KeyError) as e:errors.append(str(e));boards=[]
 for group in GROUPS:
  if not (ROOT/group).is_dir():errors.append('Missing operational directory '+group)
 errors+=navigation_errors()
 errors+=source_archive_errors()
 errors+=license_inventory_errors(ROOT)
 registry=json.loads((ROOT/'.internal/firmware/dependencies/sources.lock.json').read_text())['sources']
 for item in json.loads((ROOT/'.internal/firmware/dependencies/manifests/owned-build-dependencies.json').read_text()):
  path=ROOT/'.internal/firmware/dependencies/sources/archives'/item['filename']
  relative=path.relative_to(ROOT).as_posix()
  entries=[source for source in registry if source.get('repository_archive')==relative]
  if len(entries)!=1 or entries[0].get('sha256')!=item['sha256']:
   errors.append('Owned input source registry mismatch '+relative)
  if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
   errors.append('Owned input hash mismatch '+relative)
   continue
  if len(entries)!=1:
   continue
  licenses=entries[0].get('archive_license_files', [])
  if not licenses:
   errors.append('Owned input has no registered license files '+relative)
   continue
  try:
   with tarfile.open(path) as archive:
    for name in licenses:
     member=archive.getmember(name)
     if not member.isfile() or member.size==0:
      errors.append('Invalid archive license file '+relative+': '+name)
  except (tarfile.TarError, KeyError, OSError) as error:
   errors.append('Cannot inspect archive license files '+relative+': '+str(error))
 nested=json.loads((ROOT/'.internal/firmware/dependencies/manifests/wr1200js-nested-source-archives.json').read_text())
 for item in nested:
  relative=item.get('repository_archive')
  if not relative:
   errors.append('Nested input has no repository archive path '+item['filename']);continue
  path=ROOT/relative
  entries=[source for source in registry if source.get('repository_archive')==relative]
  if len(entries)!=1 or entries[0].get('sha256')!=item['sha256']:
   errors.append('Nested input source registry mismatch '+relative)
  if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
   errors.append('Nested input hash mismatch '+relative);continue
  if len(entries)!=1:continue
  licenses=item.get('archive_license_files',[])
  if not licenses and item.get('license_inventory_status')!='not-inventoried-at-owner-direction':
   errors.append('Nested input license inventory missing '+relative);continue
  try:
   with tarfile.open(path) as archive:
    for name in licenses:
     member=archive.getmember(name)
     if not member.isfile() or member.size==0:
      errors.append('Invalid nested archive license file '+relative+': '+name)
  except (tarfile.TarError,KeyError,OSError) as error:
   errors.append('Cannot inspect nested archive '+relative+': '+str(error))
 kernel=ROOT/'.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config'
 dts={'board_dts':'.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/wr1200js.dts','layout':'.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/mt7621-spi-16m-wr1200js-layout.dtsi','status':'Exact existing DTS/model/include and SPI16M partitions checked; includes from pinned kernel and compiled DTB still require assembled-source/image validation'}
 return {'errors':errors,'boards':boards,'dts_review':dts,'scope':'local source/profile/required-path/doc-link/archive checks; no full firmware/runtime verification','passed':not errors}

if __name__ == '__main__':
 parser = argparse.ArgumentParser()
 mode = parser.add_mutually_exclusive_group()
 mode.add_argument('--inventory', action='store_true')
 mode.add_argument('--navigation', action='store_true')
 mode.add_argument('--source-archives', action='store_true')
 mode.add_argument('--licenses', action='store_true')
 parser.add_argument('--report', type=Path)
 args = parser.parse_args()
 if args.inventory:
  name, report = 'inventory', inventory()
 elif args.navigation:
  errors = navigation_errors()
  name, report = 'navigation', {'passed': not errors, 'errors': errors}
 elif args.source_archives:
  errors = source_archive_errors()
  name, report = 'source-archives', {'passed': not errors, 'errors': errors}
 elif args.licenses:
  errors = license_inventory_errors()
  name, report = 'licenses', {'passed': not errors, 'errors': errors}
 else:
  name, report = 'validate', validate()
 if args.report:
  args.report.parent.mkdir(parents=True, exist_ok=True)
  args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False)+chr(10))
 print(json.dumps({'mode': name, 'passed': report.get('passed'),
                   'errors': report.get('errors', []),
                   'report': str(args.report) if args.report else None},
                  ensure_ascii=False))
 if report.get('passed') is False:
  sys.exit(1)
