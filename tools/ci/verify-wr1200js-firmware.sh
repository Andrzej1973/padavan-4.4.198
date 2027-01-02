#!/usr/bin/env bash
# Verify the compiled WR1200JS ROMFS, binaries, configuration and kernel modules.
# Keep GitHub Actions' default Bash failure behavior when invoked as a script.
set -e -o pipefail

cd padavan-4.4
source ../tools/ci-negative-checks.sh
kernel_release="$(awk '/^(VERSION|PATCHLEVEL|SUBLEVEL) =/ { v = v s $3; s = "." } END { print v }' trunk/linux-4.4.x/Makefile)"
test -d "trunk/romfs/lib/modules/$kernel_release"
python3 ../tools/prepare-autostart-log.py --check trunk/romfs/usr/bin/autostart.sh
python3 ../tools/prepare-remove-chinese-text.py . --verify-image
python3 ../tools/prepare-quiet-kernel-log.py . --check
python3 ../tools/prepare-firmware-recovery-note.py . --verify-image
grep -qx 'CONFIG_CCACHE=y' trunk/.config
test "$(readlink toolchain/toolchain-mipsel/lib/ccache/mipsel-linux-uclibc-gcc)" = /usr/bin/ccache
compiler="$(find "$PWD/toolchain/toolchain-mipsel" -path '*/bin/mipsel-linux-uclibc-gcc' -print -quit)"
test -n "$compiler"
export PATH="$(dirname "$compiler"):$PATH"
for radio in mt76x2 mt76x3; do
  module="trunk/linux-4.4.x/drivers/net/wireless/mediatek/${radio}_ap/${radio}_ap.ko"
  test -s "$module"
  "${compiler%gcc}nm" "$module" | grep -E '[[:space:]]wr_rssi_delete_entry$'
  grep -q 'case WR_RSSI_QUERY_OID:' "trunk/linux-4.4.x/drivers/net/wireless/mediatek/$radio/ap/ap_cfg.c"
done
python3 ../tools/verify-wifi-kvr-image.py . --nm "${compiler%gcc}nm" --output ../wifi-kvr-image.json
python3 ../tools/verify-wifi-5g-wnm-image.py . --nm "${compiler%gcc}nm" --output ../wifi-5g-wnm-image.json
python3 ../tools/verify-shared-service-versions.py trunk/romfs \
  --config ../.internal/firmware/boards/profiles/wr1200js.config --board WR1200JS \
  --output shared-service-versions.json
grep -a -F -q 'wr_rssi.json' trunk/romfs/usr/sbin/httpd
bash ../tools/connected-devices/check-rssi-kernel.sh trunk/linux-4.4.x "$compiler" ../rssi-kernel-probe
if ci_grep -x 'CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y' trunk/.config; then
  grep -qx 'CONFIG_MT7603E_BAND_STEERING_7603=y' trunk/linux-4.4.x/.config
  grep -qx 'CONFIG_RT_BAND_STEERING=y' trunk/linux-4.4.x/.config
  for binary in wr-band-steering wr-band-steering-ctl; do
    test -x "trunk/romfs/usr/sbin/$binary"
    readelf -h "trunk/romfs/usr/sbin/$binary" | grep -q 'Machine:.*MIPS'
  done
  grep -a -q '/usr/sbin/wr-band-steering' trunk/romfs/sbin/rc
  grep -a -q 'wr_bs_enable' trunk/romfs/lib/libshared.so
  grep -a -F -q 'Enabled module, requested offload [WAN]<->[LAN]' trunk/romfs/sbin/rc
  grep -a -F -q 'Owned daemon exited: clean=' trunk/romfs/sbin/rc
  grep -a -F -q 'Wi-Fi apply left steering disabled: requested=' trunk/romfs/sbin/rc
  grep -a -F -q 'Apply failed: state=' trunk/romfs/sbin/rc
  grep -a -F -q 'Boot profile write failed; wireless modules not loaded' trunk/romfs/sbin/rc
  grep -a -F -q 'Shutdown OFF acknowledgement unverified' trunk/romfs/sbin/rc
  python3 ../tools/band-steering/verify-package-closure.py trunk/romfs trunk/romfs \
    --production-image --output ../firmware-steering-closure.json
  python3 ../tools/band-steering/verify-package-closure.py trunk/romfs trunk/romfs \
    --production-image --binary sbin/rc --output ../firmware-steering-rc-closure.json
  python3 ../tools/band-steering/verify-status-image.py trunk/romfs \
    --output ../firmware-steering-status-image.json
