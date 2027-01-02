"""Shared board admission validation; .internal/firmware/boards/boards.json remains the only catalogue."""
import ast,json,re,sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/recipient"))
from registry import read_recipient_registry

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
 data=json.loads((root/'.internal/firmware/boards/boards.json').read_text())
 if data.get('schema_version')!=2:raise ValueError('Unsupported board catalogue schema')
 for entry in data['boards']:
  if 'recipient' in entry or 'hardware' not in entry:
   raise ValueError('Board must use the canonical hardware record: '+entry['id'])
  if entry['recipe'] in ('recipient','wr1200js') and not entry.get('product'):
   raise ValueError('Missing firmware product ID: '+entry['id'])
 boards=data['boards'];ids=set()
 recipients={entry['id']:(product,entry)
             for product,entry in read_recipient_registry(root).items()}
 for b in boards:
  if not re.fullmatch('[a-z0-9-]+',b['id']) or b['id'] in ids:raise ValueError('Invalid/duplicate board ID')
  ids.add(b['id'])
  if type(b['build_enabled']) is not bool:raise ValueError('build_enabled must be boolean')
  # Every buildable board delivers its release ZIP to the automatic firmware bundle.
  if b['build_enabled']:validate_bundle(root,b)
  elif 'bundle' in b:raise ValueError('Pending board must not join the firmware bundle: '+b['id'])
  config=read_config(local_file(root,b['config']))
  expected=b.get('product',b['id'].upper())
  if config.get('CONFIG_FIRMWARE_PRODUCT_ID','').strip('"')!=expected:raise ValueError('Board product ID/config mismatch: '+b['id'])
  if b['build_enabled'] and b['recipe']=='recipient':
   if b['id'] not in recipients:raise ValueError('Board is not in the recipient registry: '+b['id'])
   validate_recipient(root,b,config,*recipients[b['id']])
  elif b['build_enabled']:
   if b['recipe']!='wr1200js' or b['id']!='wr1200js':raise ValueError('No verified reusable recipe for admitted board')
   if config.get('CONFIG_PRODUCT')!='MT7621' or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':raise ValueError('WR1200JS SoC/kernel drift')
   board=root/'.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS'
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

def validate_recipient(root,b,config,product,entry):
 """Boards that replay the WR1200JS recipe; the registry holds their hardware facts."""
 if config.get('CONFIG_PRODUCT')!=entry.get('soc','MT7621') or config.get('CONFIG_LINUXDIR')!='linux-4.4.x':raise ValueError(product+' SoC/kernel drift')
 if entry.get('soc')=='MT7620':validate_mt7620(root,product,entry)
 if entry.get('soc')=='MT7628':validate_mt7628(root,product,entry)
 if entry.get('soc')=='RT3883':validate_rt3883(root,product,entry)
 usb='y' if entry['usb_ports'] else 'n'
 for k,v in (('ENABLE_USB',usb),('INCLUDE_USBIP','n' if 'USBIP' in entry.get('excluded',()) else usb)):
  if config.get('CONFIG_FIRMWARE_'+k,'n')!=v:raise ValueError('Selector does not match the USB ports of '+product+': '+k)
 if config.get('CONFIG_FIRMWARE_INCLUDE_SQM')!='n':raise ValueError('Standard '+product+' profile must exclude CAKE/SQM')

