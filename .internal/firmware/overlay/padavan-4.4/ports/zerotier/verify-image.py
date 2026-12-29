#!/usr/bin/env python3
"""Verify ZeroTier target binary, loader and recursive ROMFS dependencies."""
import argparse, hashlib, json, re, subprocess, os, struct
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('source',type=Path)
p.add_argument('--output',type=Path,default=Path('zerotier-image-checks.json'))
a=p.parse_args()
romfs=(a.source/'trunk/romfs').resolve()
checks={}
errors=[]
visited={}
def target(path):
    path=Path(path)
    for _ in range(24):
        try:
            path.relative_to(romfs)
        except ValueError:
            raise ValueError('Path escapes ROMFS: '+str(path))
        if not path.is_symlink():
            if not path.is_file(): raise ValueError('Missing image file: '+str(path))
            return path
        link=Path(os.readlink(path))
        path=(romfs/str(link).lstrip('/')) if link.is_absolute() else path.parent/link
        path=Path(os.path.abspath(path))
    raise ValueError('Symlink loop in ROMFS')
def inspect(path):
    path=target(path)
    name=str(path.relative_to(romfs))
    if name in visited: return
    header=subprocess.check_output(['readelf','-h',str(path)],text=True)
    if not ('ELF32' in header and 'little endian' in header and re.search(r'Machine:.*MIPS',header)):
        raise ValueError('Non-target ELF: '+name)
    dynamic=subprocess.check_output(['readelf','-d',str(path)],text=True)
    dependencies=re.findall(r'\(NEEDED\).*\[([^\]]+)\]',dynamic)
    visited[name]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'needed':dependencies}
    for library in dependencies:
        choices=[romfs/'lib'/library,romfs/'usr/lib'/library]
        candidate=next((x for x in choices if x.exists() or x.is_symlink()),None)
        if candidate is None: raise ValueError('Unresolved '+library+' required by '+name)
        inspect(candidate)
def executable_digest(path):
    data=path.read_bytes()
    if data[:6]!=b'\x7fELF\x01\x01': raise ValueError('Expected little-endian ELF32')
    phoff=struct.unpack_from('<I',data,28)[0]
    size,count=struct.unpack_from('<HH',data,42)
    segments=[]
    for index in range(count):
        kind,offset,vaddr,paddr,filesz,memsz,flags,align=struct.unpack_from('<IIIIIIII',data,phoff+index*size)
        if kind==1 and flags&1:
            start=max(offset,phoff+size*count) if offset==0 else offset
            if offset+filesz>len(data): raise ValueError('Truncated executable load segment')
            segments.append(hashlib.sha256(data[start:offset+filesz]).hexdigest())
    if not segments: raise ValueError('No executable load segment')
    return segments