else
  test ! -e trunk/romfs/usr/sbin/wr-band-steering
  test ! -e trunk/romfs/usr/sbin/wr-band-steering-ctl
fi
bash ../tools/check-ci-negative-checks.sh
python3 ../tools/shared-wifi/verify-ui-image.py trunk/romfs
python3 ../tools/connected-devices/verify-ui-image.py trunk/romfs
python3 ../tools/vpn-status/verify-image.py trunk/romfs
python3 ../tools/verify-shadowsocks-status-image.py trunk/romfs
test -x trunk/romfs/usr/sbin/httpd
readelf -h trunk/romfs/usr/sbin/httpd | grep -q 'Machine:.*MIPS'
grep -a -F -q 'Invalid shared Wi-Fi request. No settings were saved.' trunk/romfs/usr/sbin/httpd
grep -a -F -q 'Shared Wi-Fi changes require coordinated apply.' trunk/romfs/usr/sbin/httpd
grep -a -F -q 'wr_wifi_shared' trunk/romfs/lib/libshared.so
test ! -e trunk/romfs/usr/sbin/udpxy
test ! -e trunk/romfs/usr/bin/msd_lite
test ! -e trunk/romfs/etc_ro/msd_lite.conf
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_TTYD=y$' trunk/.config; then
  test -x trunk/romfs/usr/bin/ttyd
  test -x trunk/romfs/usr/bin/ttyd.sh
  readelf -h trunk/romfs/usr/bin/ttyd | grep -q 'Machine:.*MIPS'
  grep -q 'ttyd -- -W -i br0' trunk/romfs/usr/bin/ttyd.sh
fi
python3 ../.internal/firmware/overlay/padavan-4.4/scripts/set-nfs-kernel-options.py \
  ../.internal/firmware/boards/profiles/wr1200js.config trunk/linux-4.4.x/.config --verify
set -x
# Optional service selectors are checked below only when requested.
for option in OPENVPN RPL2TP SSWAN; do
  require_exit_status 1 grep -E "^CONFIG_FIRMWARE_INCLUDE_${option}=(y|m)$" trunk/.config
done
for path in usr/sbin/pptpd usr/sbin/xl2tpd usr/sbin/openvpn usr/lib/pppd/pptp.so usr/lib/pppd/pppol2tp.so; do
  test ! -e "trunk/romfs/$path"
done
grep -q '^CONFIG_FIRMWARE_ENABLE_USB=y$' trunk/.config
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_NDISC6_RDISC6=y$' trunk/.config; then
  grep -q '^CONFIG_FIRMWARE_ENABLE_IPV6=y$' trunk/.config
  for tool in ndisc6 rdisc6; do
    test -x "trunk/romfs/usr/bin/$tool"
    readelf -h "trunk/romfs/usr/bin/$tool" | grep -q 'Machine:.*MIPS'
  done
fi
for media in 'UVC USB_VIDEO_CLASS uvcvideo.ko' 'AUDIO SND_USB_AUDIO snd-usb-audio.ko'; do
  read -r feature symbol module <<< "$media"
  media_module="$(find "trunk/romfs/lib/modules/$kernel_release" -type f -name "$module" -print -quit)"
  if ci_grep -qx 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/.config &&
     ci_grep -qx "CONFIG_FIRMWARE_INCLUDE_${feature}=y" trunk/.config; then
    grep -qx "CONFIG_${symbol}=m" trunk/linux-4.4.x/.config
    test -s "$media_module"
  else
    require_exit_status 1 grep -Eq "^CONFIG_${symbol}=(y|m)$" trunk/linux-4.4.x/.config
    test -z "$media_module"
  fi
done
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_QRENCODE=y$' trunk/.config; then
  test -x trunk/romfs/usr/bin/qrencode
  readelf -h trunk/romfs/usr/bin/qrencode | grep -q 'Machine:.*MIPS'
  python3 ../tools/verify-wifi-qr-image.py trunk/romfs \
    --output ../wifi-qr-image.json
fi
if ci_grep -x 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/.config; then
  test -x trunk/romfs/usr/bin/usb-wan-probe-lease.sh
  test -x trunk/romfs/usr/bin/usb-wan-probe-ppp-up
  test -x trunk/romfs/usr/bin/usb-wan-probe-ppp-down
  grep -Fq 'ModemPrioItem3' trunk/romfs/www/device-map/internet.asp
  grep -q '^ModemPrioItem3=' trunk/romfs/www/EN.dict