def validate_mt7628(root,product,entry):
 """MT7628 boards take the WR1200JS recipe with the hardware files of tools/mt7628."""
 for name in ('stage.py','kernel.py','prepare-switch.py','prepare-user.py','image.sh','radio.Kconfig','mt7628_esw.c','mt7628_esw.h','dts/mt7628an-padavan.dtsi'):
  local_file(root,'tools/mt7628/'+name)
 source=local_file(root,'tools/mt7628/dts/'+entry['dts']+'.dts').read_text(encoding='utf-8')
 firmware=re.search(r'label\s*=\s*"firmware";\s*reg\s*=\s*<0x[0-9a-f]+ (0x[0-9a-f]+)>',source,re.I)
 if '/include/ "mt7628an-padavan.dtsi"' not in source or 'model = "'+entry['model']+'";' not in source or not firmware or int(firmware[1],16)!=int(entry['firmware_limit'],16):raise ValueError(product+' device tree model/partition drift')
 # MT7628 boards are not all single-radio. Archer C20 v4 uses the vendor
 # MT7610E 5 GHz driver, independently of optional Band Steering.
 if entry.get('image_format') == 'tplink-v3':
  contracts = {
   'TL_C20-V4': ('MT7610E', {'hw_id': '0xc200004'}),
   # The stock recovery file of this router starts with zero bytes.
   'TL_WR840N-V4': ('none', {'hw_id': '0x8400004', 'recovery_prefix_byte': '0x0'}),
  }
  if product not in contracts or entry.get('radio_5g') != contracts[product][0]:
   raise ValueError(product+' TP-Link v3 image/radio contract drift')
  expected = {
   'hw_rev': '0x1', 'hw_ver_add': '0x4',
   'flash_offset': '0x20000', 'fw_length': '0x7a0000',
   'protected_from': '0x7c0000', **contracts[product][1],
  }
  if entry.get('tplink') != expected or entry.get('firmware_limit') != '0x760000':
   raise ValueError(product+' TP-Link bootloader layout drift')
  for name in ('tplink.py', 'tplink_image.py'):
   local_file(root, 'tools/mt7628/'+name)
  compile_script=local_file(root,'.internal/build-engine/compile/recipient.sh').read_text(encoding='utf-8')
  if 'tools/mt7628/tplink_image.py build' not in compile_script or 'tp_recovery.bin' not in compile_script:
   raise ValueError(product+' TP-Link update/recovery image recipe is missing')
  image_script=local_file(root,'tools/mt7628/image.sh').read_text(encoding='utf-8')
  if 'if [ "$image_format" = tplink-v3 ]; then' not in image_script:
   raise ValueError(product+' TP-Link image verification is missing')
 elif entry.get('radio_5g') != 'none':
  raise ValueError(product+' MT7628 board with a uImage has one radio')
 if entry.get('radio_5g') == 'none' and 'WR_BAND_STEERING' not in entry.get('excluded',()):
  raise ValueError(product+' single-radio MT7628 board must exclude Band Steering')
 build=local_file(root,'.internal/build-engine/compile/recipient.sh').read_text(encoding='utf-8')
 for step in ('tools/mt7628/image.sh verify','tools/mt7628/kernel.py check'):
  if step not in build:raise ValueError(product+' image gate missing: '+step)

def validate_rt3883(root,product,entry):
 """RT3883 boards take the WR1200JS recipe with the hardware files of tools/rt3883."""
 for name in ('stage.py','kernel.py','switch.py','prepare-user.py','image.sh','radio.Kconfig','rtl8367.Kconfig','ralink_gpio.h','rt3090-factory.patch'):
  local_file(root,'tools/rt3883/'+name)
 source=local_file(root,'tools/rt3883/dts/'+entry['dts']+'.dts').read_text(encoding='utf-8')
 firmware=re.search(r'label\s*=\s*"firmware";\s*reg\s*=\s*<0x50000 (0x[0-9a-f]+)>',source,re.I)
 if 'model = "'+entry['model']+'";' not in source or not firmware or int(firmware[1],16)!=int(entry['firmware_limit'],16):raise ValueError(product+' device tree model/partition drift')
 build=local_file(root,'.internal/build-engine/compile/recipient.sh').read_text(encoding='utf-8');image=(root/'tools/rt3883/image.sh').read_text(encoding='utf-8')
 for step,text in (('tools/rt3883/image.sh "$sdk"',build),('tools/rt3883/kernel.py check',build),('verify-band-steering-image.py',image)):
  if step not in text:raise ValueError(product+' image gate missing: '+step)