try:
    source=a.source/'trunk/user/zerotier/ZeroTierOne-1.16.2'
    if (source/'.git').is_dir():
        revision=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
    else:
        revision=(source/'.padavan-source-commit').read_text(encoding='ascii').strip()
    if revision!='fe29cd88886e4f58547ba7f740b2d73eb49ab222': raise ValueError('Wrong ZeroTier source revision')
    version=(source/'version.h').read_text()
    for suffix,value in [('MAJOR',1),('MINOR',16),('REVISION',2)]:
        if not re.search(r'^#define ZEROTIER_ONE_VERSION_'+suffix+r'\s+'+str(value)+r'\s*$',version,re.M):
            raise ValueError('Unexpected source version')
    binary=romfs/'usr/bin/zerotier-one'
    inspect(binary)
    if executable_digest(source/'zerotier-one')!=executable_digest(target(binary)):
        raise ValueError('ROMFS executable differs from source-built ZeroTier code')
    checks['source_revision_version_and_image_code']=True
    program_headers=subprocess.check_output(['readelf','-l',str(binary)],text=True)
    interpreter=re.search(r'Requesting program interpreter:\s*([^\]]+)\]',program_headers)
    if not interpreter: raise ValueError('No target ELF interpreter')
    inspect(romfs/interpreter.group(1).strip().lstrip('/'))
    for name in ['zerotier-cli','zerotier-idtool']:
        if target(romfs/'usr/bin'/name)!=target(binary): raise ValueError('Broken '+name+' symlink')
    checks['target_binary_and_dependency_closure']=True
    if not (romfs/'usr/bin/zerotier.sh').is_file(): raise ValueError('Missing lifecycle helper')
    checks['lifecycle_helper']=True
    for name in ['zerotier.sh','zerotier-monitor.sh','zerotier-policy.sh']:
        image_helper=romfs/'usr/bin'/name
        source_helper=a.source/'trunk/user/zerotier'/name
        if image_helper.read_bytes()!=source_helper.read_bytes():
            raise ValueError('Missing or altered lifecycle asset: '+name)
        subprocess.run(['sh','-n',str(image_helper)],check=True)
    checks['lifecycle_monitor_and_policy_assets']=True
    page=(romfs/'www/n56u_ribbon_fixed/Advanced_zerotier.asp')
    if not page.exists(): page=romfs/'www/Advanced_zerotier.asp'
    web=page.read_text(encoding='utf-8')
    for control in ['zerotier_router_access','zerotier_lan_access','leaveManagedNetwork','zerotier_cached_status',
                    'wrZerotierRefresh','zerotier_state_info','zt_advanced','zerotier_advanced_toggle']:
        if control not in web: raise ValueError('Missing ZeroTier WebUI control: '+control)
    httpd=target(romfs/'usr/sbin/httpd')
    httpd_image=httpd.read_bytes()
    for handler in (b'zerotier_cached_status',b'zerotier_state'):
        if handler not in httpd_image:
            raise ValueError('Missing HTTP handler: '+handler.decode())
    checks['web_controls_and_cached_status_handler']=True
    defaults=(a.source/'trunk/user/shared/defaults.c').read_text(encoding='utf-8')
    for key in ['zerotier_enable','zerotier_router_access','zerotier_lan_access']:
        if not re.search(r'\{\s*"'+key+r'"\s*,\s*"0"\s*\}',defaults):
            raise ValueError('Expected disabled factory default: '+key)
    rc=target(romfs/'sbin/rc').read_bytes()
    for chain in [b'ZTWR_INPUT',b'ZTWR_FORWARD']:
        if chain not in rc: raise ValueError('Missing base firewall overlay guard: '+chain.decode())
    checks['factory_defaults_and_compiled_firewall_guards']=True
    storage=romfs/'sbin/mtd_storage.sh'
    storage_source=a.source/'trunk/user/scripts/mtd_storage.sh'
    if storage.read_bytes()!=storage_source.read_bytes():
        raise ValueError('Missing or altered storage helper')
    subprocess.run(['sh','-n',str(storage)],check=True)
    storage_text=storage.read_text(encoding='utf-8')
    for item in ['storage-transaction.lock','zerotier-one/peers.d','${hsh}.new']:
        if item not in storage_text: raise ValueError('Missing persistence protection: '+item)
    flock_path=next((x for x in [romfs/'usr/bin/flock',romfs/'bin/flock'] if x.exists() or x.is_symlink()),None)
    if flock_path is None: raise ValueError('Missing target flock applet')
    target(flock_path)
    if b'flock' not in target(romfs/'bin/busybox').read_bytes():
        raise ValueError('BusyBox lacks flock applet')
    lifecycle=(romfs/'usr/bin/zerotier.sh').read_text(encoding='utf-8')
    if 'persist_state_if_changed' not in lifecycle:
        raise ValueError('Missing ZeroTier persistent-change handler')
    checks['storage_assets_and_persistence_protections']=True
    for marker in ('state_listing=$(for state_file',
                   'md5sum "$state_file" || exit 1',
                   'state_listing=$(printf \'%s\' "$state_listing" | sort) || return 1',
                   'state_digest=$(printf \'%s\' "$state_listing" | md5sum) || return 1',
                   'state_after=$(persistent_state_hash); then',
                   'zerotier-storage-pending || return 1',
                   'state_before=$(persistent_state_hash) || { logger'):
        if marker not in lifecycle:
            raise ValueError('Missing ZeroTier persistent-hash failure guard: '+marker)
    checks['persistent_hash_failure_guard']=True
except (ValueError,OSError,subprocess.CalledProcessError) as error:
    errors.append(str(error))
result={'package':'zerotier','candidate_version':'1.16.2','checks':checks,'elf_files':visited,'errors':errors,'runtime_verified':False}
a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
raise SystemExit(1 if errors else 0)