fi
if ci_grep -x 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/.config &&
   ci_grep -F 'DEVICE_ATTR_RW(raw_ip)' trunk/linux-4.4.x/drivers/net/usb/qmi_wwan.c; then
  test -x trunk/romfs/bin/uqmi
  for command in set-data-format wda-set-data-format wda-get-data-format get-current-settings; do
    grep -aFq -- "$command" trunk/romfs/bin/uqmi
  done
  grep -aFq 'PADAVAN_IPV4 ' trunk/romfs/bin/uqmi
  grep -aFq 'PADAVAN_RAW_IP' trunk/romfs/bin/uqmi
  mapfile -t qmi_modules < <(find trunk/romfs/lib/modules -name qmi_wwan.ko -type f)
  test "${#qmi_modules[@]}" -eq 1
  for product in 0800 0801; do
    modinfo -F alias "${qmi_modules[0]}" | grep -Fi "v2c7cp${product}" >/dev/null
  done
fi
if ci_grep -qx 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/.config &&
   ci_grep -qx 'CONFIG_FIRMWARE_INCLUDE_HID=y' trunk/.config; then
  for symbol in INPUT HID HID_GENERIC USB_HID; do
    grep -qx "CONFIG_${symbol}=y" trunk/linux-4.4.x/.config
  done
else
  require_exit_status 1 grep -Eq '^CONFIG_USB_HID=(y|m)$' trunk/linux-4.4.x/.config
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_SSWAN=y$' ../.internal/firmware/boards/profiles/wr1200js.config; then
  grep -q '^CONFIG_FIRMWARE_INCLUDE_SSWAN=y$' trunk/.config
else
  require_exit_status 1 grep -E '^CONFIG_FIRMWARE_INCLUDE_SSWAN=(y|m)$' trunk/.config
  for binary in usr/sbin/ipsec usr/libexec/ipsec/charon usr/libexec/ipsec/starter usr/libexec/ipsec/stroke; do
    test ! -e "trunk/romfs/$binary"
  done
  test ! -e trunk/romfs/usr/lib/ipsec/libstrongswan.so.0
  test ! -e trunk/romfs/usr/lib/ipsec/libcharon.so.0
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS=y$' trunk/.config; then
  for client in ss-local ss-redir; do
    test -x "trunk/romfs/usr/bin/$client"
    readelf -h "trunk/romfs/usr/bin/$client" | grep -q 'Machine:.*MIPS'
  done
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_SSSERVER=y$' trunk/.config; then
  test -x trunk/romfs/usr/bin/ss-server
  readelf -h trunk/romfs/usr/bin/ss-server | grep -q 'Machine:.*MIPS'
else
  test ! -e trunk/romfs/usr/bin/ss-server
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_ZEROTIER=y$' trunk/.config; then
  test -x trunk/romfs/usr/bin/zerotier-one
  test -x trunk/romfs/usr/bin/zerotier-cli
fi
for symbol in PPTP PPPOL2TP PPPOLAC L2TP L2TP_V3 NF_CONNTRACK_PPTP NF_NAT_PPTP NETFILTER_XT_MATCH_L2TP; do
  require_exit_status 1 grep -E "^CONFIG_${symbol}=(y|m)$" trunk/linux-4.4.x/.config
done
grep -Eq '^CONFIG_PPPOE=(y|m)$' trunk/linux-4.4.x/.config
grep -qx 'CONFIG_NF_CT_PROTO_GRE=m' trunk/linux-4.4.x/.config
gre_module="$(find "trunk/romfs/lib/modules/$kernel_release" -type f -name nf_conntrack_proto_gre.ko -print -quit)"
test -s "$gre_module"
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_IMQ=y$' trunk/.config; then
  grep -q '^CONFIG_IMQ=m$' trunk/linux-4.4.x/.config
  grep -q '^CONFIG_NETFILTER_XT_TARGET_IMQ=m$' trunk/linux-4.4.x/.config
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_IFB=y$' trunk/.config; then
  grep -q '^CONFIG_IFB=m$' trunk/linux-4.4.x/.config
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_ZRAM=y$' trunk/.config; then
  grep -q '^CONFIG_ZRAM=m$' trunk/linux-4.4.x/.config
  grep -q '^CONFIG_ZSMALLOC=y$' trunk/linux-4.4.x/.config
  test -n "$(find trunk/romfs/lib/modules -name zram.ko -print -quit)"
  grep -q 'name="zram_enable"' trunk/romfs/www/Advanced_System_Content.asp
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_IPSET=y$' trunk/.config; then
  grep -q '^CONFIG_IP_SET=m$' trunk/linux-4.4.x/.config
