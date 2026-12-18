## #1526 Classic no-CAKE candidate

Run 45453759722 succeeded for ba84894e0d79d80313e840bc4d3780241263b8de. The isolated TRX is 14515845 bytes with SHA-256 7142464637508359d36c9e37429f3df843f7f09b590837e3c890f758c54b3f03. The extracted MT7603 module matches the stage report at SHA-256 58a32fb8ad8764cc238c304a5340438ef742e75ee7362e9a01ef577cb7225dab. The generated MBSS host fixture passed with injected hooks. Native flash and loaded-profile promotion remain unbound in the runtime report. Physical verification remains open.

Extracted Classic includes IPSet add/remove, JSON import/export and the post-refresh field. Both IPSet refresh and watcher scripts match the commit. The Zapret2 page includes destination IPv4, automatic host list and post-start controls.

## Classic candidate priority

The owner selected the no-CAKE variant for the working WR1200JS. The CAKE variant remains a release deliverable. For revision f066fedf66d6b3f0ed6ffb064d70b1a95be03064, optional runs #1521 (45428981810, no CAKE) and #1522 (45428992250, with CAKE) completed successfully. The extracted #1521 TRX SHA-256 is 5172b51851caa05c5dad25bcc9e70a42da1dbed4826d3b1baeffb275a24bdbf0. The isolated candidate reports physical_runtime_verified=false and production_installed=false. Subsequent IoT form alignment edits in the local preview are outside these two artifacts.

The #1522 isolated TRX matches the CI report at 14540469 bytes and SHA-256 fe4d7e6cd484260b7bfea6c3a9532922524803cb6e0bb612224eeec1eed2c392. Extracted MT7603 module SHA-256 065786945812e3e46ad48959d494519583952da5210a610b8f871ea08021bdac matches the stage report. The generated MBSS test passed with modeled hardware operations.

## #1521 MT7603 recovery diagnostics

The isolated no-CAKE candidate from revision f066fedf66d6b3f0ed6ffb064d70b1a95be03064 carries the Main recovery admission warning (verified by its ROMFS-stage report). If this path refuses recovery on hardware, record the complete rate-limited warning and correlate it with the interface and boot timestamps. In the warning, registry=2 means a blocking interface slot; read slot and slot_phase for that branch. Registry=3 means the vendor reference count differs from the registry-owned count; compare vendor and owned. Registry=0 only clears this one count check. The warning applies to acquired-open Main recovery and may be absent for failures earlier in probe or initial bring-up.

## Matched Classic IoT candidates — 2026-11-24

Both optional peer82 builds succeeded on source
`b185b1e317f70716ef401378d2b703c8596c4f89`. The isolated TRXs below were
downloaded from the respective `iot-merged-driver-probe` artifacts and
their local sizes and SHA-256 values match the CI reports.

