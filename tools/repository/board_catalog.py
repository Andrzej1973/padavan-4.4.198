"""Shared board admission validation; boards.json remains the only catalogue."""
import ast,json,re
from pathlib import Path

def local_file(root,name):
 p=Path(name)
 if p.is_absolute() or '..' in p.parts or not name or not (root/p).is_file():raise ValueError('Invalid required file: '+str(name))
 if not (root/p).resolve().is_relative_to(root.resolve()):raise ValueError('Escaping source path: '+name)
 return root/p

def read_config(path):
 values={}
 for line in path.read_text().splitlines():
  match=re.fullmatch(r'(CONFIG_[A-Za-z0-9_]+)=(.*)',line.strip())
  if match:
   k,v=match.groups()
   if k in values and values[k]!=v:raise ValueError('Conflicting config '+k)
   values[k]=v
 return values

def load(root):
 data=json.loads((root/'boards.json').read_text())
 if data.get('schema_version')!=1:raise ValueError('Unsupported board catalogue schema')
 boards=data['boards'];ids=set()
 for b in boards:
  if not re.fullmatch('[a-z0-9-]+',b['id']) or b['id'] in ids:raise ValueError('Invalid/duplicate board ID')
  ids.add(b['id'])
  if type(b['build_enabled']) is not bool:raise ValueError('build_enabled must be boolean')
  # Every buildable board delivers its release ZIP to the automatic firmware bundle.
  if b['build_enabled']:validate_bundle(root,b)
  elif 'bundle' in b:raise ValueError('Pending board must not join the firmware bundle: '+b['id'])
  config=read_config(local_file(root,b['config']))
  expected='MI-R3Gv2' if b['id']=='mi-r3gv2' else b['id'].upper()
  if config.get('CONFIG_FIRMWARE_PRODUCT_ID','').strip('"')!=expected:raise ValueError('Board product ID/config mismatch: '+b['id'])
  if b['build_enabled'] and b['recipe']=='mi-mini':
   if b['id']!='mi-mini':raise ValueError('Mi Mini recipe is restricted to the mi-mini board')
   validate_mi_mini(root,config)
  elif b['build_enabled'] and b['recipe']=='mi-4':
   if b['id']!='mi-4':raise ValueError('MI-4 recipe is restricted to the mi-4 board')
   if config.get('CONFIG_PRODUCT')!='MT7621' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':
    raise ValueError('MI-4 SoC/kernel drift')
   for k in ('ENABLE_USB','INCLUDE_HID','INCLUDE_U2EC','INCLUDE_USBIP','INCLUDE_SQM'):
    if config.get('CONFIG_FIRMWARE_'+k)!='n':raise ValueError('Invalid MI-4 Standard selector '+k)
  elif b['build_enabled'] and b['recipe']=='rt-ac1200gu':
   if b['id']!='rt-ac1200gu':raise ValueError('RT-AC1200GU recipe is restricted to the rt-ac1200gu board')
   if config.get('CONFIG_PRODUCT')!='MT7621' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':
    raise ValueError('RT-AC1200GU SoC/kernel drift')
   if config.get('CONFIG_FIRMWARE_ENABLE_USB')!='y' or config.get('CONFIG_FIRMWARE_INCLUDE_USBIP')!='y':
    raise ValueError('RT-AC1200GU must retain USB and USB/IP')
   if config.get('CONFIG_FIRMWARE_INCLUDE_SQM')!='n':
    raise ValueError('Standard RT-AC1200GU profile must exclude CAKE/SQM')
  elif b['build_enabled'] and b['recipe']=='snr-me1':
   if b['id']!='snr-me1':
    raise ValueError('SNR-ME1 recipe is restricted to the snr-me1 board')
   if config.get('CONFIG_PRODUCT')!='MT7621' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':
    raise ValueError('SNR-ME1 SoC/kernel drift')
   if config.get('CONFIG_FIRMWARE_INCLUDE_SQM')!='n':
    raise ValueError('Standard SNR-ME1 profile must exclude CAKE/SQM')
  elif b['build_enabled'] and b['recipe']=='mi-r3gv2':
   if b['id']!='mi-r3gv2' or config.get('CONFIG_PRODUCT')!='MT7621' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':
    raise ValueError('MI-R3Gv2 board/SoC/kernel drift')
   for k in ('ENABLE_USB','INCLUDE_USBIP','INCLUDE_SQM'):
    if config.get('CONFIG_FIRMWARE_'+k)!='n':raise ValueError('Invalid MI-R3Gv2 Standard selector '+k)
  elif b['build_enabled']:
   if b['recipe']!='wr1200js' or b['id']!='wr1200js':raise ValueError('No verified reusable recipe for admitted board')
   if config.get('CONFIG_PRODUCT')!='MT7621' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':raise ValueError('WR1200JS SoC/kernel drift')
   board=root/'overlay/padavan-4.4/trunk/configs/boards/WR1200JS'
   for n in ['board.h','board.mk','kernel-4.4.x.config']:local_file(root,str((board/n).relative_to(root)))
   if not re.search(r'#define\s+BOARD_PID\s+"WR1200JS"',(board/'board.h').read_text()):raise ValueError('Board header ID mismatch')
   kernel=read_config(board/'kernel-4.4.x.config')
   for k,v in {'CONFIG_CPU_MIPS32_R2':'y','CONFIG_PCI':'y','CONFIG_MTD_SPI_NOR':'y','CONFIG_MT7603E_RLT_WIFI':'m'}.items():
    if kernel.get(k)!=v:raise ValueError('Required WR1200JS kernel setting '+k)
   if config.get('CONFIG_FIRMWARE_INCLUDE_SQM')!='n':
    raise ValueError('Standard WR1200JS profile must exclude CAKE/SQM')
   validate_wr_layout(root)
  elif b['recipe'] is not None:raise ValueError('Pending board must not carry active recipe')
 return boards