fi
if ci_grep -qx 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/.config; then
  grep -q '^CONFIG_USB_STORAGE=m$' trunk/linux-4.4.x/.config
  grep -q '^CONFIG_USB_XHCI_MTK=m$' trunk/linux-4.4.x/.config
  test -n "$(find trunk/romfs/lib/modules -name xhci-hcd.ko -print -quit)"
  test -n "$(find trunk/romfs/lib/modules -name xhci-mtk.ko -print -quit)"
  # automount.sh loads these; ntfs-3g needs FUSE.
  if ci_grep '^CONFIG_FIRMWARE_ENABLE_EXT4=y$' trunk/.config; then
    grep -q '^CONFIG_EXT4_FS=m$' trunk/linux-4.4.x/.config
    test -n "$(find trunk/romfs/lib/modules -name ext4.ko -print -quit)"
  fi
  if ci_grep '^CONFIG_FIRMWARE_ENABLE_FAT=y$' trunk/.config; then
    grep -q '^CONFIG_VFAT_FS=m$' trunk/linux-4.4.x/.config
    test -n "$(find trunk/romfs/lib/modules -name vfat.ko -print -quit)"
  fi
  if ci_grep '^CONFIG_FIRMWARE_ENABLE_EXFAT=y$' trunk/.config; then
    grep -q '^CONFIG_EXFAT_FS=m$' trunk/linux-4.4.x/.config
    test -n "$(find trunk/romfs/lib/modules -name exfat.ko -print -quit)"
  fi
  if ci_grep '^CONFIG_FIRMWARE_INCLUDE_NTFS_3G=y$' trunk/.config; then
    grep -q '^CONFIG_FUSE_FS=y$' trunk/linux-4.4.x/.config
  fi
