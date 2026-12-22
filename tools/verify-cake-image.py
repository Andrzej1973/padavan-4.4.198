#!/usr/bin/env python3
"""Padavan Classic CAKE inclusion/default gate; ELF checks remain in CI."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy

HERE=Path(__file__).resolve().parent
read_config=runpy.run_path(str(HERE/'verify-wr1200js-config.py'))['read_config']

def check(tree, model='WR1200JS'):
    manifest=json.loads((HERE/'board-capabilities/wr1200js-cake.json').read_text())
    config=read_config(tree/'trunk/.config');kernel=read_config(tree/'trunk/linux-4.4.x/.config')
    romfs=tree/'trunk/romfs';defaults=(tree/'trunk/user/shared/defaults.c').read_text()
    checks={'profile_included':config.get(manifest['selector'])==manifest['included'],
      'kernel_components':all(kernel.get(k)==v for k,v in manifest['kernel_required'].items()),
      'not_default_qdisc':kernel.get('CONFIG_DEFAULT_NET_SCH')!='"cake"' and kernel.get('CONFIG_DEFAULT_CAKE')!='y',
      'factory_off':all(re.search(r'\{\s*"'+re.escape(k)+r'"\s*,\s*"'+re.escape(v)+r'"\s*\}',defaults) for k,v in manifest['factory_default'].items())}
    if model == 'MI-4':
        checks['mi4_product_selected'] = config.get('CONFIG_FIRMWARE_PRODUCT_ID') == '"MI-4"'
        checks['mi4_dtb_selected'] = kernel.get('CONFIG_RALINK_BUILTIN_DTB_NAME') == '"mi-4"'
    elif model == 'RT-AC1200GU':
        checks['asus_product_selected'] = config.get('CONFIG_FIRMWARE_PRODUCT_ID') == '"RT-AC1200GU"'
        checks['asus_dtb_selected'] = kernel.get('CONFIG_RALINK_BUILTIN_DTB_NAME') == '"rt-ac1200gu"'
    elif model == 'MI-R3Gv2':
        checks['xiaomi_product_selected'] = config.get('CONFIG_FIRMWARE_PRODUCT_ID') == '"MI-R3Gv2"'
        checks['xiaomi_dtb_selected'] = kernel.get('CONFIG_RALINK_BUILTIN_DTB_NAME') == '"mi-r3gv2"'
    elif model == 'SNR-ME1':
        checks['snr_product_selected'] = config.get('CONFIG_FIRMWARE_PRODUCT_ID') == '"SNR-ME1"'
        checks['snr_dtb_selected'] = kernel.get('CONFIG_RALINK_BUILTIN_DTB_NAME') == '"snr-me1"'
    for name in manifest['modules']:
        matches=list((romfs/'lib/modules').rglob(name))
        checks[name]=len(matches)==1 and matches[0].is_file() and matches[0].stat().st_size>0
    for name in ['bin/tc','bin/ip','usr/lib/sqm/run.sh','www/'+manifest['classic_page']]:
        path=romfs/name;checks[name]=path.is_file() and path.stat().st_size>0
    page=romfs/('www/'+manifest['classic_page'])
    page_text=page.read_text() if page.is_file() else ''
    checks['manual_web_control']=all(marker in page_text for marker in (
        'action="/start_apply.htm"', 'value="SqmConf;"',
        'name="sqm_enable" id="sqm_enable_1" value="1"',
        'name="sqm_enable" id="sqm_enable_0" value="0"',
        'form.submit();'))
    installed=romfs/'usr/lib/sqm/run.sh';expected=HERE.parent/'overlay/padavan-4.4/ports/sqm/run.sh'
    checks['reviewed_lifecycle']=installed.is_file() and installed.read_bytes()==expected.read_bytes()
    source=(tree/'trunk/user/rc/services.c').read_text()
    checks['start_requires_enable']='nvram_get_int("sqm_enable") != 1 || get_ap_mode()' in source
    return {'board':model,'scope':'Effective config, ROMFS presence, reviewed script and factory defaults; separate ELF gates and physical runtime required',
            'status':manifest['status'],'checks':checks,'manifest_sha256':hashlib.sha256((HERE/'board-capabilities/wr1200js-cake.json').read_bytes()).hexdigest(),'runtime_verified':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('tree',type=Path);parser.add_argument('--report',type=Path,required=True);parser.add_argument('--model',choices=('WR1200JS','MI-4','RT-AC1200GU','SNR-ME1','MI-R3Gv2'),default='WR1200JS');args=parser.parse_args()
    report=check(args.tree, args.model);args.report.write_text(json.dumps(report,indent=2)+'\n')
    failed=[k for k,v in report['checks'].items() if not v]
    if failed:raise SystemExit('CAKE inclusion/default gate failed: '+', '.join(failed))
    print('PASS CAKE included, factory OFF and required image paths; runtime unverified')
if __name__=='__main__':main()
