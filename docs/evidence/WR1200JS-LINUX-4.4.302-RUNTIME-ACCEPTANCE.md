# WR1200JS runtime acceptance snapshot — Linux 4.4.302

## Device identity and provenance

The approved read-only SSH helper authenticated over WG2 with strict host-key checking. The device reported WR1200JS, MIPS, Linux 4.4.302 #1 SMP, built on 2026-12-25 at 16:08:46 UTC. NVRAM reported firmver=4.4.46.9; buildno and extendno were empty. These values establish the running kernel version, but do not identify a firmware package. Match the following runtime files against the candidate image before claiming acceptance of a specific build:

| Runtime file | SHA-256 |
| --- | --- |
| /sbin/rc | 91586c646d5b8b5997a7a573803ff77141edfcf496c95d5b140b9df1904222cc |
| /usr/sbin/httpd | 8c5bd485e420940effe4b3e69cb2bc2e0a0f1a9f75d0bfd4bea799b193f052e6 |
| /www/classic-iot-config.js | 72cc8d7ea16905eecc743e80f5a904b023b41d636ba98893a856957a7c9b5da1 |

## Observations

- Uptime 13 h 52 min. Load averages 0.02, 0.01 and 0.01. These are load averages, not CPU utilization percentages.
- The system log contains a Band Steering startup message. The observed apply state was 5. This does not demonstrate steering of a connected client.
- ra2 was present and down. ra1 was down. No client association, DHCP, isolation, password change or reboot persistence was tested.
- The DNS ownership, VPN runtime and WebUI listener probes completed with exit code 0. This verifies collection only. End-to-end DNS, VPN and HTTP behavior was not tested.
- The syslog tail and reboot log probes completed. The syslog tail contained an inadyn DDNS server rejection (error 48). No kernel panic, oops, segmentation fault or out-of-memory line matched in that tail. The retained tail does not represent every historical log entry.

Acceptance is limited to authenticated access, device identity and the runtime observations above. Exact package identity and full functional acceptance remain open. Raw logs remain local because they can contain network and client identifiers. No settings were changed.