fi
grep -q '^CONFIG_OD=y$' trunk/user/busybox/busybox-1.24.x/.config
grep -q '^# CONFIG_DESKTOP is not set$' trunk/user/busybox/busybox-1.24.x/.config
test -L trunk/romfs/usr/bin/od
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_USBIP=y$' trunk/.config; then
  grep -q '^CONFIG_HEXDUMP=y$' trunk/user/busybox/busybox-1.24.x/.config
  test -L trunk/romfs/usr/bin/hexdump
  for symbol in USBIP_CORE USBIP_HOST USBIP_VHCI_HCD; do
    grep -q "^CONFIG_$symbol=m$" trunk/linux-4.4.x/.config
  done
  for module in usbip-core usbip-host vhci-hcd; do
    test -n "$(find trunk/romfs/lib/modules -name "$module.ko" -print -quit)"
  done
  usbip_dir=kernel/drivers/usb/usbip
  modules_dep="trunk/romfs/lib/modules/$kernel_release/modules.dep"
  for module in usbip-host vhci-hcd; do
    awk -v module="$usbip_dir/$module.ko:" -v core="$usbip_dir/usbip-core.ko" '
      $1 == module { for (i = 2; i <= NF; i++) if ($i == core) found = 1 }
      END { exit !found }
    ' "$modules_dep"
  done
  for tool in usbip usbipd; do
    test -x "trunk/romfs/sbin/$tool"
    readelf -h "trunk/romfs/sbin/$tool" | grep -q 'Machine:.*MIPS'
  done
  test -s trunk/romfs/lib/libudev.so.1
  grep -q 'wr_usbip_state' trunk/romfs/www/Advanced_Printer_others.asp
  grep -q '^WRUSBIPTitle=' trunk/romfs/www/EN.dict
  grep -q '^WRUSBIPTitle=' trunk/romfs/www/UK.dict
  grep -q '^WRUSBIPTitle=' trunk/romfs/www/RU.dict
  grep -a -q 'wr_usbip_state' trunk/romfs/usr/sbin/httpd
  test -x trunk/romfs/usr/sbin/wr-usbip
  grep -q 'name="usbip_enable"' trunk/romfs/www/Advanced_Printer_others.asp
  grep -q 'wrUSBIPInventoryRefresh' trunk/romfs/www/Advanced_Printer_others.asp
  grep -a -q 'wr_usbip_inventory' trunk/romfs/usr/sbin/httpd
  grep -a -q 'wr_usbip_action.cgi' trunk/romfs/usr/sbin/httpd
  grep -q 'wrUSBIPActionSubmit' trunk/romfs/www/Advanced_Printer_others.asp
  for dictionary in EN.dict UK.dict RU.dict; do
    grep -q '^WRUSBIPActionUnknown=' "trunk/romfs/www/$dictionary"
  done
  for dictionary in EN.dict UK.dict RU.dict; do
    grep -q '^WRUSBIPEnableNote=' "trunk/romfs/www/$dictionary"
  done
  test -r trunk/romfs/usr/libexec/wr-usbip/firewall-policy.sh
  cmp ../tools/usbip/service.sh trunk/romfs/usr/sbin/wr-usbip
  cmp ../tools/usbip/firewall-policy.sh trunk/romfs/usr/libexec/wr-usbip/firewall-policy.sh
  cmp ../tools/usbip/device-policy.sh trunk/romfs/usr/libexec/wr-usbip/device-policy.sh
  cmp ../tools/usbip/device-action.sh trunk/romfs/usr/libexec/wr-usbip/device-action.sh
  cmp ../tools/usbip/restore.sh trunk/romfs/usr/libexec/wr-usbip/restore.sh
  test -x trunk/romfs/usr/libexec/wr-usbip/export-table
  readelf -h trunk/romfs/usr/libexec/wr-usbip/export-table | grep -q 'Machine:.*MIPS'
  python3 ../.internal/firmware/overlay/padavan-4.4/scripts/verify-usbip-elf.py \
    trunk/romfs ../usbip-elf-dependencies.json
  usbip_version="$(timeout 15s qemu-mipsel-static -L trunk/romfs trunk/romfs/sbin/usbip version)"
  usbipd_version="$(timeout 15s qemu-mipsel-static -L trunk/romfs trunk/romfs/sbin/usbipd --version)"
  grep -Eq '^usbip [(]usbip-utils [^)]{1,32}[)]$' <<< "$usbip_version"
  grep -Eq '^usbipd [(]usbip-utils [^)]{1,32}[)]$' <<< "$usbipd_version"
  printf '%s\n' "$usbip_version" "$usbipd_version"
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y$' trunk/.config; then
  for page in vpncli.asp vpnsrv.asp; do
    test -s "trunk/romfs/www/$page"
    grep -q 'found_app_awg' "trunk/romfs/www/$page"
  done
  grep -q '^CONFIG_AMNEZIAWG=m$' trunk/linux-4.4.x/.config
  awg_module="$(find trunk/romfs/lib/modules -name amneziawg.ko -print -quit)"
  test -n "$awg_module"
  modinfo -F vermagic "$awg_module" | grep -q "^$kernel_release"
  test -x trunk/romfs/usr/bin/awg
  grep -q 'name="vpnc_wg_protocol"' trunk/romfs/www/vpncli.asp
  grep -q 'name="vpns_wg_protocol"' trunk/romfs/www/vpnsrv.asp
  grep -aq 'vpnc_wg_protocol' trunk/romfs/usr/sbin/httpd
  grep -aq 'vpns_wg_protocol' trunk/romfs/usr/sbin/httpd
  grep -q '<% wr_vpn_profile_rows(); %>' trunk/romfs/www/vpncli.asp
  grep -q 'wr_vpn_action.cgi' trunk/romfs/www/vpncli.asp
  grep -aq 'wr_vpn_profile_rows' trunk/romfs/usr/sbin/httpd
  grep -aq 'wr_vpn_action.cgi' trunk/romfs/usr/sbin/httpd
  grep -q 'wr_vpn_create.cgi' trunk/romfs/www/vpncli.asp
  grep -aq 'wr_vpn_create.cgi' trunk/romfs/usr/sbin/httpd
  grep -aq 'wr_vpn_edit.cgi' trunk/romfs/usr/sbin/httpd
  grep -q 'wr_vpn_edit.cgi' trunk/romfs/www/vpncli.asp
  grep -q 'id="wr_vpn_editor"' trunk/romfs/www/vpncli.asp
  grep -q 'id="wr_vpn_refresh"' trunk/romfs/www/vpncli.asp
  for dictionary in EN.dict UK.dict RU.dict; do
    grep -q '^WRVPN_EDIT_HELP=' "trunk/romfs/www/$dictionary"
    grep -q '^WRVPN_STORAGE_HELP=' "trunk/romfs/www/$dictionary"
  done
  grep -aq 'wr_vpn_profile_observation' trunk/romfs/usr/sbin/httpd
  python3 ../tools/vpn-profiles/prepare-storage-permissions.py . --verify-image
  python3 ../tools/prepare-service-toggle-colors.py . --verify-image
  grep -q '/wifi-qrcode-renderer.js' trunk/romfs/www/vpnsrv.asp
  require_exit_status 1 grep '/qrcode.min.js' trunk/romfs/www/vpnsrv.asp
  grep -q 'wrVPNQrPayload' trunk/romfs/www/vpnsrv.asp
  grep -q 'name="vpns_awg_jc"' trunk/romfs/www/vpnsrv.asp
  for field in jc jmin jmax s1 s2 h1 h2 h3 h4; do
    grep -aq "vpns_awg_${field}" trunk/romfs/usr/sbin/httpd
  done
  cmp ../tools/wifi-qrcode-renderer.js trunk/romfs/www/wifi-qrcode-renderer.js
  grep -q '^wg_awg_options()' trunk/romfs/usr/bin/wgs.sh
  test -x trunk/romfs/usr/bin/wg-standard
  test -x trunk/romfs/usr/bin/awg
  readelf -h trunk/romfs/usr/bin/wg-standard | grep -q 'Machine:.*MIPS'
  require_exit_status 1 cmp -s trunk/romfs/usr/bin/wg-standard trunk/romfs/usr/bin/awg
  test -x trunk/romfs/usr/bin/wgc.sh
  test -x trunk/romfs/usr/bin/wgs.sh
  test -x trunk/romfs/usr/bin/wg2-server.sh
  cmp ../.internal/firmware/overlay/padavan-4.4/trunk/user/amneziawg/wg2-server.sh trunk/romfs/usr/bin/wg2-server.sh
  grep -q 'id="wg2_server_panel"' trunk/romfs/www/vpnsrv.asp
  grep -q 'new WRWifiQRCode(qr,' trunk/romfs/www/vpnsrv.asp
  for action in ApplyWG2Server WG2ServerStatus WG2PeerExportInfo; do
    grep -aq "$action" trunk/romfs/usr/sbin/httpd
  done
  for marker in apply_wg2_server WR_WG2_FORWARD WR_WG2_SNAT; do
    grep -aq "$marker" trunk/romfs/sbin/rc
  done
  test -L trunk/romfs/sbin/update_resolvconf
  require_exit_status 1 grep '/lib/modules/3.4.113/' trunk/romfs/usr/bin/wgc.sh
  require_exit_status 1 grep '/lib/modules/3.4.113/' trunk/romfs/usr/bin/wgs.sh
  readelf -h trunk/romfs/usr/bin/awg | grep -q 'Machine:.*MIPS'
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_OPENSSL_35=y$' trunk/.config; then
  test -s trunk/romfs/lib/libssl.so.3
  test -s trunk/romfs/lib/libcrypto.so.3
  test -s trunk/romfs/lib/libatomic.so.1
  grep -q '^SRC_NAME = openssl-3.5.10$' trunk/libs/libssl/3.5/Makefile
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_QUIC=y$' trunk/.config; then
  grep -q '^#define USE_NGTCP2 1$' trunk/libs/libcurl/curl-8.24.0/lib/curl_config.h
  grep -q '^#define USE_NGHTTP3 1$' trunk/libs/libcurl/curl-8.24.0/lib/curl_config.h
  test -x trunk/romfs/usr/bin/curl
  readelf -h trunk/romfs/usr/bin/curl | grep -q 'Machine:.*MIPS'
  python3 ../.internal/firmware/overlay/padavan-4.4/scripts/verify-curl-elf.py \
    trunk/romfs ../curl-elf-dependencies.json
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_TPROXY=y$' trunk/.config; then
  grep -q '^CONFIG_NETFILTER_XT_TARGET_TPROXY=m$' trunk/linux-4.4.x/.config
  tproxy_module="$(find trunk/romfs/lib/modules -name xt_TPROXY.ko -print -quit)"
  test -n "$tproxy_module"
  modinfo -F vermagic "$tproxy_module" | grep -q "^$kernel_release"
  readelf -h "$tproxy_module" | grep -q 'Machine:.*MIPS'
  test -x trunk/romfs/bin/xtables-multi
  grep -a -q TPROXY trunk/romfs/bin/xtables-multi
  test -s trunk/user/iptables/iptables-1.8.7/extensions/libxt_TPROXY.o
  test -s trunk/user/iptables/iptables-1.8.7/extensions/libxt_socket.o
