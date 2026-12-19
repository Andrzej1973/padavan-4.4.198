# Mi Mini R1CM printing source audit

Baseline SDK: `c25283e915a2a00a763774dd255b14aff997285e`.
Mi Mini diagnostic branch base: `59b78c8e`.

| Path | Source evidence | Mi Mini acceptance |
| --- | --- | --- |
| USB printer class | Diagnostic kernel compiles usblp. Stock RC scans `/dev/usb/lp0` through `lp9`. | Device enumeration and reconnect NOT RUN |
| RAW TCP 9100 | SDK builds p910nd with USB printing. `services_usb.c` gates startup on `rawd_enable`, supports bidirectional mode, and passes a device path. | Target image and client tests NOT RUN |
| LPR TCP 515 | Candidate enables LPRD. SDK maps it to LPRng. Stock RC gates startup on `lprd_enable`. LPRng supports a queue targeting a local device or a TCP RAW endpoint. | Queue configuration and Windows/Linux jobs NOT RUN |
| USB over Ethernet | Stock RC has an independent U2EC switch. The reference selector is enabled, while the candidate selector is disabled. | Compatibility and size decision pending |
| Hotplug hook | Stock RC checks `/opt/bin/on_hotplug_printer.sh` and calls it with the discovered device when requested. | Stock behavior and detach NOT RUN |

## Shared printer ownership

Stock RC can start p910nd, LPRng and U2EC during the same printer scan.
p910nd acquires a per-printer POSIX write lock under `/var/lock`. Nothing
in the RC startup path establishes that LPRng or U2EC takes that lock.
The scan also passes instance 0 for every discovered device. Both facts
need explicit handling before concurrent printing can be accepted.

An implementation candidate is to route the LPRng queue through a local
RAW writer so both protocols share that writer's device lock. The LPR-only
configuration must still have a local writer when the LAN RAW listener is
disabled. U2EC needs a separate compatibility decision. Check both
address families and keep WAN access closed for TCP 9100 and TCP 515.

For the next implementation step, trace the generated Padavan printcap,
firewall rules, hotplug stop/start paths and Classic settings against
the exact MT7620A build. Then measure queue storage and test two queued
jobs, detach during a job, reconnect, and management access. Full image
build, runtime printing and physical tests are NOT RUN.

## Status 2026-12-19

The image now carries p910nd and LPRD. LPR answers a busy printer with ACK_RETRY, and the printer ports are LAN-only. The printer page lists network printers found on the LAN. Two-client jobs, detach during a job and reconnect on a real printer remain NOT RUN. See [mi-mini-port-status.md](mi-mini-port-status.md#network-printer-inventory-2026-12-19).