def validate_bundle(root,b):
 """router-firmware-bundle.yml rebuilds a board when a file matching its paths changes."""
 bundle=b.get('bundle')
 if not isinstance(bundle,dict) or not {'workflow','artifact','paths'}<=set(bundle)<={'workflow','artifact','paths','release_tag_prefix'}:raise ValueError('Buildable board needs a firmware bundle entry: '+b['id'])
 # Boards with numbered releases (tag <prefix><N>) get their build number from the bundle.
 if 'release_tag_prefix' in bundle and (not isinstance(bundle['release_tag_prefix'],str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*build',bundle['release_tag_prefix'])):raise ValueError('Invalid release tag prefix: '+b['id'])
 if not bundle['workflow'].startswith('.github/workflows/'):raise ValueError('Bundle workflow outside .github/workflows: '+b['id'])
 local_file(root,bundle['workflow'])
 if not isinstance(bundle['artifact'],str) or not re.fullmatch(r'[A-Za-z0-9._-]+',bundle['artifact']):raise ValueError('Invalid bundle artifact: '+b['id'])
 paths=bundle['paths']
 if not isinstance(paths,list) or not paths or any(not isinstance(x,str) or not x or x.startswith('/') or '..' in x.split('/') for x in paths) or len(paths)!=len(set(paths)):raise ValueError('Invalid bundle paths: '+b['id'])
 for required in (bundle['workflow'],b['config']):
  if required not in paths:raise ValueError('Bundle paths must cover '+required+': '+b['id'])
 # A ready board needs its job in the automatic bundle workflow.
 recipe=local_file(root,'.github/workflows/router-firmware-bundle.yml').read_text()
 job=re.search(r'^  '+re.escape(b['id'])+r':\n((?:    .*\n|\n)+)',recipe,re.M)
 if not job or "contains(fromJSON(needs.select.outputs.rebuild), '"+b['id']+"')" not in job.group(1) \
    or 'uses: ./'+bundle['workflow'] not in job.group(1):raise ValueError('No router-firmware-bundle job for '+b['id'])
 if 'release_tag_prefix' in bundle and "firmware_build_number: ${{ fromJSON(needs.select.outputs.numbers)['"+b['id']+"'] }}" not in job.group(1):
  raise ValueError('Bundle job does not pass the build number for '+b['id'])
 if not re.search(r'^  bundle:\n    needs: \[select(?:, [a-z0-9-]+)*\]',recipe,re.M) or b['id'] not in re.search(r'^  bundle:\n    needs: \[([^\]]*)\]',recipe,re.M).group(1).split(', '):
  raise ValueError('Bundle job does not wait for '+b['id'])

def select(boards,selection,recipe=None):
 ids={b['id'] for b in boards};requested=ids if selection=='all-supported' else set(selection.split(','))
 if requested-ids:raise ValueError('Unknown boards: '+','.join(sorted(requested-ids)))
 selected=[b for b in boards if b['id'] in requested and b['build_enabled']]
 if selection!='all-supported' and len(selected)!=len(requested):raise ValueError('Requested board port is not enabled for firmware builds')
 if recipe is not None:
  # Each workflow builds only its own recipe; Mi Mini uses mi-mini-radio-probe.yml.
  other=sorted(b['id'] for b in selected if b['recipe']!=recipe)
  if selection!='all-supported' and other:raise ValueError('Board is built by another workflow: '+','.join(other))
  selected=[b for b in selected if b['recipe']==recipe]
 if not selected:raise ValueError('No supported boards selected')
 return selected

def validate_wr_layout(root):
 base='overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/'
 dts=local_file(root,base+'wr1200js.dts').read_text()
 layout=local_file(root,base+'mt7621-spi-16m-wr1200js-layout.dtsi').read_text()
 if '#include "mt7621-spi-16m-wr1200js-layout.dtsi"' not in dts or 'model = "YouHua WR1200JS";' not in dts:raise ValueError('WR1200JS DTS model/include drift')
 partitions={name:(int(offset,16),int(size,16)) for name,offset,size in re.findall(r'label\s*=\s*"([^"]+)";\s*reg\s*=\s*<(0x[0-9a-f]+)\s+(0x[0-9a-f]+)>',layout)}
 expected={'Bootloader':(0,0x30000),'Config':(0x30000,0x10000),'Factory':(0x40000,0x10000),'firmware':(0x50000,0xf70000),'Storage':(0xfc0000,0x40000),'ALL':(0,0x1000000)}
 if partitions!=expected:raise ValueError('WR1200JS SPI16M image/Factory layout drift')
 verifier=local_file(root,'overlay/padavan-4.4/scripts/verify-wr1200js-image.py')
 gates=[node for node in ast.walk(ast.parse(verifier.read_text())) if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='add_argument' and any(isinstance(arg,ast.Constant) and arg.value=='--max-size' for arg in node.args)]
 defaults=[kw.value.value for node in gates for kw in node.keywords if kw.arg=='default' and isinstance(kw.value,ast.Constant)]
 if defaults!=[expected['firmware'][1]]:raise ValueError('Image gate/partition size mismatch')
 return partitions

MI_MINI_FILES=('.github/workflows/mi-mini-radio-probe.yml',
 'overlay/padavan-4.4/candidates/mi-mini/configure-mi-mini-radio-probe.sh',
 'overlay/padavan-4.4/candidates/mi-mini/stage-mi-mini-board.py',
 'overlay/padavan-4.4/candidates/mi-mini/check-os1-image.py',
 'overlay/padavan-4.4/candidates/mi-mini/verify-band-steering-image.py',
 'overlay/padavan-4.4/candidates/mi-mini/hide-unsupported-2g-roaming.py',
 'overlay/padavan-4.4/candidates/mi-mini/mi-mini-port-bundle/manifest.json',
 'tools/mt7612e-wnm.sh','tools/prepare-wifi-kvr-config.py')

MI_MINI_OVERLAY='overlay/padavan-4.4/candidates/mi-mini/'

def mi_mini_referenced_files(root):
 """Board overlay files the Mi Mini workflow uses, with their local #include files."""
 workflow=(root/MI_MINI_FILES[0]).read_text()
 names=set(re.findall(re.escape(MI_MINI_OVERLAY)+r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',workflow))
 names|={MI_MINI_OVERLAY+n for n in re.findall(r'\$(?:port|board_overlay)/([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*)',workflow)}
 names={n.rstrip('.') for n in names}
 pending=[n for n in names if n.endswith(('.c','.h'))]
 while pending:
  source=root/pending.pop()
  if not source.is_file():continue
  for include in re.findall(r'^#include "([^"/]+)"',source.read_text(),re.M):
   name=MI_MINI_OVERLAY+include
   if name not in names:names.add(name);pending.append(name)
 return sorted(names)

def validate_mi_mini(root,config):
 if config.get('CONFIG_PRODUCT')!='MT7620' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':raise ValueError('Mi Mini SoC/kernel drift')
 for name in MI_MINI_FILES:local_file(root,name)
 checker=(root/MI_MINI_FILES[3]).read_text()
 # The TRX must fit the Padavan Firmware partition of the R1CM SPI16M layout.
 if not re.search(r'"padavan-firmware":\s*0xF70000\b',checker):raise ValueError('Mi Mini image gate/partition size mismatch')
 workflow=(root/MI_MINI_FILES[0]).read_text()
 for name in mi_mini_referenced_files(root):
  if not (root/name).is_dir():local_file(root,name)
 for step in ('verify-band-steering-image.py','hide-unsupported-2g-roaming.py','prepare-wifi-kvr-config.py','--layout padavan-firmware --verify-romfs'):
  if step not in workflow:raise ValueError('Mi Mini image gate missing from workflow: '+step)
