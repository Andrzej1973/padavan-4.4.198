#!/usr/bin/env python3
"""Exercise final-content gate with actual SquashFS fixtures, not firmware builds."""
import hashlib
import tempfile
import shutil
import subprocess
from pathlib import Path
from check_trx_contents import check

with tempfile.TemporaryDirectory(prefix='wr-trx-gate-test-') as scratch:
    root=Path(scratch)
    romfs=root/'romfs'
    names=['www/modern/'+n for n in ('index.html','app.js','wifi.js','shared-wifi.js','wifi-schema.json','styles.css','favicon.svg')]
    names+=['bin/busybox', 'sbin/rc','www/wr-band-status.js', 'www/index.asp','www/Advanced_WAdvanced2g_Content.asp',
            'www/Advanced_Services_Content.asp', 'www/EN.dict', 'www/UK.dict', 'www/RU.dict',
            'www/Advanced_Services_Zapret2.asp','usr/sbin/httpd','usr/sbin/nfqws2','usr/sbin/zapret2',
            *('usr/share/zapret2/'+n for n in ('zapret-lib.lua','zapret-antidpi.lua','zapret-auto.lua')),
            'usr/share/licenses/zapret2/LICENSE.txt']
    doh_paths = ['usr/sbin/https_dns_proxy', 'usr/share/doh-proxy/LICENSE']
    names += doh_paths
    for name in names:
        path=romfs/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(name)
    (romfs/'www/modern/wifi.js').write_text(
        'const routes = ["/status_lanlink.asp", "/index.asp", "/index.asp"];')
    binary=romfs/'usr/sbin/httpd'
    binary.chmod(0o755)
    squash=root/'fixture.sqfs'
    created_epoch = 1234567890
    subprocess.run(['mksquashfs', str(romfs), str(squash), '-noappend', '-processors', '1',
                    '-no-progress', '-mkfs-time', str(created_epoch)], check=True,
                   stdout=subprocess.DEVNULL)
    image=root/'fixture.trx'
    image.write_bytes(b'fixture header'+squash.read_bytes())
    report = check(image, romfs, with_doh=True)
    assert set(doh_paths) <= report['files_sha256'].keys()
    assert report['squashfs_offset'] == 14
    assert report['squashfs_created_epoch'] == created_epoch
    assert report['modern_asp_reference_literals'] == {
        'www/modern/wifi.js': ['/index.asp', '/status_lanlink.asp'],
    }
    # Header changes must not alter the reported pre-filesystem payload digest.
    header = bytes.fromhex('27051956') + bytes(60)
    payload = b'fixture kernel payload'
    image.write_bytes(header + payload + squash.read_bytes())
    regions = check(image, romfs, with_doh=True)['image_regions_sha256']
    assert regions['uimage_header'] == hashlib.sha256(header).hexdigest()
    assert regions['uimage_payload_before_squashfs'] == hashlib.sha256(payload).hexdigest()
    image.write_bytes(header[:-1] + b'X' + payload + squash.read_bytes())
    changed_regions = check(image, romfs, with_doh=True)['image_regions_sha256']
    assert changed_regions['uimage_header'] != regions['uimage_header']
    assert changed_regions['uimage_payload_before_squashfs'] == regions['uimage_payload_before_squashfs']
    image.write_bytes(b'fixture header' + squash.read_bytes())
    # A valid filesystem missing a required entry must fail closed.
    original_image = image.read_bytes()
    for index, name in enumerate(('usr/sbin/nfqws2', 'www/index.asp', doh_paths[1])):
        missing = romfs / name
        saved_missing = missing.read_bytes()
        missing.unlink()
        incomplete = root / f'incomplete-{index}.sqfs'
        subprocess.run(['mksquashfs', str(romfs), str(incomplete), '-noappend',
                        '-processors', '1', '-no-progress'], check=True,
                       stdout=subprocess.DEVNULL)
        missing.write_bytes(saved_missing)
        image.write_bytes(b'fixture header' + incomplete.read_bytes())
        try:
            check(image, romfs, with_doh=True)
        except FileNotFoundError as error:
            assert Path(error.filename).as_posix().endswith(name)
        else:
            raise AssertionError('Missing required file accepted: ' + name)
    image.write_bytes(original_image)
    saved=binary.read_bytes()
    binary.write_bytes(b'corrupt')
    try:
        check(image,romfs)
        raise AssertionError('content mismatch accepted')
    except ValueError as error:
        assert 'differs' in str(error)
    binary.write_bytes(saved)
    binary.chmod(0o644)
    try:
        check(image,romfs)
        raise AssertionError('mode mismatch accepted')
    except ValueError as error:
        assert 'mode differs' in str(error)
    image.write_bytes(b'no filesystem')
    try:
        check(image,romfs)
        raise AssertionError('missing filesystem accepted')
    except ValueError as error:
        assert 'Expected one' in str(error)
    (romfs/'www/state.js').write_text('Classic banner')
    try:
        image.write_bytes(original_image)
        check(image, romfs, classic_only=True)
    except ValueError as error:
        assert 'contains Modern or Hybrid assets' in str(error)
    else:
        raise AssertionError('Modern assets accepted in Classic-only image')
    shutil.rmtree(romfs/'www/modern')
    # The standard release must also exclude the isolated IoT page, its
    # configuration helpers and links compiled into production WebUI assets.
    (romfs/'www/Advanced_IoT_Content.asp').write_text('IoT page')
    (romfs/'www/classic-iot-config.js').write_text('IoT config')
    (romfs/'www/classic-iot-navigation.js').write_text('IoT navigation')
    (romfs/'www/Advanced_WAdvanced2g_Content.asp').write_text('Advanced_IoT_Content.asp')
    iot_fixture=root/'iot.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(iot_fixture), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + iot_fixture.read_bytes())
    try:
        check(image, romfs, classic_only=True)
    except ValueError as error:
        assert 'isolated IoT' in str(error)
    else:
        raise AssertionError('Isolated IoT payload accepted in standard image')
    for name in ('Advanced_IoT_Content.asp','classic-iot-config.js','classic-iot-navigation.js'):
        (romfs/'www'/name).unlink()
    iot_link_fixture=root/'iot-link.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(iot_link_fixture), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + iot_link_fixture.read_bytes())
    try:
        check(image, romfs, classic_only=True)
    except ValueError as error:
        assert 'isolated IoT control' in str(error)
    else:
        raise AssertionError('Classic IoT navigation accepted in standard image')
    (romfs/'www/Advanced_WAdvanced2g_Content.asp').write_text('www/Advanced_WAdvanced2g_Content.asp')
    binary.chmod(0o755)
    classic = root/'classic.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(classic), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + classic.read_bytes())
    classic_report = check(image, romfs, classic_only=True)
    assert classic_report['classic_only_verified']
    assert classic_report['iot_excluded_verified']
    assert 'www/state.js' in classic_report['files_sha256']
    # httpd route registration uses paths without the leading slash.
    binary.write_bytes(b'modern/index.html\0')
    leaked = root/'leaked-route.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(leaked), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + leaked.read_bytes())
    try:
        check(image, romfs, classic_only=True)
    except ValueError as error:
        assert 'contains a Modern/Hybrid route: usr/sbin/httpd' in str(error)
    else:
        raise AssertionError('Modern route accepted in Classic-only image')
    binary.write_text('usr/sbin/httpd')
    sqm_paths = ['usr/lib/sqm/run.sh', 'www/Advanced_SQM.asp',
                 *('lib/modules/4.4.198/' + name for name in
                   ('sch_cake.ko', 'ifb.ko', 'sch_ingress.ko', 'cls_u32.ko', 'act_mirred.ko'))]
    for name in sqm_paths:
        path = romfs / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    sqm = root / 'sqm.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(sqm), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + sqm.read_bytes())
    report = check(image, romfs, classic_only=True, with_sqm=True)
    assert report['sqm_included_verified'] and set(sqm_paths) <= report['files_sha256'].keys()
    image.write_bytes(b'fixture header' + classic.read_bytes())
    try:
        check(image, romfs, classic_only=True, with_sqm=True)
    except FileNotFoundError as error:
        assert Path(error.filename).as_posix().endswith('usr/lib/sqm/run.sh')
    else:
        raise AssertionError('Image without packaged SQM files accepted')
    vpn_paths = ['usr/sbin/dnsmasq', 'bin/ip', 'usr/sbin/wr-vpn-profile', 'usr/sbin/wr-vpn-profiles-service',
                 *('usr/libexec/wrvpn/' + name for name in
                   ('action-worker', 'wg', 'validate-wg', 'readback-wg',
                    'awg', 'validate-awg', 'readback-awg'))]
    for name in vpn_paths:
        path = romfs / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    (romfs / 'bin/ip').chmod(0o755)
    vpn = root / 'vpn.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(vpn), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + vpn.read_bytes())
    report = check(image, romfs, classic_only=True, with_sqm=True, vpn_protocols=('wg', 'awg'))
    assert set(vpn_paths) <= report['files_sha256'].keys()
    wg2_paths = ['usr/bin/wg2-server.sh', 'usr/bin/wg-standard', 'www/vpnsrv.asp', 'www/wifi-qrcode-renderer.js']
    for name in wg2_paths:
        path = romfs / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)
    xtables = romfs / 'bin/xtables-multi'
    xtables.write_bytes(b'iptables fixture')
    xtables.chmod(0o755)
    for name in ('netstat', 'stat', 'mktemp'):
        (romfs / 'bin' / name).symlink_to('busybox')
    for name in ('flock', 'awk'):
        (romfs / 'usr/bin' / name).symlink_to('../../bin/busybox')
    (romfs / 'bin/iptables-restore').symlink_to('xtables-multi')
    wg2_script = romfs / wg2_paths[0]
    wg2_script.chmod(0o755)
    (romfs / 'usr/bin/wg-standard').chmod(0o755)
    try:
        check(image, romfs, classic_only=True, with_sqm=True, with_wg2=True)
    except ValueError as error:
        assert 'Missing or changed wg2 utility link:' in str(error)
    else:
        raise AssertionError('TRX missing wg2 payload accepted')
    wg2 = root / 'wg2.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(wg2), '-noappend',
                    '-processors', '1', '-no-progress'], check=True,
                   stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + wg2.read_bytes())
    report = check(image, romfs, classic_only=True, with_sqm=True, with_wg2=True)
    assert report['wg2_content_verified'] and set(wg2_paths) <= report['files_sha256'].keys()
    for fault in ('missing-script', 'wrong-iptables-link'):
        broken_root = root / fault
        shutil.copytree(romfs, broken_root, symlinks=True)
        if fault == 'missing-script':
            (broken_root / wg2_paths[0]).unlink()
        else:
            link = broken_root / 'bin/iptables-restore'
            link.unlink()
            link.symlink_to('busybox')
        broken_image = root / (fault + '.sqfs')
        subprocess.run(['mksquashfs', str(broken_root), str(broken_image), '-noappend',
                        '-processors', '1', '-no-progress'], check=True, stdout=subprocess.DEVNULL)
        image.write_bytes(b'fixture header' + broken_image.read_bytes())
        try:
            check(image, romfs, classic_only=True, with_sqm=True, with_wg2=True)
        except FileNotFoundError as error:
            assert fault == 'missing-script' and Path(error.filename).as_posix().endswith(wg2_paths[0])
        except ValueError as error:
            assert fault == 'wrong-iptables-link' and str(error).endswith('bin/iptables-restore')
        else:
            raise AssertionError('Invalid wg2 image accepted: ' + fault)
    image.write_bytes(b'fixture header' + wg2.read_bytes())
    wg2_script.chmod(0o644)
    try:
        check(image, romfs, classic_only=True, with_sqm=True, with_wg2=True)
    except ValueError as error:
        assert 'Missing executable /usr/bin/wg2-server.sh' in str(error)
    else:
        raise AssertionError('Non-executable wg2 script accepted')
    wg2_script.chmod(0o755)
    image.write_bytes(b'fixture header' + vpn.read_bytes())
    dnsmasq = romfs / 'usr/sbin/dnsmasq'
    original_dnsmasq = dnsmasq.read_bytes()
    dnsmasq.write_bytes(b'different dnsmasq')
    try:
        check(image, romfs, classic_only=True, with_sqm=True, vpn_protocols=('wg', 'awg'))
    except ValueError as error:
        assert 'TRX differs from verified ROMFS: usr/sbin/dnsmasq' in str(error)
    else:
        raise AssertionError('Different dnsmasq accepted in VPN image')
    dnsmasq.write_bytes(original_dnsmasq)
    ip = romfs / 'bin/ip'
    ip.chmod(0o644)
    try:
        check(image, romfs, classic_only=True, with_sqm=True, vpn_protocols=('wg', 'awg'))
    except ValueError as error:
        assert 'Missing executable /bin/ip' in str(error)
    else:
        raise AssertionError('Non-executable VPN routing utility accepted')
    ip.chmod(0o755)
    (romfs / vpn_paths[-1]).write_text('changed')
    try:
        check(image, romfs, classic_only=True, with_sqm=True, vpn_protocols=('wg', 'awg'))
    except ValueError as error:
        assert 'differs from verified ROMFS: ' + vpn_paths[-1] in str(error)
    else:
        raise AssertionError('Different AWG readback accepted')
    image.write_bytes(b'fixture header' + classic.read_bytes())
    assert check(image, romfs, classic_only=True, without_eoip=True)['eoip_excluded_verified']
    module = romfs / 'lib/modules/4.4.198/eoip.ko'
    module.write_bytes(b'test module')
    eoip = root / 'eoip.sqfs'
    subprocess.run(['mksquashfs', str(romfs), str(eoip), '-noappend',
                    '-processors', '1', '-no-progress'], check=True, stdout=subprocess.DEVNULL)
    image.write_bytes(b'fixture header' + eoip.read_bytes())
    try:
        check(image, romfs, classic_only=True, without_eoip=True)
    except ValueError as error:
        assert 'EoIP-excluded TRX contains EoIP:' in str(error)
    else:
        raise AssertionError('EoIP module accepted in excluded image')
print('PASS final-content gate real SquashFS fixtures: offset/content/mode/missing filesystem; scratch removed')
