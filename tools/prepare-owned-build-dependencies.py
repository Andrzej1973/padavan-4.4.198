#!/usr/bin/env python3
"""Seed exact verified archives before legacy make downloads; no source patching."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path

def valid(path,digest):
 if not path.is_file() or path.is_symlink():return False
 return hashlib.sha256(path.read_bytes()).hexdigest()==digest

def seed(root,cache,entries,fetch,bundle=None):
 cache.mkdir(parents=True,exist_ok=True)
 for entry in entries:
  directory=root/entry['directory'];name=entry['filename'];digest=entry['sha256']
  if not directory.is_dir():raise ValueError('Required dependency directory absent: '+str(directory))
  archive=cache/(digest+'-'+name);partial=archive.with_name(archive.name+'.part')
  bundled=bundle/name if bundle is not None else None
  if bundled is not None and not valid(bundled,digest):
   raise ValueError('Bundled dependency SHA256 mismatch or missing: '+name)
  try:
   if not valid(archive,digest):
    if bundled is not None:
     shutil.copyfile(bundled,partial)
    else:
     fetch(entry['url'],partial)
    if not valid(partial,digest):raise ValueError('Dependency SHA256 mismatch: '+name)
    partial.replace(archive)
   target=directory/name
   if target.is_symlink():raise ValueError('Refuse archive symlink: '+str(target))
   shutil.copyfile(archive,target)
   if not valid(target,digest):raise ValueError('Installed archive SHA mismatch')
  finally:
   if partial.exists():partial.unlink()
  print('Verified owned source:',name,digest)

# Package directories that the recipe creates only for a selected service.
OPTIONAL={'trunk/user/stubby':'STUBBY','trunk/libs/libyaml':'STUBBY',
          'trunk/user/privoxy':'PRIVOXY','trunk/libs/libpcre2':'PRIVOXY'}

def requested(entries,config):
 selected=set(config.splitlines())
 return [entry for entry in entries if entry['directory'] not in OPTIONAL
         or 'CONFIG_FIRMWARE_INCLUDE_'+OPTIONAL[entry['directory']]+'=y' in selected]

def download(url,path):
 subprocess.run(['curl','--silent','--show-error','--fail','--location','--retry','3','--retry-all-errors','--connect-timeout','20','--max-time','180','-H','Accept: application/octet-stream','--output',str(path),url],check=True)
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('sdk',type=Path,help='assembled SDK root')
 parser.add_argument('cache',type=Path,help='verified archive cache directory')
 parser.add_argument('--wr1200js-nested-bundle',type=Path,
                     help='local directory with the archives pinned in .internal/firmware/dependencies/manifests/wr1200js-nested-source-archives.json')
 parser.add_argument('--without-usbip',action='store_true',
                     help='omit libudev when the prepared project config disables USB/IP')
 args=parser.parse_args()
 if args.without_usbip:
  if args.wr1200js_nested_bundle is None:parser.error('--without-usbip requires --wr1200js-nested-bundle')
  config=(args.sdk/'trunk/.config').read_text().splitlines()
  selector=[line for line in config if line.startswith('CONFIG_FIRMWARE_INCLUDE_USBIP=')]
  if selector!=['CONFIG_FIRMWARE_INCLUDE_USBIP=n']:
   parser.error('--without-usbip requires exactly one CONFIG_FIRMWARE_INCLUDE_USBIP=n assignment')
 repository=Path(__file__).resolve().parent.parent
 profile=(repository/'.internal/firmware/boards/profiles/wr1200js.config').read_text(encoding='utf-8')
 entries=requested(json.loads((repository/'.internal/firmware/dependencies/manifests/owned-build-dependencies.json').read_text()),profile)
 seed(args.sdk,args.cache,entries,download,repository/'.internal/firmware/dependencies/sources/archives')
 if args.wr1200js_nested_bundle is not None:
  entries=json.loads((repository/'.internal/firmware/dependencies/manifests/wr1200js-nested-source-archives.json').read_text())
  if args.without_usbip:
   entries=[entry for entry in entries if entry['directory']!='trunk/libs/libudev']
  entries=requested(entries,profile)
  seed(args.sdk,args.cache,entries,download,args.wr1200js_nested_bundle)
