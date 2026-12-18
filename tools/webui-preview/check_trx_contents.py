#!/usr/bin/env python3
"""Verify selected firmware files and the Classic-only policy in final SquashFS."""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path


def check(image, romfs, zapret2=True, classic_only=False, without_sqm=False, with_sqm=False, vpn_protocols=(), without_eoip=False, with_doh=False, with_wg2=False, with_iot=False):
    data = image.read_bytes()
    # Padavan appends SquashFS to its kernel image; validate candidates with unsquashfs.
    offsets = []
    start = 0
    while True:
        offset = data.find(b'hsqs', start)
        if offset < 0:
            break
        start = offset + 4
        result = subprocess.run(['unsquashfs', '-s', '-offset', str(offset), str(image)],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            offsets.append(offset)
    if len(offsets) != 1:
        raise ValueError('Expected one valid embedded SquashFS, found ' + str(len(offsets)))
    paths = ['www/modern/' + name for name in (
        'index.html', 'app.js', 'wifi.js', 'shared-wifi.js', 'wifi-schema.json', 'styles.css', 'favicon.svg')]
    if classic_only or without_sqm or without_eoip:
        listing = subprocess.check_output(
            ['unsquashfs', '-ls', '-offset', str(offsets[0]), str(image)],
            text=True).splitlines()
    if without_eoip:
        names = {'Advanced_Services_EoIP.asp', 'wr-eoip-status.js', 'wr-eoip-editor.js',
                 'wr-eoip-boot', 'eoip-service', 'eoip.ko', 'eoip.ko.gz', 'eoip.ko.xz'}
        for entry in listing:
            if Path(entry).name in names:
                raise ValueError('EoIP-excluded TRX contains EoIP: ' + entry)
    if without_sqm:
        for entry in listing:
            if (entry.endswith(('/Advanced_SQM.asp', '/sch_cake.ko')) or
                    entry == 'squashfs-root/usr/lib/sqm' or
                    entry.startswith('squashfs-root/usr/lib/sqm/')):
                raise ValueError('SQM-excluded TRX contains CAKE/SQM: ' + entry)
    if classic_only:
        paths = ['www/state.js']
        if 'squashfs-root/usr/bin/wr1200js-diagnostics' in listing:
            raise ValueError('Classic TRX contains development-only WR1200JS diagnostics')
        forbidden = ('squashfs-root/www/modern', 'squashfs-root/www/hybrid')
        if any(line == path or line.startswith(path + '/')
               for line in listing for path in forbidden):
            raise ValueError('Classic-only TRX contains Modern or Hybrid assets')
        iot_payloads = ('squashfs-root/www/Advanced_IoT_Content.asp',
                        'squashfs-root/www/classic-iot-config.js',
                        'squashfs-root/www/classic-iot-navigation.js',
                        'squashfs-root/usr/sbin/wr-classic-iot')
        if not with_iot and any(line == path or line.startswith(path + '/')
                                for line in listing for path in iot_payloads):
            raise ValueError('Standard Classic TRX contains isolated IoT payload')
    # Verify the shared RC and Classic entry points against staged ROMFS.
    paths += ['bin/busybox', 'usr/sbin/httpd', 'sbin/rc', 'www/wr-band-status.js', 'www/index.asp',
              'www/Advanced_WAdvanced2g_Content.asp', 'www/Advanced_Services_Content.asp',
              *('www/' + language + '.dict' for language in ('EN', 'UK', 'RU'))]
    if zapret2:
        paths += ['www/Advanced_Services_Zapret2.asp', 'usr/sbin/nfqws2', 'usr/sbin/zapret2',
                  *('usr/share/zapret2/' + n for n in ('zapret-lib.lua', 'zapret-antidpi.lua', 'zapret-auto.lua')),
                  'usr/share/licenses/zapret2/LICENSE.txt']
    if with_sqm:
        manifest_path = Path(__file__).resolve().parents[1] / 'board-capabilities/wr1200js-cake.json'
        manifest = json.loads(manifest_path.read_text())
        paths += ['usr/lib/sqm/run.sh', 'www/' + manifest['classic_page']]
        for module in manifest['modules']:
            candidates = list((romfs / 'lib/modules').rglob(module))
            if len(candidates) != 1:
                raise ValueError('Expected one staged SQM module: ' + module)
            paths.append(candidates[0].relative_to(romfs).as_posix())
    if vpn_protocols:
        paths.append('usr/sbin/dnsmasq')
        ip = romfs / 'bin/ip'
        if not ip.is_file() or not ip.stat().st_mode & 0o111:
            raise ValueError('Missing executable /bin/ip for VPN profiles')
        paths.append('bin/ip')
        paths += ['usr/sbin/wr-vpn-profile', 'usr/sbin/wr-vpn-profiles-service',
                  'usr/libexec/wrvpn/action-worker']
        for protocol in vpn_protocols:
            paths += ['usr/libexec/wrvpn/' + name for name in
                      (protocol, 'validate-' + protocol, 'readback-' + protocol)]
    required_links = {}
    if with_wg2:
        required_links = {
            'usr/bin/flock': '../../bin/busybox',
            'usr/bin/awk': '../../bin/busybox',
            'bin/iptables-restore': 'xtables-multi',
            **{'bin/' + applet: 'busybox' for applet in ('netstat', 'stat', 'mktemp')},
        }
        for name in ('usr/bin/wg2-server.sh', 'usr/bin/wg-standard', 'bin/ip', 'bin/xtables-multi'):
            path = romfs / name
            if path.is_symlink() or not path.is_file() or not path.stat().st_mode & 0o111:
                raise ValueError('Missing executable /' + name)
            if name not in paths:
                paths.append(name)
        paths += ['www/vpnsrv.asp', 'www/wifi-qrcode-renderer.js']
    if with_doh:
        paths += ['usr/sbin/https_dns_proxy', 'usr/share/doh-proxy/LICENSE']
    hashes = {}
    modern_asp_references = {}
    dictionary_lines_sha256 = {}
    with tempfile.TemporaryDirectory(prefix='wr-trx-content-') as scratch:
        extracted = Path(scratch) / 'root'
        subprocess.run(['unsquashfs', '-no-progress', '-processors', '1', '-offset', str(offsets[0]),
                        '-dest', str(extracted), str(image)], check=True, stdout=subprocess.DEVNULL)
        for name, target in required_links.items():
            for tree in (romfs, extracted):
                link = tree / name
                if not link.is_symlink() or os.readlink(link) != target:
                    raise ValueError('Missing or changed wg2 utility link: ' + name)
        all_file_hashes = {
            path.relative_to(extracted).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(extracted.rglob('*'))
            if stat.S_ISREG(path.lstat().st_mode)
        }
        for name in paths:
            expected, actual = romfs / name, extracted / name
            if not stat.S_ISREG(expected.lstat().st_mode) or not stat.S_ISREG(actual.lstat().st_mode):
                raise ValueError('Expected regular file: ' + name)
            content = actual.read_bytes()
            if content != expected.read_bytes():
                raise ValueError('TRX differs from verified ROMFS: ' + name)
            if stat.S_IMODE(actual.stat().st_mode) != stat.S_IMODE(expected.stat().st_mode):
                raise ValueError('TRX mode differs from verified ROMFS: ' + name)
            if classic_only and name in ('usr/sbin/httpd', 'www/state.js', 'www/index.asp'):
                if any(marker in content for marker in
                       (b'wr_modern.json', b'modern/index.html', b'hybrid/index.html')):
                    raise ValueError('Classic-only TRX contains a Modern/Hybrid route: ' + name)
            if classic_only and not with_iot and name in ('usr/sbin/httpd', 'sbin/rc', 'www/state.js',
                                          'www/Advanced_WAdvanced2g_Content.asp'):
                markers=(b'Advanced_IoT_Content.asp',b'classic-iot-config.js',
                         b'classic-iot-navigation.js',b'wr_classic_iot',b'wr_iot_',b'br-iot')
                if any(marker in content for marker in markers):
                    raise ValueError('Standard Classic TRX contains isolated IoT control: ' + name)
            hashes[name] = hashlib.sha256(content).hexdigest()
            if name in ('www/EN.dict', 'www/UK.dict', 'www/RU.dict'):
                lines = sorted(content.splitlines())
                dictionary_lines_sha256[name] = hashlib.sha256(b'\n'.join(lines)).hexdigest()
            if name.startswith('www/modern/') and name.endswith(('.html', '.js', '.json')):
                references = sorted(set(re.findall(rb'[A-Za-z0-9_/-]+[.]asp', content)))
                if references:
                    modern_asp_references[name] = [value.decode('ascii') for value in references]
    metadata_listing = subprocess.check_output(
        ['unsquashfs', '-lln', '-full-precision', '-offset', str(offsets[0]), str(image)],
        env={**os.environ, 'LC_ALL': 'C', 'TZ': 'UTC'},
    )
    regions = {
        'before_squashfs': hashlib.sha256(data[:offsets[0]]).hexdigest(),
        'squashfs_to_end': hashlib.sha256(data[offsets[0]:]).hexdigest(),
    }
    if data.startswith(bytes.fromhex('27051956')) and offsets[0] > 64:
        regions['uimage_header'] = hashlib.sha256(data[:64]).hexdigest()
        regions['uimage_payload_before_squashfs'] = hashlib.sha256(data[64:offsets[0]]).hexdigest()
    return {'scope': 'Final image selected content equals verified ROMFS; no runtime acceptance',
            'image_sha256': hashlib.sha256(data).hexdigest(), 'squashfs_offset': offsets[0],
            'image_regions_sha256': regions,
            'squashfs_created_epoch': int.from_bytes(data[offsets[0] + 8:offsets[0] + 12], 'little'),
            'files_sha256': hashes, 'classic_only_verified': classic_only,
            'dictionary_lines_sha256': dictionary_lines_sha256,
            'squashfs_regular_files_sha256': all_file_hashes,
            'squashfs_metadata_listing_sha256': hashlib.sha256(metadata_listing).hexdigest(),
            'iot_excluded_verified': classic_only and not with_iot,
            'wg2_content_verified': with_wg2,
            'sqm_excluded_verified': without_sqm, 'sqm_included_verified': with_sqm,
            'modern_asp_reference_literals': modern_asp_references,
            'eoip_excluded_verified': without_eoip, 'scratch_removed': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('romfs', type=Path)
    parser.add_argument('--with-wg2', action='store_true')
    parser.add_argument('--with-doh', action='store_true')
    parser.add_argument('--without-eoip', action='store_true')
    parser.add_argument('--without-zapret2', action='store_true')
    sqm = parser.add_mutually_exclusive_group()
    sqm.add_argument('--without-sqm', action='store_true')
    sqm.add_argument('--with-sqm', action='store_true')
    parser.add_argument('--vpn-protocol', action='append', choices=('wg', 'awg'), default=[])
    parser.add_argument('--classic-only', action='store_true')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--with-iot', action='store_true')
    args = parser.parse_args()
    if args.with_iot and not args.classic_only:
        parser.error('--with-iot requires --classic-only')
    result = check(args.image, args.romfs, not args.without_zapret2,
                   args.classic_only, args.without_sqm, args.with_sqm, args.vpn_protocol, args.without_eoip, args.with_doh, args.with_wg2, args.with_iot)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print('PASS final TRX selected content/modes equal verified ROMFS; scratch removed; runtime unverified')
