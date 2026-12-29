#!/bin/sh
# Render the development Main AP configuration from Classic 2.4 GHz settings.
set -eu
export LC_ALL=C

interface=${1:?nl80211 interface required}
case "$interface" in
    *[!a-zA-Z0-9_-]*|????????????????*) echo "Invalid Wi-Fi interface name" >&2; exit 1 ;;
esac

[ "$(nvram get rt_radio_x)" = 1 ] || exit 3
if [ "$(nvram get rt_guest_enable)" != 0 ]; then
    echo "The 4C development backend has no guest bridge integration" >&2
    exit 1
fi

ssid=$(nvram get rt_ssid)
channel=$(nvram get rt_channel)
country=$(nvram get rt_country_code)
hidden=$(nvram get rt_closed)
isolation=$(nvram get rt_ap_isolate)
auth=$(nvram get rt_auth_mode)
[ "${#ssid}" -ge 1 ] && [ "${#ssid}" -le 32 ] || exit 1
case "$channel" in [1-9]|1[0-3]) ;; *) echo "Select a fixed 2.4 GHz channel" >&2; exit 1 ;; esac
case "$country" in [A-Z][A-Z]) ;; *) echo "Select a regulatory country" >&2; exit 1 ;; esac
case "$hidden:$isolation" in [01]:[01]) ;; *) exit 1 ;; esac

case "$auth" in
    open) [ "$(nvram get rt_wep_x)" = 0 ] || exit 1 ;;
    psk)
        if [ "$(nvram get rt_wpa_mode)" != 2 ] || [ "$(nvram get rt_crypto)" != aes ]; then
            echo "The 4C development backend requires WPA2-PSK with AES" >&2
            exit 1
        fi
        key=$(nvram get rt_wpa_psk)
        case "$key" in *[![:print:]]*) exit 1 ;; esac
        if [ "${#key}" = 64 ]; then
            case "$key" in *[!0-9a-fA-F]*) exit 1 ;; esac
            key_field=wpa_psk
        elif [ "${#key}" -ge 8 ] && [ "${#key}" -le 63 ]; then
            key_field=wpa_passphrase
        else
            echo "Invalid WPA2 key length" >&2
            exit 1
        fi
        ;;
    *) echo "Unsupported Classic wireless authentication mode" >&2; exit 1 ;;
esac

ssid_hex=$(printf '%s' "$ssid" | od -An -v -tx1 | tr -d '[:space:]')
printf '%s\n' "interface=$interface" driver=nl80211 bridge=br0 "ssid2=$ssid_hex" \
    hw_mode=g "channel=$channel" "country_code=$country" ieee80211d=1 ieee80211n=1 \
    "ignore_broadcast_ssid=$hidden" "ap_isolate=$isolation"
if [ "$auth" = psk ]; then
    printf '%s\n' wpa=2 wpa_key_mgmt=WPA-PSK rsn_pairwise=CCMP "$key_field=$key"
fi
