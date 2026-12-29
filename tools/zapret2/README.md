# Zapret2 integration

This directory builds and packages the pinned `bol-van/zapret2` snapshot for
WR1200JS and prepares its Classic WebUI control.

## Firmware contents

With `CONFIG_FIRMWARE_INCLUDE_ZAPRET2=y` the ROMFS contains:

- `/usr/sbin/nfqws2` — MIPS packet processor with Lua, zlib and netfilter
  dependencies embedded; the only dynamic dependency is the target
  `libc.so.0`;
- `/usr/sbin/zapret2` — explicit lifecycle wrapper;
- `/usr/share/zapret2/zapret-lib.lua`;
- `/usr/share/zapret2/zapret-antidpi.lua`;
- `/usr/share/zapret2/zapret-auto.lua`;
- `/usr/share/licenses/zapret2/LICENSE.txt`.

`nfqws2` contains Lua 5.1 of the SDK. Upstream `zapret-lib.lua` uses `goto`,
which Lua 5.1 does not have, so the vendored copy is
[changed](../../docs/ZAPRET2-SOURCE-BASE.md). `prepare-package.py` refuses Lua
files with `goto`. `check-image.sh ROMFS KERNEL_CONFIG` starts the finished
program under QEMU with every built-in strategy.

The runtime default is `zapret2_enable=0`. The WebUI field stores
`/etc/storage/zapret2.args`. The service rejects an empty strategy, missing Lua
support, an unavailable WAN interface or a strategy larger than 8192 bytes.

## Lifecycle

The wrapper supports:

```text
/usr/sbin/zapret2 start
/usr/sbin/zapret2 stop
/usr/sbin/zapret2 restart
/usr/sbin/zapret2 status
/usr/sbin/zapret2 rules
```

It owns a singleton `nfqws2` process, the `ZAPRET2` mangle chain and queue 200.
TCP/UDP rules use `--queue-bypass`. Private destinations return before the
queue. Daemon output is suppressed and no `LOG` rule is installed.

The stored PID is checked against `/proc/<pid>/cmdline`; stale or unrelated
PIDs are not killed. Process scans suppress exit-race noise.

## WebUI state

**Administration → Services** shows the saved request separately from:

- `nfqws2` process;
- complete TCP/UDP NFQUEUE chain;
- strategy-file readiness.

The “process, strategy and rules present” state does not verify blocking
effectiveness, routing or management access. Apply reuses Padavan's firewall
event and reapplies Zapret2 after the firewall is rebuilt.

## Built-in strategies

Profiles 5–9 are adapted from niLabSent/padavan-ng revision
`c29b12da69b1593a6e8cf65cd43767fc99bb6386`, under
`trunk/user/zapret/config/strategy2`. The wrapper uses the Classic domain
and exclusion lists for every profile, and the bundled payload files come
from the pinned Zapret2 source. A built-in strategy requires a domain list.
Saved custom strategy 0 and slots 1–10 use the existing storage paths.

## Strategy boundary

The textarea accepts arguments passed directly to `nfqws2`; it is not a shell
script. The service adds queue number 200 and all three pinned Lua init files.
Strategy behavior remains provider-, network- and protocol-specific and must be
tested with a recovery path available.

## Nilabsent compatibility review

The Padavan integration was reviewed at [c06078e](https://github.com/nilabsent/padavan-ng/tree/c06078e6bb0ad104407052f1841b61369a63b0fb/trunk/user/zapret)
against the preset donor revision above and our Linux 4.4.302 Builder.
The last Zapret-related donor update was [fdcd4fe](https://github.com/nilabsent/padavan-ng/commit/fdcd4fe486344d664ab5d3c90ca3ba42826acdf9).
The [watcher run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52238756970)
succeeded on 2026-12-28. This review checked the source independently.

| Area | Finding and integration decision |
| --- | --- |
| Engine and Lua | Both projects pin Zapret2 v1.0.9. Builder already pins the original release commit and verifies all 260 files. |
| ROMFS and presets | The donor package Makefile, configuration tree, strategies 5–9, domain and IP lists, and bundled sample payloads have identical tree IDs since the preset donor revision. Builder supplies its own ROMFS paths and keeps the existing profile numbering. |
| IPv4 list handling | Adopted spaces, commas and newlines as separators and normalized an explicit /32 to the equivalent single host before deduplication. Malformed tokens and /0 reject the list. Existing length and entry limits apply. |
| Service lifecycle | The donor adjusts download extraction and reporting. Builder uses firmware-pinned binaries and Lua, with its existing saved request, process and firewall status. |
| Classic UI | The donor changes its IPv4 validation and calls the same restart handler after resetting lists or presets. Builder retains its existing firewall Apply event and settings storage. Help now describes the accepted separators. |
| Toolchain | The donor patch removes its seccomp implementation and adapts flags for its toolchain. Builder continues to use its SSP toolchain and its own Zapret2 build recipe. |
| Other repositories | The builder repository orchestrates builds. Nilabsent's separate zapretsh contains Linux/OpenWrt service wrappers and targets the original nfqws. |

The Zapret2 service wrapper and managed IPSet helper are shared across
board builds. New IPv4 list handling therefore applies wherever the
existing Zapret2 profile is enabled, starting with WR1200JS. Target
firmware and runtime acceptance are separate from host checks.

## Host checks

```text
sh tools/zapret2/test-service.sh
python tools/zapret2/prepare-web.py <pinned-padavan-tree>
python tools/zapret2/check-web.py <pinned-padavan-tree> --node
python tools/zapret2/check-web-backend.py <pinned-padavan-tree>
python tools/zapret2/verify-source-base.py
python tools/zapret2/verify-deps-base.py
```

These checks do not flash or reboot a router and do not establish device
runtime acceptance.