fi
if ci_grep -qx 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/.config &&
   ci_grep -qx 'CONFIG_FIRMWARE_INCLUDE_FS_TOOLS=y' trunk/.config; then
  if ci_grep -E '^CONFIG_FIRMWARE_ENABLE_EXT[234]=y$' trunk/.config; then
    for utility in e2fsck badblocks e2undo mke2fs tune2fs; do
      test -x "trunk/romfs/sbin/$utility"
      readelf -h "trunk/romfs/sbin/$utility" | grep -q 'Machine:.*MIPS'
    done
  fi
  if ci_grep -E '^CONFIG_FIRMWARE_ENABLE_(FAT|EXFAT)=y$' trunk/.config; then
    test -x trunk/romfs/sbin/dosfsck
    readelf -h trunk/romfs/sbin/dosfsck | grep -q 'Machine:.*MIPS'
  fi
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_LUA=y$' trunk/.config; then
  test -x trunk/romfs/usr/bin/lua
  readelf -h trunk/romfs/usr/bin/lua | grep -q 'Machine:.*MIPS'
  test -s trunk/romfs/lib/liblua.so.5.1.5
  readelf -h trunk/romfs/lib/liblua.so.5.1.5 | grep -q 'Machine:.*MIPS'
  test -s trunk/romfs/etc_ro/lua/5.1/lib/cjson.so
  test -s trunk/romfs/etc_ro/lua/5.1/lib/nixio.so