| Build | CAKE/SQM | TRX bytes | SHA-256 |
|---|---|---:|---|
| [#1518](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/45225567421) | Excluded | 14512809 | `3c8f8b576adf17620e44c68aed576b9a21f06b36f04a798f9b308aaf63185a59` |
| [#1519](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/45225697091) | Included | 14539909 | `31d621af138a3a443356ddeadbb349f2ff4230400e7e231b78bf89b191ec0cc9` |

Independent ROMFS inspection found Classic IoT, IPSet and Zapret2 pages,
the IPSet scheduler, nfqws2 presets and the MT7603 Main recovery admission
diagnostic in both candidates. The CAKE module was present only in #1519. Its extracted Classic SQM page provides explicit ON/OFF controls. The source preparation requires the factory default sqm_enable=0, and the generated lifecycle reads the saved setting to decide whether to start SQM. Persistence across reboot remains a device check.

Local SquashFS extraction from both exact TRXs matched the packaging report for all four replacement files (SHA-256).

| Build | MT7603 module | rc | httpd | iappd.sh |
| --- | --- | --- | --- | --- |
| #1518 | d8a1a1c9e7b9ce0b66855e840ebc96ddefe4a0e46a270561caa294e17e97c1d3 | 0290999b225dbb73a15f56d382998722f5f6fac3db168be6107bab4243c186d4 | b99894d9cc1fa67f5420917fc01bf5d36762e8c0afcf8523930298b0201e6835 | 020f6b714bc6c174681b2ce040a9d57ba7d9943679591f00a8b8b17ea29a62fa |
| #1519 | a328f86ca3779c0dd2545c02821d1e2c3fc950412bc8cc580de72fceb4bc016d | 18e9e81dfb2aaf7cb5c5a7cf794999ed589709143ec76284e7126ff0e3948d40 | 487ee56413ed5e366c934a5999dfc16fe97653e86b1d42696200050e8ace1f9b | 020f6b714bc6c174681b2ce040a9d57ba7d9943679591f00a8b8b17ea29a62fa |

Production promotion and physical validation remain open, including the
IoT activation/OFF/recovery/reopen sequence, Main/Guest continuity,
network isolation and persistence, and saved CAKE/SQM selection.

The `iot-merged-driver-probe` artifact for each run contains a passing
`linux-open-api-mbss.txt` result. The generated driver wrapper fixture
covers single-ticket ownership, key/Main/reset refusal before mutation,
no-owner rejection, and the Guest path. Hardware and key hooks were
injected, and RF behavior remains unverified.

The runtime-link reports for both exact runs mark RAM control as bound,
while flash persistence and promotion of the loaded configuration remain
unbound. Production readiness is false in both reports. These are
integration gaps in the candidate, in addition to the outstanding device
tests. The presence of the Save control in Classic does not close them. Both artifacts report native flash readback source verification as true and include flash worker and native reader object symbols. The same reports keep the end-to-end flash and loaded-profile bindings false.

## Saved-configuration host checkpoint — 2026-11-23

At local `main` source `b185b1e317f70716ef401378d2b703c8596c4f89`, the
following serial host checks completed successfully:

| Check | Result and scope |
|---|---|
| `python3 -B tools/iot/check-saved-config-store.py` | PASS — actual saved-config store, service guard and snapshot parser with modeled NVRAM syscalls; unprepared reads/writes refuse, one-shot SET and uncertain-state reobservation are covered. |
| `python3 -B tools/iot/check-flash-save-native.py` | PASS — native save adapter and snapshot parser with modeled `/dev/nvram`/ioctl calls; manual policy, request identity, PID1 refusal and syscall errors covered. |
| `python3 -B tools/iot/check-config-save-server.py` | PASS — Save facade registration, retained ownership, RAM/flash result distinction and terminal-observation gates; owner is modeled. |
| `python3 -B tools/iot/check-generation-saved-boot.py` | PASS — saved ON/OFF generation request, proven-absence legacy fallback and malformed, failed, changing or exhausted snapshot refusal; NVRAM calls are modeled. |
| `python3 -B tools/iot/check-radio-on-saved-request.py` | PASS — actual RC desired selection for ON/OFF, legacy only on proven absence, and unchanged-output refusal on errors, drift, mode or guard mismatch. |
| `python3 -B tools/iot/check-config-runtime-staging.py` | PASS — 36 isolated host objects across the two prepared/unprepared cases, including exact header and producer/consumer-symbol checks; compiler was host `gcc`. |

These are host source/fixture results only. They do not establish MIPS target
compilation, final image inclusion, flash persistence on hardware, loaded-BSS
promotion, or device runtime. The candidate manifest correctly keeps
`configuration_flash_bound=false` and
`configuration_loaded_promotion_bound=false`; these gates remain open. No
router operation was performed.

## Exact peer82 image checkpoint — 2026-11-22

Standard #1484, Band Steering ABI and Optional #1485 succeeded for source
a084c7692795ddb61fd0f2c71324bf1ad1a68a34. The isolated peer82 image is
14,573,403 bytes. Independent inspection verified both CRCs, selected embedded
MIPS components, three Modern IoT asset hashes and the seven client CGI route
strings in the embedded HTTP binary. See the
[peer82 image audit](../evidence/WR1200JS-OPTIONAL1485-INDEPENDENT-IMAGE.json).

The image gate above covers isolated packaging. Production installation,
physical ON/OFF/recovery/reopen, Main/Guest continuity, network isolation and
persistence after reboot remain open. Device acceptance requires separate
owner authorization. This checkpoint covers one isolated candidate and does
not establish acceptance of either current Classic release profile.

## Cold released-root handoff and exact candidate CI — 2026-11-22

The 397ef765 cold released-root shutdown follow-up is included in exact current
HEAD `d1611e57731aa5e97efa11ef7f36a59349935a86`: Standard #1481/run44996588464,
ABI #983/run44996588456 and Optional #1482/run45001178610 succeeded. Optional
compiled the isolated merged IoT MT7603 candidate. This closes the narrower
cold released-root routing source gap recorded below; it does not establish
production installation, full OFF/reopen safety, target image promotion or
physical runtime acceptance. Local host regressions for config edit/save,
ra2 no-host submit, power-save retention and software OFF pass at this source
checkpoint. Late-TxS/MCU lifetime, production RC/driver binding, exact release
image gates and device acceptance remain open. No device operation was made.

## Released enabled-ON tail -> OFF source checkpoint — 2026-11-22

The containing source package admits checked resource-free enabled-ON tails
into explicit OFF and routed shutdown. It never marks failed ON successful.
Old exclusion remains until a new physical owner holds its fence/guard and
entropy succeeds; actual backend CLOSE and physical RELEASE are still required.
Host compositions execute the actual ON owner and physical controller/session
in explicit/routed modes with backend/driver adapters. Foreign/live/unknown
resources refuse; routed SIGTERM is replayed once after physical retirement.
All eight desired-config modes, both new compositions and complete edit/view
suite pass231.18s/166548KiB/exit0. Image/device acceptance remains separate.
Cold and disabled-root equivalent recovery remains open; this checkpoint does
not enable a production image or claim complete OFF/failure acceptance.
Evidence: [released ON handoff](../evidence/WR1200JS-RELEASED-ON-OFF-HANDOFF-2026-11-22.json).

## Optional1471 independent image and current CI correction — 2026-11-21

Exact3304214e optional1471/run44944175255 SUCCESS; independent artifact14723592493
checks bind the pair generator and source selector to3304214e, verify archive
SHA/CRC, TRX CRC/size/board policy and selected actual ROMFS/MIPS replacements.
Image14568506B SHA256
`7fc350bd6fc228a46d40e853c1412cbb718ba5a29687f784308d087349caadc8`;
partition remaining1618886B. Temporary extraction removed130532952 apparent bytes.
This is an isolated image, excludes ae0288d6 OFF terminal publication and does
not establish full ROMFS preservation, production promotion or physical runtime.
See [independent image evidence](../evidence/WR1200JS-OPTIONAL1471-INDEPENDENT-IMAGE-2026-11-21.json).

Standard1472/ae0288d6 failed an isolated consumer's missing OFF-owner declarations.
The corrected fixture and current/foreign PID visibility cases pass all eight
modes; complete early-host CI entry passes locally401.68s/164916KiB/exit0.
Full exact-source target/image checks remain required after publication.

## Current software checkpoint and open image gates — 2026-11-21

Published3304214e has successful standard1470/run44942896803 and ABI977/
run44942896821. Optional1471/run44944175255 is running for that exact source.
It is not evidence for later source or physical acceptance.

The package containing this entry adds atomic OFF terminal publication, fresh
retained-finalizer observation and a receipt visibility barrier until old-root
retirement. Local checks cover the actual source at their explicit SDK/network
actor boundaries: complete edit/view suite,28 MIPS objects and six QEMU
file/signal/finalizer scenarios. See
[OFF publication evidence](../evidence/WR1200JS-OFF-TERMINAL-PUBLICATION-2026-11-21.json).
Full exact-source target link, independently inspected candidate image, main-image
promotion and physical Main/Guest/IoT/network acceptance remain open. Mandatory
IoT is not optional release content. The 2026-11-22 owner decision selects
Classic as the sole firmware WebUI and withdraws the Hybrid Modern/four-variant
matrix. IoT stays first; the two Classic profiles precede Mi Mini. No device
mutation.
Older image/SHA checkpoints below retain only their stated historical coverage.

## Optional1344 independent cold image PASS; extraction cleaned — 2026-11-17

Run44009604392 SUCCESS exact859b; source14296276230 verified. Candidate artifact
14297650652 download66298 exit0, audit16983 exit0. Recomputed pair contract,
INITIAL+cold runtime flags, actual normal cold readiness and backend routed
handoff symbols, board/HWNAT/CRC gates, embedded replacements/MIPS headers,
module vermagic and actual-path DSO closure PASS. TRX14504172B,
SHA256bb4a38efa77b1437c83069ea6caaace4778d3cac9e9f04438e57f67194cb4111; free partition1683220B.
Removed exact owned optional1344-audit using terminal/no-tracked/no-active check:
182951936 allocated bytes (du, symlinks not followed). Small source/audit/log
and durable reports kept. No main-image promotion or runtime acceptance.
Excludes new unapplied direct CGI ACTIVE-arm candidate and persistence work.
Next integrate host-tested mailbox terminal route after rebind/OFF/legacy
fixture checks; no more1344 downloads needed absent a new verification need.

## Optional1342 independent candidate image PASS — 2026-11-16

Run43945793832 SUCCESS; source14263754491 confirms dispatch/requested/verified
502d497e4e0e584ee793d5cad7290aa1a03b54d7. Candidate14266685938 download69918
exit0, independent audit11336 exit0: recomputed lifecycle pair, target automatic
INITIAL shutdown symbols, WR board/HWNAT/CRC checks, four embedded replacement
hashes/three MIPS files, module vermagic and actual-path RC/HTTP DSO closure.
TRX14503332B SHA25693d16cc83dd77b2a19dde08fbaf9c600af8e3e5897d29f09b3359cd9fe98c10f;
partition remaining1684060B. Covers502d admission fix, excludes local cold
readiness/callbacks; candidate not main-image promoted/device accepted.
Removed owned optional1342-audit extraction+zip197955584 allocated bytes
(~188.8MiB),700files after terminal audit/no tracked inputs/active audit check.
Small source JSON/audit generator/log and durable image/cleanup reports kept.
Next bind host-proven cold parent route/handoff as coherent production package,
permanent tests and target/manifest gates; cold scratch remains unfinished.

# WR1200JS IoT acceptance ledger — 2026-11-11

IoT is mandatory for the release. The current image is a development checkpoint,
not an IoT release. Ubuntu24.04 is the default CI host after optional1028
verification. The existing local WSL installation also runs Ubuntu24.04.5.
Ubuntu22.04 remains an explicit CI control. The owner resumed Modern settings/apply
work on 2026-11-20; IoT remains first, with host candidate only and target/image
integration still open. This ledger distinguishes implementation from acceptance and supersedes older
"currently running" snapshots only for the checkpoints explicitly listed here.

## New isolated image checkpoint — optional1340

Independent artifact14264323492 from run43943156148 verifies sourceace688d9:
recomputed lifecycle pair admission, actual normal shutdown readiness/commit
MIPS object symbols, TRX CRC/board gates, four embedded replacements and actual
RC/HTTP dependency closure. Image14503248B SHA256
`134efd87c4c5ec39eb8493e200bcc2c3370aae841a9bd48e65c0898519f19b9b`;
partition remaining1684144B. Module vermagic4.4.198 verified. Full unchanged
ROMFS comparison remains CI evidence; independent extraction covered replaced
files and dependencies. It does not cover later502d admission fix or local
cold-route candidate. Not main-image promotion or physical runtime acceptance.
See `../evidence/WR1200JS-OPTIONAL1340-INDEPENDENT-IMAGE-2026-11-16.json`.

## Current source and image checkpoint — 2026-11-16

- Published `ed81ded6` implements conditional normal-shutdown arming before
  enabled INITIAL parent cleanup. Actual-source host tests cover refusal,
  cleanup-time TERM, cancellation, scheduler/WAN/IAPP retirement and the same
  OFF backend through physical RELEASE before one stock replay. Driver/network
  adapters remain injected. `1d22e950` corrects the inherited normal-root test
  actor; its focused test passes. Target verification for this source is pending.
- Optional1333/43927395686 verifies older `af52f140`. Independent inspection of
  artifact14259517421 recomputed the coherent pair and TRX CRCs/board gates,
  checked four embedded replacements and three MIPS ELF files, module vermagic
  and complete RC/HTTP shared-library closure at actual image paths. Image SHA256
  `c53acfae8a8efa18ba7647b5ceeed422fc4a9df3399067fab952c42f4f0e112e`,
  14503716 bytes; remaining firmware partition1683676 bytes. Only selected
  replacements/dependencies were independently extracted; CI's full-ROMFS
  preservation result is a separate reported check.
- This is an isolated image, not production promotion or device acceptance.
  It does not cover the later automatic-shutdown source. Mandatory main-image
  installation, loaded ra2/client behavior, RF/DMA/IRQ/late-report completion,
  Main/Guest regression, persistence and device network isolation remain gates.
  MCU stale-ACK protection and timing are unchanged; no restart/scan ACK fix is
  claimed from these lifecycle/image checks.

Evidence: `../evidence/WR1200JS-INITIAL-AUTO-SHUTDOWN-APPLIED-2026-11-16.json`,
`../evidence/WR1200JS-ABI905-NORMAL-ROOT-ACTOR-2026-11-16.json`,
`../evidence/WR1200JS-OPTIONAL1333-INDEPENDENT-CANDIDATE-IMAGE-2026-11-16.json`.

| Required behavior | Authoritative evidence inspected | Remaining acceptance |
| --- | --- | --- |
| Reserve third2.4GHz BSS; default OFF, independent credentials | Prepared peer82 source/profile checks; source guards compiled in isolated MT7603 module | Actual cold-profile/RC/controller binding and final-image inclusion; secure defaults and reboot on device |
| Toggle ra2 without physical restart/scan, preserving Main/Guest | Composed owner/admission tests and isolated driver build | Complete production call chain and Main/Guest associations on device |
| Bind OPEN to current loaded profile/key, epoch and owner | Linux driver API/client and bounded publication/readback host/target evidence | Production transaction binding; host publication is not RF delivery |
| Preserve sleeping-ra2 queued traffic and TIM indication | Optional1018 actual prepared-source21-case PSM check and five target modules; generated helper hash verified | Loaded target behavior with sleeping/waking clients, queue limits, idle expiry and concurrent Main/Guest traffic |
| Safe OFF, failure recovery and reopen | Checked CLOSE/reference accounting and recovery/join implementation compiled in candidate | Proven per-BSS RF/DMA/late-TxS boundary before release/reuse; configuration CLOSED, stage4 or zero outstanding snapshot is insufficient |
| Firmware ACK safety through restart/scan | Stale-ACK and sequence protections remain in place | ROM delivery/correlation or another proven safe lifetime boundary; restart/scan exhaustion is not fixed by the PSM policy |
| Safe PCI/DMA/IRQ/work teardown | Isolated source guards and target-feature compilation | Complete physical lifetime/quiescence evidence; no inferred receipt from reference counts alone |
| Isolated subnet, owned bridge, DHCP/DNS, internet, LAN/router firewall | Staged network/controller operations; archived native namespace packet and DHCP/DNS evidence | RC/driver transaction binding, final image and actual client tests |
| Correct IPv6 policy | Staged IoT bridge disables IPv6 and filters closed | Production image enforcement and device check; IPv6 internet service is not implemented/claimed |
| Configuration persistence and recovery | Request snapshots and staged ownership/recovery models | Production save/apply/reboot/failure-recovery acceptance |
| Main/Guest, HNAT and physical port preservation | Image HNAT excludes ra2/br-iot and preserves Main paths; config/image gates | Device traffic/isolation/offload tests |
| Mandatory firmware inclusion and complete management UI | Implementation contract; preserved UI/settings sources | IoT is not installed in the current production path; UI remains paused, not complete |

## Exact checkpoints

- Standard1016/43053592915 (Ubuntu22) and1017/43053615585 (Ubuntu24),
  source4f80200: successful workflows, independently checked actual TRX CRC,
  size, MIPS/product identity and embedded HNAT policy. Full effective configs
  and SquashFS path inventory compared. These do not establish IoT installation.
- Optional1018/43058250743, Ubuntu22, source4f80200, artifact13873798948:
  baseline MIPS module5910000B SHA256
  dc8c0d4abf84ac7a5138dc2bcf05176ea9c5cae8b9ec58c870d6ab8b69f7f04e;
  PSM ON/OFF, reload and WSC module bytes/hashes independently verified.
  Final reports explicitly retain production_installed=false/runtime_verified=false.
- Standard1020/43061810202 and1021/43061833084 at60072c1 succeeded.
  Optional1022/43065263578 Ubuntu22 succeeded; its current actual artifacts
  still need inspection before promoting it to an independently verified checkpoint.
- Optional1023/43065290017 Ubuntu24 failed a generated WDS host fixture warning,
  not firmware ACK or a cache error.08294cd initializes opaque fixture tags and
  adds broader early preflight. Standard1024/43069654850 Ubuntu22 succeeded.
- Standard1025 Ubuntu24 and optional1026/43073222448 Ubuntu22 succeeded
  for08294cd. Optional1028/43076227476 Ubuntu24 also succeeded for that exact
  source. Actual artifact13884390903 contains five MIPS modules whose hashes
  match the final baseline/PSM/reload/WSC reports. This checkpoint remains an
  isolated candidate with production_installed=false/runtime_verified=false.
- Standard1029/43080683236 source82044a failed during guide generation after
  successful CAKE inclusion/default-OFF/manual-control image gates. Source
  0e36777 adds the SQM guide and precompile coverage. Standard1030/43085305425
  succeeded. Actual TRX13122651B SHA256
  4a28d8ed4f2255f66c4d5b2aca77c804a4a53c4e130aa2ae0af72c6da4899ccb
  passed independent CRC/DTB/SquashFS and five CAKE MIPS-module checks.
  Optional1031/43087507884 succeeded for the exact0e36777 source. Actual
  artifact13887468464 five MIPS modules match their final size/hash reports.
  PSM ON/OFF object hashes and compile flags, feature report linkage and
  vermagic4.4.198 independently checked. Production and runtime remain open.
- Local Ubuntu24 GCC13.3 passed58 existing standalone ASan/UBSan IoT fixtures,
  actual CLOSE composition and WDS producer capture after the OS upgrade.
  Injected host behavior leaves the RF/DMA/late-TxS boundary unverified.

Evidence: ../evidence/WR1200JS-IOT-OPTIONAL1018-TARGET-2026-11-11.json,
../evidence/WR1200JS-UBUNTU-STANDARD1016-1017-2026-11-11.json,
../evidence/WR1200JS-UBUNTU-STANDARD-CONTENT-2026-11-11.json,
../evidence/WR1200JS-IOT-OPTIONAL1023-HOST-FIX-2026-11-11.json,
../evidence/WR1200JS-UBUNTU24-OPTIONAL1028-2026-11-11.json,
../evidence/WR1200JS-BUILD1029-GUIDE-FAILURE-2026-11-11.json.

## LE telemetry target checkpoint — 2026-11-12

Standard1033/43136969650 succeeded for89def54; actual TRX independently
passed CRC/size/product/MIPS/HNAT checks. Optional1034/43147103108 succeeded
for that exact source. Actual artifact13912579138 five MIPS modules match
final reports. New LE/TIM marker is present in PSM ON module and txs.o,
absent in OFF module and txs.o; object/command hashes and flags verified.
Evidence WR1200JS-IMAGE1033-2026-11-12.json and
WR1200JS-IOT-OPTIONAL1034-TARGET-2026-11-12.json. Production binding,
per-BSS safe OFF/reopen and physical runtime remain open.

## Next gates

1. Standard1030 image and optional1031 target artifacts for0e36777 are
   independently verified. Evidence is WR1200JS-IMAGE1030-2026-11-11.json
   and WR1200JS-IOT-OPTIONAL1031-TARGET-2026-11-11.json. Further equivalent
   builds do not establish the missing lifecycle contract.
2. For safe OFF, obtain or establish a supported per-BSS flush/retirement receipt,
   a command/report correlation contract, or a proven lifetime/pacing design that
   handles late reports across reopen. Do not assume delay, host generation,
   DMA_DONE, idle bookkeeping or larger ID pools supply that proof.
3. Complete RC/controller/driver binding without substituting constant-success
   shutdown stubs or removing isolation on an uncertain result. Verify mandatory
   image inclusion and configuration before any production acceptance claim.
4. Device-side tests/flash/reboot/service/configuration changes require the owner's
   separate direct permission. They have not been authorized by this ledger.
