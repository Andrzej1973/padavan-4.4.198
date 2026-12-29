## Local change: `goto` in `zapret-lib.lua` (2026-12-29)

The snapshot is bol-van/zapret2 commit
[`7ed891086e27`](https://github.com/bol-van/zapret2/tree/7ed891086e276c9b749825d4d4b4d4e23180a593)
with one changed file, `lua/zapret-lib.lua`.

**Symptom.** Zapret2 is turned on, but `nfqws2` is not running and the service
answers `nfqws2 failed to start`. The service hides the output of the program.
Started by hand, it prints:

```text
LUA ERROR: /usr/share/zapret2/zapret-lib.lua:2650: '=' expected near 'endrec'
```

**Cause.** `tls_dissect()` leaves two nested loops with `goto endrec`. Lua has
`goto` since version 5.2, and LuaJIT has it too. The firmware builds `nfqws2`
with Lua 5.1.5 of the Padavan SDK, which cannot read the file, so the program
stops at its start with every strategy.

**Affected.** Seen in an image of TP-Link Archer C20 v4 and in every image of the
releases WR1200JS build 56 and Xiaomi Mi Mini build 101. All boards of the
catalogue take this file and the same Lua, so expect the same fault in their
images built from this snapshot; they need a new build. The images were checked for
the presence of the files, but the program was not started.

**Change.** A variable and two `break` replace the jump:

```diff
   local encrypted = false
+  local truncated = false
   while is_tls_record(tls, off, nil, partialOK) do
 ...
-          goto endrec
+          truncated = true
+          break
         end
 ...
+      if truncated then break end
     end
     off = off + 5 + len
   end
-::endrec::
```

**Evidence.** The changed function in the MIPS `nfqws2` with Lua 5.1 and the
original one with Lua 5.4 gave the same result for 9144 whole, split and cut TLS
records. Before the change none of the five built-in strategies started under
QEMU, after it all five do. Not tested on a router.

**Protection.**

- `modifications` in the manifest keeps the size and SHA-256 of the upstream
  file; `verify-source-base.py` prints the changed files.
- `prepare-package.py` stops the build when a packaged Lua file uses `goto`.
- `check-image.sh` starts `nfqws2` of a finished image with every built-in
  strategy. The MT7628 boards run it in each build.

**Next update of the snapshot.** Upstream still had the `goto` in commit
[`e61a41b327bb`](https://github.com/bol-van/zapret2/blob/e61a41b327bb0989f64f2c32de8ffed414fdf9e6/lua/zapret-lib.lua#L2720)
of 2026-12-29. Repeat the change, or drop it and its `modifications` record once
upstream supports Lua 5.1 again.

## WR1200JS #1521 source and donor comparison

Zapret2 candidate CI [#28](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/45447797218) on 6c9c193faf03a6ffc07876b0e04a2511ed352e22 passed Classic generation and lifecycle checks and built a 665004-byte 32-bit MIPS nfqws2 with libc.so.0 as its sole dynamic dependency. The downloaded standalone binary has SHA-256 d1f49c2cebf392198f395e02475765f543a33b865ed3f6b7aaec46cb348d9f7a. Firmware inclusion and device operation require separate verification.

For firmware revision f066fedf66d6b3f0ed6ffb064d70b1a95be03064, all 253 vendored files under .internal/firmware/third_party/bol-van/zapret2 matched the corresponding Git blob IDs in the upstream v1.0.7 tree. The earlier 4a330554 base described below is historical. The #1521 TRX contains nfqws2; its binary does not expose a source revision in the inspected strings.

The current niLabSent master package directory contains zapret2-1.0.6.tar.gz. The niLabSent Classic page and service script expose a writable automatic host list, a destination IP inclusion list, and an executable post-start hook. The WR1200JS page already exposes manual domain and exclusion lists, client selection, logging, built-in presets and editable strategies. Automatic learning needs a writable list and lifecycle handling, the destination inclusion list needs enforcement in each supported filter path, and the post-start hook needs authenticated storage and a documented execution contract. The local port now exposes all three controls through the existing Classic storage path. Validated IPv4 destination entries are supplied per strategy. Automatic learning and the post-start hook default to OFF. The hook and its enable flag use the native EVM_BLOCK_UNSAFE gate. Host lifecycle and generated WebUI checks passed against the pinned Padavan source. Target image and device validation remain open.

# Zapret2 source base for Padavan

Recorded 2026-10-24. This is a source snapshot and integration inventory, **not** an enabled firmware feature or a router test.

## Pinned upstream

- Author: [bol-van](https://github.com/bol-van); selected project: [zapret2](https://github.com/bol-van/zapret2).
- Pinned upstream commit: [`4a33055448ce5f4e7acc704e1fbe0d8a8a6aa08d`](https://github.com/bol-van/zapret2/tree/4a33055448ce5f4e7acc704e1fbe0d8a8a6aa08d).
- Complete source snapshot: `.internal/firmware/third_party/bol-van/zapret2/` (253 files). Per-file SHA-256 and the source archive hash are in `.internal/firmware/third_party/bol-van/zapret2-source-manifest.json`. This makes this specific snapshot available locally without a live upstream checkout.
- Offline integrity check: run `python tools/zapret2/verify-source-base.py` from the repository root. It rejects missing, extra or modified files and unexpected symlinks. The archive SHA-256 records the downloaded upstream archive; the verifier checks the extracted files against their manifest entries.
- Git normalizes seven upstream Windows text files in its index; the vendored `.gitattributes` restores their CRLF bytes on checkout. The manifest verifies checkout bytes, not `git show :path` bytes. Keep those upstream line-ending rules when moving the snapshot between Windows and Linux.
- Upstream's [MIT license](https://github.com/bol-van/zapret2/blob/4a33055448ce5f4e7acc704e1fbe0d8a8a6aa08d/docs/LICENSE.txt) is retained in the snapshot. Some embedded files carry their own notices, notably `nfq2/kavl.h` (MIT), `nfq2/uthash.h` (BSD-style) and `nfq2/crypto/aes.c` (public-domain notice). Review every incorporated component's notice during packaging.

## What is useful for the firmware port

| Snapshot path | Intended use | Porting gate |
| --- | --- | --- |
| `nfq2/` | `nfqws2` packet-processing source and build rules | Cross-compile for the Padavan MIPS target; verify ABI, memory, dependencies and packet path. |
| `lua/` | Lua strategy library, auto/obfuscation modules and tests | Choose a compatible Lua runtime; verify strategy behavior and package only needed modules. |
| `common/`, `init.d/`, `config.default` | Firewall helpers, service lifecycle and starting configuration | Adapt to Padavan's init/firewall conventions; do not install upstream OpenWrt/SysV scripts unchanged. |
| `ip2net/`, `mdig/`, `ipset/` | List conversion, DNS lookup and list management | Determine which tools/lists are needed; bound RAM, flash, update traffic and failure handling. |
| `blockcheck2.sh`, `blockcheck2.d/` | Diagnostic strategy exploration | Optional diagnostic tooling, not an automatic production strategy or background task. |
| `files/fake/` | Example packet payloads used by strategies/tests | Select only reviewed payloads; inspect provenance and avoid unrelated data in the image. |
| `docs/` | Upstream manual, change log, license and build notes | Reference for port and acceptance tests; not proof of Padavan support. |

The full upstream source snapshot also contains other-platform files, small prebuilt Windows objects, installers and CI definitions for provenance. Their presence does not enable or invoke them in Padavan; none is selected for the firmware image by this import.

## Dependency and compatibility gate

The upstream [`nfq2/Makefile`](https://github.com/bol-van/zapret2/blob/4a33055448ce5f4e7acc704e1fbe0d8a8a6aa08d/nfq2/Makefile) uses zlib, libnetfilter_queue, libnfnetlink, libmnl and libm on Linux. It tries LuaJIT first, with a Lua fallback. The [OpenWrt build notes](https://github.com/bol-van/zapret2/blob/4a33055448ce5f4e7acc704e1fbe0d8a8a6aa08d/docs/compile/build_howto_openwrt.txt) are guidance, not a Padavan build recipe. Resolve target headers/libraries and kernel NFQUEUE/conntrack/firewall capabilities against the actual WR1200JS effective config. Check GCC/MIPS compatibility, especially upstream LTO/PIE flags, instead of assuming the desktop build flags work. The old `~0.3MB` config comment is only an estimate; measure the full dependency closure and final compressed TRX before making a size claim.

Stage 2 integration sequence: target dependency audit; minimal source build; Padavan service/firewall hooks with explicit enable/disable and rollback; strategy/list policy; WebUI using existing apply mechanism; image-content and size checks; then read-only and separately authorized runtime acceptance. Verify interactions with HWNAT, VPN, DNS, IPv4/IPv6, reboot and failure paths. No selector was enabled by this source import.

## Other bol-van repositories reviewed

- [`zapret`](https://github.com/bol-van/zapret): prior generation; useful only as a migration/reference comparison. User explicitly chose **Zapret2 only**, so do not restore the old `CONFIG_FIRMWARE_INCLUDE_ZAPRET` selector or ship Zapret 1.
- [`rulist`](https://github.com/bol-van/rulist): dynamic, region-specific block lists; **not bundled**. Decide list sources, update policy and redistribution rights separately. Do not make the firmware depend on a live list service by default.
- [`zapret-win-bundle`](https://github.com/bol-van/zapret-win-bundle), [`bins`](https://github.com/bol-van/bins), [`build`](https://github.com/bol-van/build), [`musl-cross`](https://github.com/bol-van/musl-cross): Windows bundle, prebuilt binaries and build/toolchain aids. They are not substitutes for a target-specific, reproducible source build and are not imported into the firmware base.
- Other repositories on the [author's profile](https://github.com/bol-van?tab=repositories) are unrelated to this Padavan Zapret2 port; do not copy them merely because they share an author.

This source-base task is complete as an inventory and pinned local copy. Stage 2 firmware integration remains open under `docs/PROJECT-DELIVERY-SCOPE.md` after WR1200JS baseline acceptance.

## Final source-base check (2026-10-25)

- `python tools/zapret2/verify-source-base.py` passed: all 253 files and 2,516,830 bytes match the manifest. Git tracks all 253 vendored files.
- GitHub's `bol-van/zapret2` `master` and the pinned commit both resolve to `4a33055448ce5f4e7acc704e1fbe0d8a8a6aa08d` at this check. Future upstream changes require a new reviewed snapshot and manifest, not an unpinned download during a firmware build.
- `.internal/firmware/boards/profiles/wr1200js.config` and `.internal/firmware/boards/profiles/mi-4.config` still have `CONFIG_FIRMWARE_INCLUDE_ZAPRET2` commented out. The imported base supplies source and documentation only; no target binary, firewall rule, service or WebUI control was enabled.
- The first Stage 2 action remains a target dependency and kernel NFQUEUE audit. Do not infer a working Padavan port from this completed source-base check.