fi
# Inclusion follows the exact checked-out profile; runtime defaults OFF.
# Historical verification can still select an older SQM-excluded profile.
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_SQM=y$' trunk/.config; then
  grep -q '^CONFIG_NET_SCH_CAKE=m$' trunk/linux-4.4.x/.config
  grep -q '{ "sqm_enable", "0" }' trunk/user/shared/defaults.c
  cake_module="$(find trunk/romfs/lib/modules -name sch_cake.ko -print -quit)"
  test -n "$cake_module"
  modinfo -F vermagic "$cake_module" | grep -q "^$kernel_release"
  test -x trunk/romfs/bin/tc
  readelf -h trunk/romfs/bin/tc | grep -q 'Machine:.*MIPS'
  grep -a -q 'ack-filter' trunk/romfs/bin/tc
  test -x trunk/romfs/usr/lib/sqm/run.sh
  sh -n trunk/romfs/usr/lib/sqm/run.sh
  grep -q 'valid_rate' trunk/romfs/usr/lib/sqm/run.sh
  require_exit_status 1 grep 'nvram commit' trunk/romfs/usr/lib/sqm/run.sh
  require_exit_status 1 grep 'hwqos.sh' trunk/romfs/usr/lib/sqm/run.sh
  grep -q 'SQM_CAKE_Enable' trunk/romfs/www/Advanced_SQM.asp
  grep -q '^SQM_CAKE_Enable=' trunk/romfs/www/EN.dict
  for language in UK RU; do
    if ci_grep "^CONFIG_FIRMWARE_INCLUDE_LANG_${language}=y$" trunk/.config; then
      grep -q '^SQM_CAKE_Enable=' "trunk/romfs/www/$language.dict"
    fi
  done
  grep -a -q 'wr1200js-sqm.lock' trunk/romfs/sbin/rc
  python3 ../tools/verify-cake-image.py . --report ../cake-image-checks.json
else
  # An SQM-excluded profile must omit the module, service and Classic control.
  test ! -e trunk/romfs/usr/lib/sqm/run.sh
  test ! -e trunk/romfs/www/Advanced_SQM.asp
  require_exit_status 1 grep -E '^CONFIG_NET_SCH_CAKE=(y|m)$' trunk/linux-4.4.x/.config
  cake_module="$(find trunk/romfs/lib/modules -name sch_cake.ko -print -quit)"
  test -z "$cake_module"
