#!/usr/bin/env python3
import importlib.util,tempfile,hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('owned',Path(__file__).with_name('prepare-owned-build-dependencies.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
for mode in ['download','cached','corrupt','bad_hash','network']:
 with tempfile.TemporaryDirectory(prefix='wr-owned-deps-') as d:
  root=Path(d);directory=root/'trunk/libs/test';directory.mkdir(parents=True);cache=root/'cache';cache.mkdir();digest=hashlib.sha256(b'valid').hexdigest();name='test.tar.gz';archive=cache/(digest+'-'+name)
  if mode in ['cached','corrupt']:archive.write_bytes(b'valid' if mode=='cached' else b'corrupt')
  calls=[]
  def fetch(url,path):
   calls.append(url);path.write_bytes(b'bad' if mode=='bad_hash' else b'valid')
   if mode=='network':raise OSError('injected download failure')
  try:m.seed(root,cache,[{'directory':'trunk/libs/test','filename':name,'sha256':digest,'url':'owned'}],fetch)
  except (ValueError,OSError):assert mode in ['bad_hash','network']
  else:assert mode not in ['bad_hash','network'] and (directory/name).read_bytes()==b'valid'
  assert len(calls)==(0 if mode=='cached' else 1)
  assert not list(cache.glob('*.part'))
print('PASS owned dependency download/cache/corruption/hash/network refusal and partial cleanup')

with tempfile.TemporaryDirectory(prefix='wr-bundled-deps-') as d:
 root=Path(d);directory=root/'trunk/libs/test';directory.mkdir(parents=True);bundle=root/'bundle';bundle.mkdir();cache=root/'cache'
 digest=hashlib.sha256(b'valid').hexdigest();name='test.tar.gz';entries=[{'directory':'trunk/libs/test','filename':name,'sha256':digest,'url':'must-not-fetch'}]
 def forbidden(url,path):raise AssertionError('Network attempted for repository inputs')
 (bundle/name).write_bytes(b'valid');m.seed(root,cache,entries,forbidden,bundle)
 assert (directory/name).read_bytes()==b'valid'
 for invalid in ['missing','corrupt']:
  assert m.valid(cache/(digest+'-'+name),digest)
  if invalid=='missing':(bundle/name).unlink()
  else:(bundle/name).write_bytes(b'corrupt')
  try:m.seed(root,cache,entries,forbidden,bundle)
  except ValueError:pass
  else:raise AssertionError('Accepted invalid repository source')
print('PASS repository archive seeding without network; missing/corrupt bundle fail closed')
entries=[{'directory':'trunk/user/stubby'},{'directory':'trunk/libs/libyaml'},{'directory':'trunk/user/inadyn'}]
assert m.requested(entries,'CONFIG_FIRMWARE_INCLUDE_STUBBY=y\n')==entries
assert m.requested(entries,'# CONFIG_FIRMWARE_INCLUDE_STUBBY=y\n')==entries[2:]
print('PASS archives of a service that the profile leaves out are not required')