def validate_bundle(root,b):
 """router-firmware-bundle.yml rebuilds a board when a file matching its paths changes."""
 bundle=b.get('bundle')
 if not isinstance(bundle,dict) or not {'workflow','artifact','paths'}<=set(bundle)<={'workflow','artifact','paths','release_tag_prefix','build_number_floor'}:raise ValueError('Buildable board needs a firmware bundle entry: '+b['id'])
 # Boards with numbered releases (tag <prefix><N>) get their build number from the bundle.
 if 'release_tag_prefix' in bundle and (not isinstance(bundle['release_tag_prefix'],str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*build',bundle['release_tag_prefix'])):raise ValueError('Invalid release tag prefix: '+b['id'])
 if 'build_number_floor' in bundle:
  floor=bundle['build_number_floor']
  if type(floor) is not int or floor<0 or 'release_tag_prefix' not in bundle:
   raise ValueError('Invalid build number floor: '+b['id'])
 if not bundle['workflow'].startswith('.github/workflows/'):raise ValueError('Bundle workflow outside .github/workflows: '+b['id'])
 local_file(root,bundle['workflow'])
 if not isinstance(bundle['artifact'],str) or not re.fullmatch(r'[A-Za-z0-9._-]+',bundle['artifact']):raise ValueError('Invalid bundle artifact: '+b['id'])
 paths=bundle['paths']
 if not isinstance(paths,list) or not paths or any(not isinstance(x,str) or not x or x.startswith('/') or '..' in x.split('/') for x in paths) or len(paths)!=len(set(paths)):raise ValueError('Invalid bundle paths: '+b['id'])
 for required in (bundle['workflow'],b['config']):
  if required not in paths:raise ValueError('Bundle paths must cover '+required+': '+b['id'])
 # The registry is the source of truth for recipients. A single reusable
 # workflow job expands it into a matrix; only WR1200JS uses a dedicated job.
 workflow=local_file(root,'.github/workflows/router-firmware-bundle.yml').read_text()
 if b['recipe']=='recipient':
  job_id='recipients'
  expected_workflow='.github/workflows/mt7621-recipient-firmware.yml'
  job_match=re.search(r'^  recipients:\n((?:    .*\n|\n)+)',workflow,re.M)
  required=(
   "if: ${{ needs.select.outputs.recipients != '[]' }}",
   "include: ${{ fromJSON(needs.select.outputs.recipients) }}",
   "board: ${{ matrix.product }}",
   "firmware_build_number: ${{ fromJSON(needs.select.outputs.numbers)[matrix.id] }}",
   "fail-fast: false",
  )
  if not job_match or any(item not in job_match.group(1) for item in required):
   raise ValueError('Recipient matrix job is missing its registry mapping: '+b['id'])
 elif b['recipe']=='wr1200js':
  job_id='wr1200js'
  expected_workflow='.github/workflows/build-wr1200js-three-images.yml'
  job_match=re.search(r'^  wr1200js:\n((?:    .*\n|\n)+)',workflow,re.M)
  required=(
   "contains(fromJSON(needs.select.outputs.rebuild), 'wr1200js')",
   "firmware_build_number: ${{ fromJSON(needs.select.outputs.numbers)['wr1200js'] }}",
  )
  if not job_match or any(item not in job_match.group(1) for item in required):
   raise ValueError('WR1200JS bundle job is missing its registry mapping')
 else:
  raise ValueError('Unsupported bundle recipe: '+str(b['recipe']))
 if bundle['workflow']!=expected_workflow or 'uses: ./'+expected_workflow not in job_match.group(1):
  raise ValueError('Bundle workflow does not match recipe for '+b['id'])
 aggregate=re.search(r'^  bundle:\n((?:    .*\n|\n)+)',workflow,re.M)
 needs=re.search(r'^    needs: \[([^\]]*)\]',aggregate.group(1),re.M) if aggregate else None
 dependencies=set(needs.group(1).split(', ')) if needs else set()
 if not {'select','wr1200js','recipients'}<=dependencies:
  raise ValueError('Bundle job must wait for select, WR1200JS and the recipient matrix')
 recipient_workflow=local_file(root,expected_workflow).read_text()
 if b['recipe']=='recipient':
  dispatch=recipient_workflow.split('  workflow_dispatch:',1)[1].split('  workflow_call:',1)[0]
  board_input=re.search(r'(?m)^      board:\n(?P<body>(?:^        [^\n]*\n)+)',dispatch)
  if not board_input or 'type: string' not in board_input.group('body') or 'options:' in board_input.group('body'):
   raise ValueError('Recipient manual dispatch must validate a free-form Product ID against the registry')
  call_workflow=recipient_workflow.split('  workflow_call:',1)[1]
  call_board=re.search(r'(?m)^      board:\n(?P<body>(?:^        [^\n]*\n)+)',call_workflow)
  if not call_board or 'type: string' not in call_board.group('body') or 'required: true' not in call_board.group('body'):
   raise ValueError('Recipient reusable workflow must accept a required Product ID string')

def select(boards,selection,recipe=None):
 ids={b['id'] for b in boards};requested=ids if selection=='all-supported' else set(selection.split(','))
 if requested-ids:raise ValueError('Unknown boards: '+','.join(sorted(requested-ids)))
 selected=[b for b in boards if b['id'] in requested and b['build_enabled']]
 if selection!='all-supported' and len(selected)!=len(requested):raise ValueError('Requested board port is not enabled for firmware builds')
 if recipe is not None:
  # Each workflow builds only its own recipe.
  other=sorted(b['id'] for b in selected if b['recipe']!=recipe)
  if selection!='all-supported' and other:raise ValueError('Board is built by another workflow: '+','.join(other))
  selected=[b for b in selected if b['recipe']==recipe]
 if not selected:raise ValueError('No supported boards selected')
 return selected

def validate_wr_layout(root):
 base='.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/'
 dts=local_file(root,base+'wr1200js.dts').read_text()
 layout=local_file(root,base+'mt7621-spi-16m-wr1200js-layout.dtsi').read_text()
 if '#include "mt7621-spi-16m-wr1200js-layout.dtsi"' not in dts or 'model = "YouHua WR1200JS";' not in dts:raise ValueError('WR1200JS DTS model/include drift')
 partitions={name:(int(offset,16),int(size,16)) for name,offset,size in re.findall(r'label\s*=\s*"([^"]+)";\s*reg\s*=\s*<(0x[0-9a-f]+)\s+(0x[0-9a-f]+)>',layout)}
 expected={'Bootloader':(0,0x30000),'Config':(0x30000,0x10000),'Factory':(0x40000,0x10000),'firmware':(0x50000,0xf70000),'Storage':(0xfc0000,0x40000),'ALL':(0,0x1000000)}
 if partitions!=expected:raise ValueError('WR1200JS SPI16M image/Factory layout drift')
 verifier=local_file(root,'.internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py')
 gates=[node for node in ast.walk(ast.parse(verifier.read_text())) if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='add_argument' and any(isinstance(arg,ast.Constant) and arg.value=='--max-size' for arg in node.args)]
 defaults=[kw.value.value for node in gates for kw in node.keywords if kw.arg=='default' and isinstance(kw.value,ast.Constant)]
 if defaults!=[expected['firmware'][1]]:raise ValueError('Image gate/partition size mismatch')
 return partitions

MT7620_PORT='.internal/firmware/overlay/padavan-4.4/candidates/mi-mini/'
MT7620_TOOLS=('stage.py','kernel.py','prepare-user.py','prepare-button.py','prepare-switch.py','mt7620_esw.c','image.sh','check-host.sh','check-switch-stage.py')

def mt7620_files(root):
 """Port files that the MT7620 tools name, with their local #include files."""
 names=set()
 for tool in MT7620_TOOLS:
  source=local_file(root,'tools/mt7620/'+tool).read_text(encoding='utf-8')
  names|={MT7620_PORT+n for n in re.findall(r'(?:PORT / "|\$port/)([A-Za-z0-9_-]+(?:[./][A-Za-z0-9_-]+)*)',source)}
 names={n for n in names if not n.endswith(('/mimini-','/check-mimini-'))}
 pending=[n for n in names if n.endswith(('.c','.h'))]+[MT7620_PORT+'mimini-'+n+'.c' for n in ('apcli-status','uplink','printer-scan','switch-plan')]
 names|=set(pending)
 while pending:
  source=root/pending.pop()
  if not source.is_file():continue
  for include in re.findall(r'^#include "([^"/]+)"',source.read_text(encoding='utf-8'),re.M):
   name=MT7620_PORT+include
   if name not in names:names.add(name);pending.append(name)
 return sorted(names)

def validate_mt7620(root,product,entry):
 """MT7620 boards take the WR1200JS recipe with the hardware files of tools/mt7620."""
 for name in mt7620_files(root):
  if not (root/name).is_dir():local_file(root,name)
 source=local_file(root,'tools/mt7620/dts/'+entry['dts']+'.dts').read_text(encoding='utf-8')
 layout=local_file(root,'tools/mt7620/dts/mt7620a-padavan.dtsi').read_text(encoding='utf-8')
 # NAND boards describe their flash in their own file.
 start,flash=('0x600000',source) if entry['nand'] else ('0x50000',layout)
 firmware=re.search(r'label\s*=\s*"firmware";\s*reg\s*=\s*<'+start+r' (0x[0-9a-f]+)>',flash,re.I)
 if '/include/ "mt7620a-padavan.dtsi"' not in source or 'model = "'+entry['model']+'";' not in source:raise ValueError(product+' device tree model/include drift')
 # The TRX must fit the Padavan Firmware partition.
 if not firmware or int(firmware[1],16)!=int(entry['firmware_limit'],16):raise ValueError(product+' image gate/partition size mismatch')
 build=local_file(root,'.internal/build-engine/compile/recipient.sh').read_text(encoding='utf-8');image=(root/'tools/mt7620/image.sh').read_text(encoding='utf-8')
 for step,text in (('tools/mt7620/image.sh verify',build),('tools/mt7620/kernel.py check',build),('verify-band-steering-image.py',image),('hide-unsupported-2g-roaming.py',image)):
  if step not in text:raise ValueError(product+' image gate missing: '+step)