fi
if ci_grep '^CONFIG_FIRMWARE_ENABLE_DNSMASQ_REGEX=y$' trunk/.config; then
  test -x trunk/romfs/usr/sbin/dnsmasq
  readelf -h trunk/romfs/usr/sbin/dnsmasq | grep -q 'Machine:.*MIPS'
  readelf -d trunk/romfs/usr/sbin/dnsmasq | grep -q 'Shared library:.*libpcre'
  find trunk/romfs/lib -name 'libpcre.so.*' -type f | grep -q .
  grep -a -q 'regex' trunk/romfs/usr/sbin/dnsmasq
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_EOIP=y$' trunk/.config; then
  eoip_module="$(find trunk/romfs/lib/modules -name eoip.ko -print -quit)"
  test -n "$eoip_module"
  modinfo -F vermagic "$eoip_module" | grep -q "^$kernel_release"
  test -x trunk/romfs/usr/bin/eoip-ctl
  readelf -h trunk/romfs/usr/bin/eoip-ctl | grep -q 'Machine:.*MIPS'
  grep -a -q 'remove name' trunk/romfs/usr/bin/eoip-ctl
  grep -a -q 'owned-remove' trunk/romfs/usr/bin/eoip-ctl
  test -x trunk/romfs/usr/bin/eoip-service
  readelf -h trunk/romfs/usr/bin/eoip-service | grep -q 'Machine:.*MIPS'
  readelf -l trunk/romfs/usr/bin/eoip-service | grep -q '/lib/ld-uClibc.so.0'
  grep -a -q 'boot-table' trunk/romfs/usr/bin/eoip-service
  grep -a -q 'boot-stored' trunk/romfs/usr/bin/eoip-service
  readelf -d trunk/romfs/usr/bin/eoip-service | grep -q 'Shared library:.*libshared'
  test -x trunk/romfs/usr/bin/wr-eoip-boot
  cmp ../tools/eoip/boot.sh trunk/romfs/usr/bin/wr-eoip-boot
  test -s trunk/romfs/www/Advanced_Services_EoIP.asp
  cmp ../tools/eoip/status-view.js trunk/romfs/www/bootstrap/js/wr-eoip-status.js
  cmp ../tools/eoip/settings-editor.js trunk/romfs/www/bootstrap/js/wr-eoip-editor.js
  grep -q 'wr_eoip_status' trunk/romfs/www/Advanced_Services_EoIP.asp
  grep -q 'Advanced_Services_EoIP.asp' trunk/romfs/www/Advanced_Services_Content.asp
  grep -q '^WREOIPTitle=' trunk/romfs/www/UK.dict
  grep -q '^WREOIPTitle=' trunk/romfs/www/RU.dict
  grep -q '"eoip_enable", "0"' trunk/user/shared/defaults.c
  grep -q '"eoip_slot7_autostart", "0"' trunk/user/shared/defaults.c
  grep -q 'eval("/usr/bin/wr-eoip-boot", "boot")' trunk/user/rc/services.c
  grep -q 'eval("/usr/bin/wr-eoip-boot", "stop")' trunk/user/rc/services.c
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_VENDOR_LOGO=y$' trunk/.config; then
  cmp trunk/user/www/logo/padavan.png trunk/romfs/www/bootstrap/img/logo.png
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_DDNS_SSL=y$' trunk/.config; then
  grep -q '^CONFIG_FIRMWARE_INCLUDE_CURL=y$' trunk/.config
  grep -q '^CONFIG_FIRMWARE_INCLUDE_OPENSSL_35=y$' trunk/.config
  test -x trunk/romfs/usr/bin/curl
  test -s trunk/romfs/lib/libcrypto.so.3
fi
python3 ../tools/services-nav/prepare-unified-nav.py trunk/romfs \
  --config trunk/.config --verify-image --exclude-service watchdog_cpu
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_IPSET=y$' trunk/.config; then
  test -x trunk/romfs/sbin/ipset
  test -x trunk/romfs/usr/bin/curl
  for action in apply refresh watch; do
    test -x "trunk/romfs/usr/sbin/wr-classic-ipset-$action"
  done
  test -s trunk/romfs/www/Advanced_Services_IPSet.asp
  grep -Fq 'wr_classic_ipset_result();' trunk/romfs/www/Advanced_Services_IPSet.asp
  grep -aFq 'wr_classic_ipset_state' trunk/romfs/usr/sbin/httpd
  grep -aFq 'wr_classic_ipset_result' trunk/romfs/usr/sbin/httpd
  grep -aFq '/usr/sbin/wr-classic-ipset-watch' trunk/romfs/sbin/rc
fi
python3 ../tools/prepare-shadowsocks-localization.py trunk/romfs --verify-image
if ci_grep -qx 'CONFIG_FIRMWARE_INCLUDE_DDNS_SSL=y' trunk/.config; then
  python3 ../.internal/firmware/overlay/padavan-4.4/scripts/verify-ddns-elf.py \
    trunk/romfs ../ddns-elf-dependencies.json
fi
grep -a -q 'YouHua WR1200JS' trunk/linux-4.4.x/vmlinux
cp trunk/.config ../firmware-effective.config
cp trunk/linux-4.4.x/.config ../kernel-effective.config
cp ../.internal/firmware/boards/profiles/wr1200js.config ../firmware-requested.config
python3 ../tools/wifi-capabilities/apply-board-capabilities.py . \
  --manifest ../tools/wifi-capabilities/boards/wr1200js.json \
  --verify-image --report ../wifi-capability-report.json
shopt -s nullglob
images=(trunk/images/*.trx)
(("${#images[@]}" > 0))
for image in "${images[@]}"; do
  test -s "$image"
  size="$(stat -c %s "$image")"
  max_size=$((0xf70000))
  if ((size > max_size)); then
    echo "Firmware image exceeds the WR1200JS 0xF70000 partition."
    exit 1
  fi
  sha256sum "$image"
done
