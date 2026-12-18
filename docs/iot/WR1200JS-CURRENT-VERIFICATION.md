# WR1200JS current verification

## Physical suite R1–R5 — December 12, 2026

### R0–R3 follow-up on installed #1679

- R0: [raw snapshot](../runtime/WR1200JS-R0-20261212-192444.log) at
  19:24 Warsaw. Boot ID 59dcc320-786d-4073-b28c-819cb3607ed6 and 41 min
  uptime. Current request 12380741a25f325b8a42143c80049f81 is APPLIED
  (3), with ra2 carrier in br-iot and all three active runtime flags set.
  Band Steering PID 872 is running. The prior failed OFF is preserved
  in the earlier capture below. No fresh RX_START/DMA/MCU ACK counter
  record was captured by the approved helper.
- R1: Recovery action unnecessary in the observed state. Zero IoT DHCP
  leases and zero reachable neighbors were visible. Client DHCP and
  isolation remain unmeasured.
- R2–R3: Pending client baseline and verified recovery access. No new
  OFF was triggered.

R5 raw evidence for the installed #1679:
- [Controlled OFF](../runtime/WR1200JS-R5-OFF-20261212-181513.log),
  byte-for-byte copy of the desktop capture. At 18:15:35 Warsaw time,
  request 487ee93ef0b0fa556d4f5247488a6402 moved from OFF phase 1 to 2
  and driver CLOSE phase 0 to 3 after ioctl -1/errno 135 and socket close 0.
  Band Steering failed with EBUSY one second later. Verdict: OFF failed;
  ON through Apply was not reached. Subsequent boot recovery was separate.
  In #1679, CLOSE phase 3 is UNCERTAIN. The controller advances that
  phase with the progress ioctl using the original request identity.
  A successful progress result retires the reference, after which a
  separate release ioctl must confirm owner release. The capture has
  neither confirmation. The first ioctl error therefore does not
  distinguish a refused handoff from a later stalled retirement.
- [Passive service snapshot](../runtime/WR1200JS-R5-20261212-191642.log)
  records boot identity, VPN, DNS, interface and watchdog observations.

The follow-up IPv4 policy read on #1679 found routes for both VPN
subnets. INPUT places the IoT rules before the WG2 HTTP exception.
IoT INPUT permits DHCP and DNS before its final DROP. FORWARD blocks
IoT access to LAN and both VPN subnets before allowing WAN forwarding.
This confirms the installed rule order. Client packet tests and IPv6
isolation remain unverified in this run.

Two WG2 observations using the helper's client counters showed zero
DHCP leases in the configured 192.168.40.0/24 subnet and zero REACHABLE
IPv4 neighbors on br-iot. These counts do not measure Wi-Fi association.
R1 client DHCP and isolation remain unmeasured pending a test client.

The Windows route to 192.168.31.1 selected WireGuard-Gist-new with
destination 192.168.31.1/32. A direct no-proxy HTTP request returned
401 from 192.168.31.1, confirming WebUI reachability and an
authentication challenge through WG2. Authenticated rendering was not tested.

The owner requested continuation on the installed image without flashing.
In the latest WG2 read-only snapshot, the boot request
12380741a25f325b8a42143c80049f81 reached APPLIED. ra0 and ra2 had carrier,
ra2 belonged to br-iot, Guest ra1 was DOWN, and Band Steering PID 872
was running. This supplies a passive baseline for the installed image.
The prior controlled OFF on #1679 failed as recorded below. A successful
OFF–ON cycle, client DHCP and isolation, Main/Guest continuity and live
MT7603 edge tests remain open. No new teardown was triggered.

Preflash decision: NO-GO pending a verified recovery path. The #1680
diagnostic TRX SHA-256 matches the CI manifest for f9ecebed:
13d3b79fa4191ec699c71db182bf20e3339972e4b4a4086251b19d7276502d8a.
The approved helper authenticated through WG2. The direct SSH attempt
to 192.168.20.1 aborted during banner exchange. Bootloader recovery
has not been verified. No flash, topology change, or teardown was run.

- R1: NOT RUN. Requires verified recovery and an ra2 test client.
- R2: NOT RUN on #1680. Historical #1679 OFF result was
  recovery_required (487ee93ef0b0fa556d4f5247488a6402, first ioctl
  -1/errno 135, socket close 0). ra2 was DOWN in br-iot.
- R3: NOT RUN on #1680. Historical #1679 Band Steering exited after
  EBUSY on ra0. Main and Guest client continuity was not measured.
- R4: NOT RUN. Hardware hooks and scan recovery still require execution.
- R5: Preflash result and prior failure recorded here. Raw R1–R4
  evidence and the final OFF–ON verdict for #1680 are pending.

## #1647 diagnostic image

Run 47696827253 passed at 272d740fda46d4b22e4bd7382cfc598fd82978a1.
Desktop TRX: 14585884 bytes, partition headroom 1601508 bytes.
SHA-256: e56a5ec196f47bbeb7835af35b15c297841f5f2772907be9348d052336b9ee07.
The exact-revision manifest, header and payload CRCs passed.
ROMFS rc contains the request-scoped pre-OPEN cancellation message.
Only after owner approval for the exact physical operation, correlate
the Apply request ID and terminal result with the first rc message and
capture ra0/ra1/rai0/rai1, ra2 and br-iot through the approved helper.
Do not infer radio recovery from staging, image verification or a saved
profile. Association, client traffic, isolation, full scan and WG1/WG2
continuity remain physically unverified.

## #1646 diagnostic image

Run 47693565974 passed at 8d9ac364a550bcaf874a496c0ab160749513af0c.
Desktop TRX: 14585664 bytes, partition headroom 1601728 bytes.
SHA-256: fdcfcd16615df19bc1c9edc8678fb75fcbdd0e4a348e2fb2ff50ba273c943b5c.
Header and payload CRCs passed. ROMFS verification found the Ukrainian
WG2 client-name label and rai1 reporting in the diagnostic helper.
The local network-composition test passed with injected resource adapters.
The request-scoped pre-OPEN cancellation message is in 272d740f (#1647).
Physical acceptance of ra2, Band Steering and WG1/WG2 remains pending.

## #1645 diagnostic image

Run 47690460575 passed at eab5b0bd565358761da9e656e009f44a2fde56c3.
Desktop TRX: 14585576 bytes, partition headroom 1601816 bytes.
SHA-256: e3646473f21a50a995dbdff39c0185020035b386a404c6ea2b0394d0b6215d78.
Local header/payload CRCs passed. The embedded wr1200js-diagnostics
matches the exact revision and passes shell syntax verification.
Its bridge and request-ID views are available for the physical audit.
The #1645 preview overlays corrected WG2 labels. The actual firmware
label changes and rai1 reporting are in revision 8d9ac364 (#1646).
Physical activation, client traffic and scan recovery are pending.

## #1644 input for physical acceptance

Run 47685458270 passed at fc9daa88dba6c81b2dc16cbb3a0d740008f0f47f.
The Desktop TRX is 14584940 bytes with 1602452 bytes of partition headroom.
SHA-256: 9c33970a5c41ac6704c8611307471bd1784ed5d6242a37a3b98ea2522d5b8d6c.
Header and payload CRCs passed. Embedded rc SHA-256:
2cbac352bee09b93b0eeca836657b2f235a6f815a4cc4537b7af567c29af3b68.
It contains request-scoped network preparation failure and scheduler retirement
messages. The ROMFS WG2 server script matches the source at this revision.
Offline startup passed under QEMU MIPS for BusyBox true and
wr-band-steering --help with the image libraries.
The helper changes for br-iot and request-ID filtering are in eab5b0bd,
which is the input to run 47690460575 (#1645). Physical acceptance is pending.

## MT7603 comparison for #1642 and #1643

The MT7603 modules extracted from the verified Desktop TRX files differ
in .note.gnu.build-id and a compilation-time string in .rodata.str1.4
(17:50:25 versus 18:15:38). All executable and relocation sections match.
This confirms equivalent compiled driver code across these two images.
It does not establish runtime ra2 activation or scan recovery.

## #1642 diagnostic image and offline execution

[Run #1642](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47679759871)
passed at c5c1a954f0e89a46ea3bf35a1f6d7783f4e5c0f3. Artifact 16001043620
reports 14582008 bytes and 1605384 bytes of partition headroom. The Desktop
copy matched SHA-256 d8026c931a45a98e618530a18dd388048a8a7cf1f52b3d5e217e717485b75deb.
Local validation passed the Linux/MIPS image header and both CRCs.

BusyBox true and wr-band-steering --help exited zero under QEMU MIPS
using the extracted libraries. Embedded rc contains the scheduler retirement
and Band Steering completion diagnostics. The emulator test covers userspace
executable startup. The physical MT7603 transition, IoT activation, client
association, DHCP, isolation and Band Steering runtime remain unverified.

The controlled #1629 request still has no matching rejection-stage trace.
After separate owner authorization for a current image, collect the exact
request ID, first admission or rollback stage, ra0/ra1/ra2 and br-iot
state through the approved helper. Keep an actual scan recovery result
separate from startup and from configuration persistence.

## IoT candidate evidence — 2026-11-30

[WR1200JS Standard #1571](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46468761618)
ran at revision `77d0d877a5307989ef5cb2c97ce1d4884068d6b9`.

- **PASS, Standard image integrity.** The downloaded TRX is 13,066,635 bytes
  and its SHA-256 matches the CI report:
  `5013fa4b1c90473790a87bd9c926644a7f5d48d7d0b36cc35850fba90fdcc0a4`.
- **PASS, separate target module link.** The IoT probe linked a 6,429,528-byte
  MT7603 module with SHA-256
  `514ccc5b2d43d933db3cf8a56dff9dd25f50ee56aed3af258fe2fbfd7704601c`.
- **NOT RUN, paired IoT image verification.** The Standard TRX contains
  `mt76x3_ap.ko` with SHA-256
  `62b6cfe21fe6b9b771ef082ecdfe8c59ff50974dff1314af1125337cb31ad3a9`.
  The separate module link and the Standard image are distinct build outputs.
  The `peer82` lane is required for paired TRX packaging and ROMFS verification.
- **NOT RUN, physical acceptance.** Verify the paired candidate on WR1200JS
  with separate owner authorization. Standard remains Classic Main/Guest
  without CAKE/SQM. Promotion of isolated IoT requires physical evidence on
  the current revision.

## Peer82 reports-only CI #1572

[GitHub Actions #1572](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46487879345)
completed successfully at `1f22f6508d6edc77e28cf396edf5d42f56dbb781`.

- **PASS, target link.** The 6,429,528-byte MT7603 module has SHA-256
  `ad7c0d235eb8701b1660c64903fb1cdf40808c1a17f3a6ee9987a94c4492b18e`
  verified against the downloaded module and the exact-revision stage manifest.
  The manifest binds that digest to
  `lib/modules/4.4.198/kernel/drivers/net/wireless/mediatek/mt76x3_ap/mt76x3_ap.ko`
  and reports dependency closure at the image paths. This verifies the staged
  ROMFS artifact chain.
- **PASS, Classic activation controls staged.** The downloaded
  `isolated-classic-config.json` reports `classic_configuration_staged`,
  `classic_navigation_staged`, and `activation_control` as true, with
  `trx_verified=false`. These fields describe the prepared interface.
  The artifact does not report a saved enable value or a live ra2 BSS.
- **PASS, release gate.** Candidate ROMFS staging reached the manifest check.
  The gate withheld TRX generation and listed 19 experimental manifests,
  including the staged ROMFS, paired inputs and target module. No TRX was
  present in the downloaded diagnostics. TRX verification and physical
  acceptance remain **NOT RUN**.
- **PASS, compiler cache enabled.** The job reported 12,171 hits out of
  12,331 cacheable calls (98.70%). These are job-wide counters.

## Why the isolated lane withholds the TRX

The current `peer82` path requires `production_installed=false` on its
target module and emits the same flag in the paired-input manifest.
The pre-TRX gate requires every such declaration under the results
directory to be true. Those contracts intentionally make this version of
the isolated lane reports-only, even after successful target linking and
ROMFS staging. A rebuild with the same inputs cannot resolve the conflict.

A production image needs a separate composition that records actual
installation of the module and its matching RC/HTTPD payload, with the
saved/loaded profile bindings verified on that same composition. Keep
the isolated diagnostics as evidence and preserve the current gate until
the production path is proven. Standard promotion still requires physical
acceptance of the candidate revision.

**PASS, #1572 artifact consistency.** Independently computed SHA-256
for the downloadable MT7603 module, rc and HTTPD matches both
`paired-image-inputs.json` and `isolated-romfs-stage.json` at revision
`1f22f6508d6edc77e28cf396edf5d42f56dbb781`. The artifact contains the input
binaries and the staging report. Independent rehashing at the installed
paths requires the staged tree, which was absent from the download.

**Local integration check.** The staging tool verifies the installed
MT7603 module, rc and HTTPD against the verified pair's SHA-256 values.
The CI script repeats the check at the installed paths and writes
`isolated-installation.json` before invoking the TRX gate. These checks
retain the experimental status of the isolated ROMFS. The staging and
gate fixtures pass locally. A new CI run must confirm the report using
real target files. A separate integrated production path with verified
production receipts remains open.

**PASS, #1579 installed identities.** At `f3a5756e0809f2ebe547c919008cc387a55e0d88`, CI recorded matching installed MIPS module, rc and HTTPD hashes in `isolated-installation.json` with no missing or mismatched files. The receipts remain experimental. The gate withheld TRX (20 blocking manifests, no TRX in the artifact). [Run #1579](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46719802136)

## DHCP and packet isolation on the same revision

[ABI CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46479312631)
completed successfully at `1f22f6508d6edc77e28cf396edf5d42f56dbb781`.
The host-kernel packet fixture passed IoT isolation and preserved Main LAN
forwarding (18:10:43 UTC). The pinned native dnsmasq fixture passed IoT and
Main LAN DHCP/DNS transactions with isolation rules (18:13:12 UTC).
Physical ra2 DHCP, isolation from a distinct Guest BSS and persistence
across a router reboot remain NOT RUN.

## MCU ACK and late TxS limits on #1572

- **PASS, checked-ID retirement in the host model.** #1572 verified
  retirement after successful checked commands and the guarded boot
  boundary that clears retired history. The old matching ACK was accepted
  in the predecessor fixture and in the final negative control, which
  deliberately bypassed checked-ID retirement. Host-only ledger reset is
  insufficient. Actual ROM delivery after RX reopen remains unverified.
- **PASS, bounded ID exhaustion with injected transport.** The #1572
  bootstrap fixture retained two consumed IDs. Thirteen checked config
  replies then exhausted the remaining IDs without replenishing the
  firmware snapshot. The automatic-channel fixture models 11- and
  13-channel scans with injected channel switching. Its successful loop
  cases do not establish that the real MCU command stream fits the
  remaining ACK budget. Measure actual command ownership and retirement
  before permitting reuse or treating scan recovery as accepted.
  In the guarded boot path, a successful per-channel operation invokes
  both `CmdChannelSwitch` and `CmdSetTxPowerCtrl`. The transport fixture
  exercises both as checked commands. The source-derived minimum for
  11/13 successful channel visits is therefore 22/26 checked IDs,
  before counting other configuration commands. This exceeds the 13
  IDs modeled after bootstrap. The count describes the guarded path,
  with the actual board behavior and ROM retirement still unverified.
  In the best-case host ledger with only the two bootstrap IDs consumed,
  six channel pairs fit and one ID remains. A seventh channel switch can
  therefore be submitted before its TX-power command is refused. A future
  scan admission check must account for both commands and the final restore
  under the same ownership boundary before mutating channel state. This is
  an admission requirement. The existing per-command exhaustion guard
  remains necessary and full-scan completion still requires a larger
  verified budget.
- **PASS, unbound ra2 callback in the host model.** Duplicate reports left
  the ra2 slot and timestamp unchanged. The test did not establish PID
  alias safety or a cold epoch. The vendor flush-tail fixture likewise did
  not establish a CLOSE/FIFO/late-TxS receipt.
- **ROM boundary remains unproven for scan recovery.** The Method1 ROM
  observation records the init owner's provenance. The quiesce stage checks
  IRQ masking, DMA idle, completed software joins and empty host queues.
  Those observations do not establish that the ROM cannot deliver an ACK
  from the previous operation after RX is reopened. A scan recovery proof
  must bind the old-event drain and new RX/control-ring ownership to the
  same hardware transition before clearing the checked-ID quarantine.
- **PASS, ordered boot transition in host fixtures.** On `1f22f650`,
  the [ROM drain generator](../../tools/iot/prepare-mcu-boot-pse-drain.py)
  inserts a live PSE/RX drain before DMA stop and a final discard after it.
  The [ring transaction](../../tools/iot/mcu-boot-ring-transaction.inc)
  checks the same ticket at quiesce, RX refresh, control-ring retirement
  and ring rearm. The [hardware coordinator](../../tools/iot/mcu-boot-hardware.inc)
  then checks that ticket while initializing the controller, restarting RX,
  starting DMA and unmasking IRQ. CI #1572 reported PASS for the composed
  ROM actor at 19:03:26 UTC, ring transaction at 19:03:28 UTC and frozen
  RX restart at 19:03:28 UTC. These tests inject hardware observations
  and exercise the boot path. A same-transition WR1200JS trace for scan
  recovery that ties the final discard to the first reopened RX events
  remains missing.
- **NOT RUN, device recovery after scan.** Admission still needs evidence
  that an old ACK or late TxS cannot be accepted for a new operation after
  scan, close, or restart. Preserve Main/Guest behavior and the vendor ROM
  contract when extending this path.

- **PASS, host RX field and sequence comparison.** A local fixture used
  the SDK EVENT_RXD definition and the comparison from
  `prepare-mcu-rx-direct.py`. For each sequence from 16 through 255 it
  tested every possible request byte and accepted only equality, including
  rejection of low-nibble aliases. This covers the decoded field and
  comparison. MCU acceptance and echo, command lifetime and the full
  scan plus restore budget remain unverified.

**PASS, historical device firmware identity.** The owner-provided boot log
for Standard #1565 (`2818c80b`) records `FW Version:CL173766_R` and
`FW Build Date:20171110105932` at 22:06:24 with WiFi firmware download
success. These match the E2 image in the
[MCU evidence inventory](../evidence/WR1200JS-CONFIG-ID-BUDGET.md).
This identifies the firmware on that historical boot. The log contains no
command/ACK trace showing successful use of an ID above 15. Record the
firmware identity again alongside the candidate's scan trace.

**Physical read-only inventory (2026-12-01).** SSH reported product
`WR1200JS` and Standard `4.4.198.9-1566_df64e7f9`. Its boot log records
`CL173766_R` / `20171110105932` and a successful WiFi firmware download.
The interface inventory has `ra0` and `ra1` and no `ra2`. No checked-command
sequence trace was found in syslog, and tracing events were unavailable at
the existing debugfs path. MCU echo above ID 15 and full scan with ra2
recovery remain NOT RUN. The test needs an instrumented IoT candidate
with the checked command and ACK path visible on the device.

**PASS, local diagnostic image packaging.** The MCU diagnostic TRX has
SHA-256 `18da0f6b745fedad43ec8e3e0fbbc0d29fd607b31a63ba6fa3e9af4fd9143a42` and is
14,534,906 bytes. It tags a checked MAC read with bit 7 and
retains the original ledger reservation. The receive path logs a matching
full ID or its low-nibble alias. Only the exact ID can match the pending
checked command. This tests MCU echo and leaves full-scan budget expansion
for separate verification. Driver startup and MCU echo are NOT RUN.

For the updated local diagnostic TRX (SHA-256
`561d098d1027e56c1f0393a54d4f55aa70bdff16517d8b2c1fcf6ae43e1c2896`),
record the complete boot log before interpreting the MCU diagnostic.
The `checked MAC read id=... slot=...` line records allocation before
TX submission. If absent, the high-ID test is NOT RUN. If present without
a corresponding RX line, the echo is unverified. A low-nibble RX match
is a rejected alias. An exact RX ID is evidence of full-byte echo for that
command when the response type and successful read completion also match.
Neither a logged allocation nor a raw RX line proves full-scan recovery.

## Physical radio restart on the diagnostic image

**FAIL, Main 2.4 GHz restart.** The physical WR1200JS booted
`1587_3e9408bf` with the diagnostic MT7603 module (installed hash
`ee4ce39ae69477ae2e5da53901540a87192d2e8223e5f0db0d7a3fe44fd3b859`).
The boot log shows ra0 reaching bridge forwarding. On December 3 at
17:13:40 router time, Band Steering reported Wi-Fi restart failure.
At 17:13:52 three recovery attempts refused Main close stage 2. The
logged `virtual_down=1` is the failure return code. The distinct
`virtual_down_stage=1` means the virtual interface count was already
decremented. Both physical shutdown substages remained zero. In the
snapshot, ra0 and ra2 were down and rai0 was up.

The logs do not identify whether the first refusal came from close
ownership admission or early RX shutdown/readback. The IoT backend
registration error is a separate observation. Record those refusal
reasons independently before changing ownership, RX or ACK guards.
No expanded-ID diagnostic command was logged. MCU echo and full scan
remain NOT RUN. The owner has the raw logs in the Desktop WR1200JS
radio-audit directory.

**FAIL, controlled ra0-only retry.** At 17:47:15 router time on the same
image, ndo_open claimed the retained recovery operation (attempt 4), but
physical close again stopped at stage 2. The netlink command returned
EPERM and both ra0 and ra2 remained down. rai0 and wg1 remained up, and
SSH was reachable for the post-test captures. The owner has full before
and after logs in Desktop WR1200JS/ra0-retry-20261203-164654.

The edit backend registration failure has its own checks: prepared
snapshot/readback capability, duplicate installation and existing
continuation or radio/shutdown ownership. The single runtime message
does not identify which condition failed. Investigate that path
independently of the reproduced ndo_open failure.

**Source ordering narrows the stage-2 refusal.** On MT7603/HIF_MT,
`wr_iot_mt_prepare_close_rx()` sets `mt_radio_off_stage=1` after both
RX readbacks pass and before `wr_iot_nettask_data_exit()` is called.
The recorded failure still had `mt_radio_off_stage=0`. Assuming no
concurrent stage reset, a later data-task shutdown refusal does not
explain that snapshot. Prioritize close admission and RX preparation.
This is a source-based inference. A fresh physical trace with the
diagnostic markers is required to identify the failing condition.

**Delivery constraint.** Diagnostic CI #1594 runs in reports-only mode.
At `62de72ce`, the experimental packaging exception requires that mode,
and the diagnostic upload excludes every TRX. A green run therefore
cannot supply the download requested for physical acceptance. After
the radio fix is verified, use an explicit final candidate artifact
path tied to the verified TRX hash. Do not select the baseline Standard
TRX from the same run as the IoT + WG2 deliverable.

**Confirmed build-time blocker in the installed diagnostic module.**
The local module with the same SHA-256 as the router's module disassembles
`wr_iot_mt_prepare_close_rx()` to an unconditional return of zero.
The source selects this refusal under `LOAD_FW_ONE_TIME`, enabled by
`HAS_LOAD_FW_ONE_TIME=y`. CI #1594 passed, but the three RX register/disable
markers were absent from the compiled module, consistent with the early
return eliminating that code. Any checked close reaching RX preparation
in this build must fail before recording stage 1. This explains a hard
blocker on the path, although the old live log cannot rule out an earlier
admission refusal. Preserve the guard until the firmware-load and
AGG_TEMP command/ACK contracts are validated for the replacement path.

**Kbuild follow-up.** The #1595 linked module still lacked both RX
readback markers. The MT7603 Kbuild wrapper adds the compiler definition
directly in two places, independently of the vendor configuration
variable. Revision `54bc8c8e` removes both additions in the isolated
wrapper and requires both readback markers after target linkage.
[CI #1597](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47173651870)
tracks this change. Physical restart and MCU ACK behavior remain unverified.

**PASS, isolated reload candidate linkage and image checks.** CI #1597
on `54bc8c8e5db9fa3100bc4a6e0a198e2b71d37752` retained both checked RX
readback markers. The downloaded MT7603 module SHA-256
`6a426819163c2b7f1920ee5e00c4a78509633b89afc1f184710ee0dbfbd688fd`
matches the installation report. The IoT and WG2 reports identify the
same 14,576,700-byte TRX at SHA-256
`bb0cff5137aa2b861092556871011bc0a1daea9e2d0da7f691666ced2c49819d`.
The run retained reports only. A deliverable diagnostic image is
needed for a separately authorized physical test. ra0 restart and MCU
ACK behavior on hardware remain NOT RUN.

## Full-scan acceptance on WR1200JS — NOT RUN

Record the exact TRX SHA-256, detected MCU revision and loaded firmware
fingerprint, configured legal channel list, and starting sequence-ledger state.
Capture ordered command submission, ACK, timeout and retirement events by
operation, channel and sequence, including the return to the operating channel.
A scan passes only if every configured channel completes, both checked
commands per channel are accounted for, and the final restore commands complete.
Any exhaustion must still refuse the next command before submission.

After returning to the operating channel, confirm periodic ra2 beacons and
reassociation, DHCP and bidirectional traffic on ra2 with isolation intact.
Capture Main/Guest continuity and beacon/DTIM observations across the same
test. If an epoch boundary occurs, correlate old-event drain and new ring
ownership before the first reopened RX event. Record repeated scans and an
exhaustion control separately. Use only a separately authorized device test.

## Saved configuration and boot integration

The isolated runtime report still sets `configuration_flash_bound` and
`configuration_loaded_promotion_bound` to false. These fields are distinct from
the native flash readback capability and from the presence of the boot selector.

Local WSL host checks passed for the staged configuration units, the saved
record selector and the guarded native saved store. The checks cover malformed
records, native read/write errors, stale identity and fallback only on proven
absence. They use host fixtures and do not verify persistence across a physical
reboot or that the loaded configuration is promoted by the running driver.

The #1572 generated-MBSS fixture confirms that OPEN uses the requested
SSID/key and an owned third-BSS ticket. A key mismatch or Main/reset
revalidation failure prevents the first raw OPEN. The mutation fixtures
exercise the native wrapper boundaries and admission predicates separately.
The key matcher fixture uses the pinned MediaTek WPA2 derivation and four
independent reference vectors. These checks cover admission and comparison,
with modeled hardware and no evidence that boot selection remains bound to
the active profile across all later driver writers.

Before marking either binding complete, verify the target save path against
flash readback and trace the saved record through boot selection, loaded profile
validation and driver activation on the same revision. Exercise both ON and OFF
and confirm that reload or rollback preserves Main/Guest. Device checks remain
NOT RUN.

## Diagnostic TRX and read-only router checkpoint (2026-12-03)

- CI #1598 (run 47178841398, source fa69f46bb23129bf57f7a0c5653efbc7455cc71b)
  completed successfully. Its explicit diagnostic upload is scoped to the
  isolated IoT/WG2 branch. TRX download and Desktop SHA-256 readback: PASS.
  Artifact 15763626929, 14,576,820 bytes, SHA-256
  `9a0f6ad19b5c064e7a7802a4b22f50059d8c0b13f738237b10b5422a30b904fb`.
  The exact-revision CI verification report confirms board structure, full ROMFS
  extraction and dependency closure. Production promotion and physical runtime
  remain unverified.
- Read-only SSH collection: PASS. The local archive
  `Desktop/WR1200JS/IoT-SSH-logs/20261203-195511.zip` contains five check
  outputs. The router reported ra0, ra1 and ra2 down, with RX/TX counters
  on wg1. The log recorded a failed Wi-Fi restart and a retained recovery
  owner after three attempts. These observations precede the #1598 image.
- Local extraction of the #1598 TRX: MT7603 module is ELF32 little-endian
  MIPS, SHA-256 `58d984a473e4ce957d660046c519ac59c648a70a84d949af28a256e9d0119188`.
  It differs from #1597 and contains both checked CLOSE RX readback diagnostic
  strings. Their execution on hardware remains NOT RUN.
- #1598 ROMFS under MIPS BusyBox/QEMU: WG2 lifecycle and VPN server/export
  fixtures both PASS (exit 0), with mocked network operations.
- Physical acceptance of the #1598 image: NOT RUN. First record ra0 startup,
  client traffic and a repeat Wi-Fi restart. Then verify full scan and ra2
  recovery with ACK protection intact. Test concurrent wg1/wg2 handshakes,
  wg2 forwarding/DNS, and wg1 continuity during a wg2 restart separately.

## #1598 physical MT7603 observation (2026-12-03)

The read-only SSH archive `20261203-202736.zip` matches the installed
MT7603 module SHA-256 to the #1598 TRX. The boot journal shows ra0 reaching
br0 forwarding. Client traffic was not tested. The repeat Wi-Fi restart
failed and ra0, ra1 and ra2 were down at collection. wg1 had RX/TX counters.

Checked close passed its ARB_SCR RXDIS readback and then refused
ARB_RQCR=0x00000191 before advancing the radio-off stage, on three attempts.
The vendor header defines bit 0 as RX_START, and bits 4, 7 and 8 as
RXV_START, RXV_R_EN and RXV_T_EN. The vendor ASIC_MAC_RX false branch
sets RXDIS in ARB_SCR and clears only RX_START in the outgoing ARB_RQCR
value. Its unconditional TRUE return does not verify that the write took
effect. The observed value proves the checked predicate did not hold
at readback. It does not establish why bit 0 stayed set or whether the
register exposes command state versus RX idle state on this silicon.
Preserve the refusal until the register semantics or a measured,
independently verified RX quiescence condition is established.

## RX refusal trace build #1599

CI run 47186081324 uses `12b9225d7df9eb80c393f0aea3b24b355b1903b8`
in reports-only mode. The generator records ARB_RQCR, ARB_SCR and
WPDMA_GLO_CFG on the existing refusal branch and samples them again
after 50 us. Local C fixture: PASS (exit 0), including a simulated late
clear with the original refusal preserved. Target and device results
are pending at this checkpoint.

For a later authorized device test, capture both tuples from the same
attempt. A late RX_START clear gives evidence about timing. A persistent
RX_START with RX_DMA_BUSY clear shows that the sampled flags differ,
without proving the MAC cannot enqueue another frame. A persistent busy
bit or invalid register read keeps the stop condition. Keep the MCU ACK
and ring ownership checks in every case.

## WG2 reapply and rollback audit

The #1598 target fixture verifies that an invalid preflight or failed
interface deletion preserves the existing instance. It also verifies
cleanup after failure to start the replacement or install its firewall
rules. In the latter case the fixture explicitly expects wg2 to be absent
(status 4). This is cleanup, not restoration of a previous working instance.

Classic Apply commits desired NVRAM before queuing the RC operation.
RC logs an apply failure but does not restore the old address, desired
enable value or interface. Acceptance of rollback requires an active
wg2, a valid changed profile, then an injected start or firewall failure
after the old interface is removed. Verify restoration of the previous
address, port, peer set and firewall rules or report a distinct restoration
failure. Verify persistent settings across reboot separately, and confirm
wg1 SSH continuity throughout. These restoration checks remain NOT RUN.

For Windows full-tunnel acceptance, verify imported AllowedIPs is
0.0.0.0/0 and the exported IPv4 resolver is reachable via the intended
wg2 path. Test IPv4 connectivity to the router, WAN traffic by address,
a DNS query to the chosen resolver and HTTPS by hostname separately.
Observe IPv6 routing separately because this export does not configure
::/0. The wg2-specific INPUT path allows echo requests but does not add
router DNS access, so a router-address DNS test requires separate policy
and service-listener verification.

## Local MCU sequence tests

The reservation and slot fixtures extracted from `12b9225d` passed
with address and undefined-behavior sanitizers. The slot fixture covered
32,768 occupancy masks and 16 cursors. A separate fixture using the
retained local diagnostic driver and current worktree test code rejected
an old successful ACK across 30 later allocations. Its negative control
confirmed that a matching stale ACK can complete a new request if ID
retirement is bypassed. These fixtures do not establish physical ACK
width, full 11/13-channel scanning or ra2 recovery on #1599.

The retained driver's TX and RX MCU descriptors both declare an
8-bit sequence field, but the reservation ledger and boot witnesses
limit checked IDs to 1..15. The #1599 change observes RX refusal and
does not add a physical sequence-width probe. Before expanding the pool,
require an isolated read-only MCU command with a lower-ID control and
a fresh higher-ID challenge, match the full returned ID and payload,
and stop on timeout or truncation. The same command/ID pair must not be
reused in the same unproven epoch. Full 11/13-channel scanning remains
a distinct acceptance test after radio restart recovery.

## #1599 radio-off path coverage

The prepared source shows two independent RX_START gates: at initial
RX preparation and after the checked MCU radio-off command, before PDMA
disable. The #1599 two-sample instrumentation covers the first gate.
A recovery change at that gate alone cannot establish complete stop or
restart. If the second gate refuses, verify that retries stay at stage 3
and never replay the already acknowledged radio-off command. The local
checked-off fixture covers stage-3 retry without MCU replay; the first-gate
trace fixture covers the instrumented refusal. Integrated device behavior
remains NOT RUN.

## Host model for delayed RX stop

A local C model passed with the vendor masks RXDIS (bit 9), RX_START
(bit 0) and RX_DMA_BUSY (bit 3), and address/undefined-behavior sanitizers.
The modeled delayed path advances only on a valid second observation
with RXDIS still set, RX_START clear and RX DMA idle. It refused a
persistent start bit, still-busy DMA, lost RXDIS and invalid register
reads. This models a possible recovery predicate only. #1599 still
returns failure on the original refusal and uses the second sample for
diagnosis. Exact target artifact and physical application remain open.

## #1600 two-stage RX diagnostics

[CI #1600](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47192748549)
passed for `d4c84a1e0eb8e32c337e04356804ca3b70f22732`. Both complete
50 us RX diagnostic format strings were verified in the downloaded MIPS
module. Its SHA-256 matches the staged ROMFS entry:
`4e434ec70191de2366a46a71f5bda78cb94b8fa20b0b4edc0844f4435efd9814`.
The report records a 14,571,248-byte diagnostic image with SHA-256
`8cad339921ce093f77ea28b9585614cb1ba81b594d1998f1395c407143d02d0a`.
The run retained reports only. Physical RX register behavior, radio
restart and IoT acceptance remain NOT RUN on this revision.

## #1601 downloadable diagnostic image

[CI #1601](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47351397347)
passed for `eee50b7a72bf35e0345688f4ee1a3213c01f01b0`. Desktop TRX:
`WR1200JS-IoT-WG2-DIAGNOSTIC-1601-eee50b7a.trx`, 14,571,372 bytes.
TRX SHA-256: `e2158167eb2ae02a0c35e6a7f2733dcaf9594dde144280491662630e38a80027`.
Extracted MT7603 module SHA-256:
`658f2e980b2804476c4b01cb26f2cff48842479c9c606e34643bc43e9d255479`.
Both two-sample RX markers and the WG2 client table, saved-peer
selection and sequential requests were verified in the actual ROMFS.
Local verification: PASS for uImage header and payload CRC, SHA-256 and
partition size. The WG2 lifecycle and VPN export fixtures both passed
under MIPS BusyBox/QEMU using scripts extracted from this TRX, with a
mocked network. RX refusal and retry simulations passed on the #1600
prepared source, the radio code predecessor of #1601.
Physical verification: NOT RUN. In a separately authorized test, match the
installed module hash, archive the pre-restart and post-restart SSH
snapshots, then classify initial ra0 traffic and restart recovery separately.

## #1601 physical RX observation (2026-12-04)

SSH reported `4.4.198.9-1601_eee50b7a`. In all three initial checked
close attempts the before/after 50 us tuples matched:
ARB_RQCR=0x00000191, ARB_SCR=0xb0000201, WPDMA_GLO_CFG=0x52000875.
RX_START (bit 0) stayed set and RXDIS (bit 9) stayed set. Both DMA busy
bits (1 and 3) were clear in these samples. The first RX gate refused;
there is no post-ACK receipt for these attempts. A 50 us wait alone is
insufficient for this observed failure. An idle DMA sample does not
prove the MAC can no longer enqueue. Keep the existing gate until the
register write and MAC ingress behavior are understood.
Archive: `IoT-SSH-logs/20261204-160622-1601-check.zip`.

## #1602 ARB_RQCR write witness

Source `45eaf2647388a0d53f458eb8372b81a0e0ddb60f` adds an immediate
readback beside the vendor ARB_RQCR write in the MT7603 MAC RX-stop
path. The adapter clock flag is sampled before calling the write macro.
A host fixture distinguishes an unavailable PCI clock, a retained start
bit and a cleared start bit. No close or ACK predicate changes.

CI #1602 passed. The downloaded MIPS module contains the new write
witness and both existing refusal markers. Its SHA-256 matches the ROMFS
staging entry: `f934173656f5d9bbdea1f7a3cfbf946d822fe7a762dcf6a9fca0dcea178cf149`.
CI verified a 14,573,468-byte image with SHA-256
`f3179298cc9c6bcbac80f5614c0d0573911ab48d88ff1e616bf63b93c0cff325`.
This run retained reports only. Physical witness: NOT RUN.

Interpret the physical witness together with the close samples. With
the clock flag set, the normal MMIO accessor may skip the write and
return a synthetic zero from the read. With the flag clear and intended
0x190 followed immediately by 0x191, the sampled write operand is
correct but readback did not match. If immediate readback is 0x190
and the outer close observes 0x191, investigate later writers or
hardware reassertion. In every case retain current fail-closed checks
until the cause is established.

## #1606 physical checked CLOSE result

Source `413cd16aad5a17cbf02c21e78487fcccc690a537`. Installed MT7603
module SHA-256 matched the diagnostic TRX:
`384b1ef9ced9f1b702f5b8c3a733adaece59f7e81ff243e947bab005d0617b59`.
The pre-ACK witness recorded write operand 0x190, immediate readback
0x191 and PCI clock-off flag 0. The RX_START bit persisted after 50 us.
Recovery then reached mt_radio_off_stage=3 (MCU radio-off acknowledged).
All three attempts refused at the post-ACK ARB_SCR check with 0x00000000
before the WPDMA disable/poll. ra0/ra1/ra2 were down. Archive:
`IoT-SSH-logs/20261204-195539-1606-check.zip`.
The pre-ACK clock sample does not establish post-ACK clock state. The
zero readback alone cannot distinguish the accessor's clock-off fallback
from a zero register value. No extra restart was performed.

## #1611 physical result and MAC shutdown dependencies (2026-12-05)

- Image verification: PASS for d38ae051. Device module SHA-256 matched
  the TRX: `5af1a36e3a271b5066d228f20f5ecb859f0d76f1dd551336bc1348b3ed5a092b`.
- Physical radio recovery: FAIL. All three attempts read ARB_SCR=0 and
  bPCIclkOff=0 both before and after post-ACK AsicSetMacTxRx. The first
  read is already zero; the observed zero is not caused by the known
  software clock-off fallback. ra0, ra1 and ra2 were down.
  [Published device evidence](https://github.com/Andrzej1973/padavan-4.4.198/issues/6#issuecomment-7433958399).
- The vendor shutdown path disables RX before MCU radio-off and moves to
  WPDMA disable after that command. The checked path stops earlier on its
  post-ACK TXDIS/RXDIS receipt. PSE empty, RX discard, DMA start, RX
  restart and IRQ unmask also require both ARB_SCR bits. A change confined
  to the first receipt would leave those later checks unresolved.
- The next diagnostic should collect paired samples of ARB_SCR and a
  relevant PCI/WPDMA register on either side of the same acknowledged MCU
  command, under the existing transition owner. A late sample alone does
  not demonstrate accessibility at ACK time. No physical execution of a
  revised sequence has been performed.

## #1611 extended device collection and #1612 follow-up

Nine read-only SSH checks passed on 2026-12-05 at 08:18 Warsaw time.
The installed module still matched #1611 and ra0/ra1/ra2 were down.
The two zero SCR samples bracketed AsicSetMacTxRx after ACK, not the
MCU command itself. The earlier WPDMA sample was from RX preparation.
[Published log extract](https://github.com/Andrzej1973/padavan-4.4.198/issues/6#issuecomment-7434044192).
Full private archive: `IoT-SSH-logs/20261205-081808-radio-full.zip`.

[CI #1612](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47493209550)
runs reports-only on `9876f7e5da20d7c00bfa9b6664df079b63c9363c`. Its
new marker records SCR, WPDMA and the PCI clock flag on either side of
the same MCU command, with the return code and no additional command.
Host simulation: PASS. MIPS artifact and physical measurement: pending.

## #1613 downloadable diagnostics and VPN image

[CI #1613](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47495118099)
passed on `00cf772ce10a4b97729273059eb00eed52b43dd1`. Artifact
15923485182 was downloaded and verified locally.
TRX SHA-256: `cc6464b28ff88acc4fa4253953a26bb4dc406a947fdceefa1666892da811f7f2`.
Size: 14,579,392 bytes; header and payload CRC passed.
The separately uploaded [distribution notices](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47495118099/artifacts/15922797716)
come from the same successful workflow and commit. The Dropbear and tcpdump
license files and the component notices matched the three source files by
SHA-256. The ROMFS DoH license matched the source copy, and the Zapret2
license matched the previously verified release checksum.
Extracted MT7603 module SHA-256:
`8c75e0a0f61dba34699d2616d6c04d8ddfc6608045c598170774df8b127f4217`.

ROMFS verification confirmed the trace bracketing the MCU command
(SCR/WPDMA/HCR, transition, elapsed ticks, IRQ mask and RX DIDX),
WG2 rollback markers and the Classic navigation/form changes.
WG2 lifecycle on packaged MIPS BusyBox ash under QEMU: PASS (exit 0).
The exact-revision fixture exercised preflight, startup, rollback on
injected failures and wg2 ownership with mocked networking.
The same fixture verified wg2 peer-export metadata for a saved peer
and refusal for an unknown peer under MIPS BusyBox ash. The separate
packaged wgs.sh fixture passed under QEMU, and the shared WG/AWG QR and
.conf fixture passed at the exact revision. A Node fixture ran the Classic
wg2 export function with a real X25519 key pair and a mocked HTTPD reply.
The QR and .conf payloads matched, and the request carried only the peer
public key. The packaged Wi-Fi QR renderer produced three VPN matrices
(WireGuard, AmneziaWG and UTF-8) that jsQR 1.4.0 decoded byte-for-byte.
Classic wg2 HTTPS export, scanning on a client and Windows import remain
NOT RUN end to end.
Physical tests: NOT RUN. On an authorized device test, match the
installed module hash and capture the paired trace from one transition
before interpreting the MAC/DMA state.

The read-only #1611 baseline captured on 2026-12-05 contains three
post-ACK MAC-stop observations with SCR zero before and after the call,
followed each time by the checked TX/RX readback refusal. An earlier
RX-stop line shows SCR nonzero with RX_START still set after 50 us.
Those lines lack a shared transition identifier. They do not establish
when SCR changed relative to the MCU command. In #1613, the paired line
brackets the checked helper call, includes its result and ticket serial,
and is emitted only if the NIC is still present after the call. The line
is rate-limited.

For the authorized #1613 test:

1. Capture the firmware revision, loaded-module identity and kernel log before
   the Wi-Fi restart. Keep the baseline and post-restart captures together.
2. After one restart, preserve the complete `MT7603 checked radio-off: result`
   line with its transition number, elapsed ticks, paired SCR/WPDMA/HCR, IRQ
   mask and both RX DIDX values. Keep neighboring refusal and MAC-stop lines
   in order. An absent line is missing evidence, not a zero register value.
3. Record whether Main and Guest return and a Main client can associate and
   pass traffic. If they do, run a full scan for the configured regulatory
   channel set and verify ra2 reconnect, DHCP, traffic and isolation afterward.
4. Record fresh handshakes on wg1 and wg2. Keep an SSH session through wg1
   during an authorized wg2 restart. In Internet-only mode verify IPv4
   egress and DNS, and verify that new LAN connections are denied. In Full
   mode verify LAN access and repeat egress and DNS checks. Record IPv6
   behavior on the client separately: the full-tunnel profile exports
   0.0.0.0/0 and leaves IPv6 routing to the client.

## #1615 physical checkpoint

Firmware 1615 (64290282) was observed over read-only SSH. Radio recovery:
FAIL (ra0, ra1 and ra2 DOWN). Transition 10 returned success across the
checked MCU helper: SCR b0000201 -> 00000000, WPDMA 52000875 unchanged.
The new post-ACK WF_ARB diagnostic ran and mt_radio_off_stage reached 4.
The outer close then retained its owner after three retries with
shutdown_stage=6 and virtual_down_stage=1.

The first call after publishing shutdown stage 6 is
wr_iot_ap_release_after_join in the AP path. Later close operations can
also fail while that stage remains set. The current log cannot distinguish
the release guard (ticket/IRQ, joined tasklets, or drained MCU owner) from
a later failure. Keep the ownership guards and capture the failing branch
before considering a behavior change. WG2 lifecycle on packaged MIPS
BusyBox under QEMU: PASS. Concurrent physical WG1/WG2: NOT RUN.

## #1615 reboot reproduction

[Physical evidence](https://github.com/Andrzej1973/padavan-4.4.198/issues/6#issuecomment-7436589881):
new boot ID confirmed; radio recovery FAIL. On the fresh boot ra0 reached
br0 forwarding before a later close stopped at shutdown stage 6.
The intervening 5 GHz restart and Band Steering messages identify a
sequence, not the RC caller. Check scheduled state and the Band Steering
startup apply separately before changing either path. WG1 was up after
the reboot; WG2 coexistence remains NOT RUN.

## #1616 close failure diagnostics

[CI #1616](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47508027202)
was queued on 4c73f1605f604a7460d9b7de6ca8afe3d2cd3b18. The four-file
change adds diagnostic output while preserving the release and replay
guards. In the new ROMFS, check for both message strings in mt76x3_ap.ko
before using the image for an authorized test.

After the first failing close, retain the original transition and the
earliest refusal line. AP release reports ticket-or-irq, tasklet-join,
mcu-owner or tasklet-recheck. A changed owner at final close completion
has a distinct message. Repeated outer stage-6 failures can follow the
initial refusal; retain the preceding kernel lines for diagnosis.
Target and physical verification: NOT RUN at this checkpoint.

## #1615 concurrent VPN runtime

PASS: read-only SSH over WG1 observed fresh WG1 and WG2 handshakes
(95 s and 6 s at the same snapshot). The Windows route via Gist returned
HTTP 401 from the router with the temporary peer-scoped WebUI rule.
The WG2 profile was saved to flash when provisioned. SSH over WG2,
post-reboot persistence, uninterrupted WG1 SSH during a WG2 restart,
and WG2 internet routing/NAT/DNS remain NOT RUN or unverified.
The installed ra2 was still DOWN.

## Classic IoT save and commit controls

Commit 1787f81 gives the IoT page one local Save action for RAM and
uses the existing banner Write control on that page for the saved
profile. Write obtains a fresh authorized view and uses KEEP plus the
returned profile, including its desired-enabled flag. Unsaved form
fields are excluded. Runtime activation remains a separate action.
PASS in Edge with mocked HTTP responses and in the host DOM fixture.
Real device RAM/flash readback, reboot persistence and activation:
NOT RUN for this revision.

## #1615 IoT configuration failure boundary

Read-only SSH found wr_iot_config_v1 empty after the reported RAM save.
The applied runtime flags were unset and ra2 was DOWN. The Classic
activation button requires a configured view and an active edit lease.
The server issues the lease for 120 seconds, and the #1615 form stops
submitting after 110 seconds. There is no observed HTTP result for the
reported attempt, so expiry, request rejection and RC admission remain
distinct possibilities. Subnet validation passed for 192.168.40.0/24
against the observed LAN and VPN ranges. Host boot and runtime edit
fixtures passed with mocked hardware; the radio path remains unverified.

## #1620 IoT save acceptance

CI #1620 (47520866894) builds 96b7807893972e999d9c67d9d705a25046cbe43b.
The form renews an expired lease on RAM Save and keeps the draft if the
returned profile fields still match the original view. The browser
fixture passed renewal, and the HTTP/RC fixture passed a first ON save
and readback with synthetic credentials. On hardware, confirm
STORED_RAM and an enabled configured view before testing activation;
otherwise retain the exact HTTP result without request fields or keys.
The #1615 device reported BssidNum=3 for MT7603 and created ra2.
With Band Steering disabled, ra0 stayed up and ra2 remained down with
no applied profile/network/firewall flags. The read-only diagnostics
script ran on that device's BusyBox without installation. For #1620,
verify the executable in the downloaded ROMFS before attributing that
check to the packaged image. During physical acceptance, confirm a
client association and lease, permitted IoT DNS/WAN, denied LAN/router
administration, and recovery after scan and reboot.
The #1619 predecessor ROMFS contained the WG2 SSH rule and both MT7603
close diagnostics. No hardware result is attributed to either image.

## #1621 artifact and acceptance boundary

CI #1621 passed at 068acc6cc689496061c08666e63ed287d14d9ca3.
Artifact 15935082394, 14,577,324 bytes. TRX SHA-256:
3cfffd42f82f20784af0186626fd4620812a392c814397b484a9211285a8437c.
Installed ROMFS mt76x3_ap.ko SHA-256:
35274a3873f7bb4de5cddd659d9a791a74da552cc057dba59878e94ffe3b722d.

PASS: header and data CRC, board identity, SquashFS offset, and
1,610,068 bytes of headroom against the observed WR1200JS partition.
ROMFS contains the executable diagnostics, both close-refusal messages
and the WG2 SSH rule. Exact-revision fixtures passed against the shipped
IoT JavaScript and WG2 script (MIPS BusyBox under QEMU). Physical #1621:
NOT RUN, including saved ON readback, ra2 association/DHCP/isolation,
scan/reboot recovery, Band Steering and WG2 SSH/WG1 continuity.

## WG2 lifecycle working-tree fixture — 2026-12-05

PASS `python3 -B tools/check-wg2-server.py` for the untracked working-tree
server script. The test uses mock network, firewall and NVRAM commands; it
covers startup verification, ownership refusal, subnet/port preflight, peer
management, firewall refresh and rollback after start/firewall/commit failures.
This does not bind the untracked script to CI #1621 or prove behavior on the
router. WG2 SSH, WG1 continuity through WG2 restart, simultaneous fresh
handshakes and Internet/DNS forwarding remain NOT RUN for this script.

## Live #1615 IoT readback and activation follow-up — 2026-12-05

The installed device reports firmware `4.4.198.9-1615_64290282`. Through the
authenticated Classic IoT page, a fresh read returned a configured desired
profile: enabled, SSID `RouterHome-IoT`, gateway `192.168.40.1/24`, DHCP
`192.168.40.100–199`. This is a current configuration readback; it does not
prove that the value is stored in flash or that the network is active. It
supersedes the earlier empty-record observation only for this readback.

One authorized “enable saved profile” request was sent. The page returned
“Результат невідомий або потрібне відновлення”. No retry was sent. The latest
read-only snapshot at router display time 16:48–16:49 GMT+0200 showed:

- `ra2` exists with `operstate=down`, no carrier and all RX/TX counters at 0;
- `br0` contains `eth2`, `rai0` and `ra0`, but not `ra2`;
- `ra0` remained up and carried traffic; WG1 and WG2 interfaces had counters,
  but fresh simultaneous handshakes and SSH continuity were not measured in
  this snapshot.

The new fixed `iot-runtime-state` helper confirms the opaque saved-config
record is present but `wr_iot_enable`, `wr_iot_ssid`, `wr_iot_profile_t`,
`wr_iot_network_t` and `wr_iot_firewall_t` are unset. Combined with the page
readback, this confirms desired configuration is readable but not promoted to
runtime. It does not distinguish RAM from flash persistence or reveal which
activation phase refused.

The refreshed WebUI system log contained no IoT activation, RC refusal or
recovery event after boot. Its relevant MT7603 lines were from startup on
November 29. The live status route `/wr_iot_result.cgi` responded to a
read-only synthetic ID with `state=unknown`; this proves that the endpoint is
reachable, not the result of the real transaction.

Installed `/www/classic-iot-config.js` SHA-256
`b1797e6e0a153144d8c9cbdf7116a73c09ae6beebc961cc2e635c9d867f41ef9` matches
`HEAD:tools/iot/classic-config.js`. The current local candidate is
`592cb78148c2496464c491c182626a2f1a74b25bfa1a4a130c9cdeb71303081d`. It now
distinguishes `recovery_required`, `unknown`, status-query failure and mismatched-ID
responses, displays the request ID, and never replays an uncertain request.
Its Classic DOM regression passes; it is not built or installed. The installed
client still collapses failed/unknown/nonterminal results to one generic
message. The request ID, HTTP result and terminal RC state from the physical
attempt were not captured; the exact cause remains unknown. The 110-second
browser lease limit did not expire during this attempt: activation was
requested shortly after reading the profile.

In the firmware source corresponding to build `64290282`,
`WR_IOT_RESULT_RECOVERY` serializes as `recovery_required`. The local client
handles this exact wire value (and the older `recovery` alias) distinctly.

Focused host checks passed: Classic DOM, HTTP edit route, edit lease, Save
facade, status endpoint and RC runtime. The aggregate
`python3 -B tools/iot/check-config-edit-suite.py` exited 1 in the Modern
preview fixture at `tools/webui-preview/check_modern_iot.js:49` because
`iot-save` was undefined. Its Classic/RC checks had already passed. This is
not firmware or device evidence and Modern is outside the current Classic
firmware scope.

**Acceptance status:** desired-profile readback PASS; activation FAIL;
`ra2` association, DHCP, Internet/DNS, LAN and router-service isolation,
flash persistence, scan recovery, reboot recovery and reboot acceptance NOT
RUN. Do not retry the uncertain request. Next diagnostic image should retain
the request ID and report status CGI state plus RC activation phase/refusal
without logging credentials. Run it only after image identity and device-test
authorization are confirmed.

## WG2 route and handshake check — 2026-12-05

Read-only SSH to `192.168.31.1` succeeded, but the router saw source
`192.168.30.201` (WG1), so this does not prove SSH over WG2. Windows had only
the RouterHome adapter UP and no explicit route for `192.168.31.0/24` or
`192.168.31.1/32`. A router handshake snapshot at epoch `1796486256` showed
WG1 timestamps `0` and `1796486209` (one fresh at 47 s); WG2 had only
`1796478591` (7,665 s old). Current simultaneous fresh handshake: FAIL.
WG2 restart continuity, WG2 Internet/NAT/DNS, and actual SSH via WG2: NOT RUN.
No tunnel was toggled and no service was restarted. Repeat after Gist is
active on the Windows client.

## #1629 mailbox and Band Steering follow-up — 2026-12-06

The fixed read-only helper returned a recognized desired configuration record,
ra2 down, no br-iot, and carrier reported by ra0 and ra1. The mailbox result
for request ea84e62a9e79c6c4cbe4a58b2702bde0 was state 4 (REJECTED in the
43dc1082 control-record enum). State 5 denotes RECOVERY and is distinct;
the earlier WebUI recovery screenshot shows a different request ID.
The mailbox result identifies a rejection but does not encode the failing
phase. Band Steering was disabled (wr_bs_enable=0), with no matching service
process visible. This proves ra2 can remain down while Band Steering is off.
The diagnostic candidate 1a5e42d1 includes request-scoped logging; its
runtime behavior is pending physical verification. No device state changed.

## #1629 controlled Band Steering apply — 2026-12-06

The owner authorized one temporary apply. Before the test, ra0 and ra1
reported carrier and were in br0; ra2 was down. At 10:21:13 EET the device
logged an accepted 2.4 GHz restart request. The driver logged 5 GHz BSS
readiness at 10:21:14. At 10:21:22 rc reported state=4, off_confirmed=1;
the driver logged Band Steering stopped at 10:21:30. No daemon was visible
in the process snapshot. ra0 and ra1 retained carrier at the post-apply
snapshot; Wi-Fi association and traffic were not tested.

In 43dc1082, lifecycle completion maps both radio-readiness failure and
daemon-readiness failure to WR_APPLY_START_ERROR. This trace does not
distinguish them. After restoring OFF, rc reported state=2 (OFF_CONFIRMED),
both main/guest interfaces still had carrier, and ra2 remained down.
No flash commit or reboot was performed.

The Band Steering source under tools/band-steering is identical between
43dc1082 and 1a5e42d1. Both include the paired boot profiles and guarded
daemon recovery. The #1632 IoT changes therefore add request diagnostics
but do not change the Band Steering apply path exercised above.

## #1629 VPN service audit — 2026-12-06

The read-only routing snapshot showed both server interfaces up with distinct
connected subnets: wg1 192.168.30.0/24 and wg2 192.168.31.0/24. IPv4 policy
rules were limited to the built-in local/main/default lookups. The running
firewall sent wg2 SSH to WR_WG2_INPUT and admitted HTTP to the wg2 router
address from the Windows peer only. SSH observed source 192.168.31.2;
a separate Windows HTTP request from that source returned HTTP 401,
confirming WebUI reachability and its authentication challenge. HTTPS,
authenticated WebUI, tunnel forwarding, and persistence after reboot were
not tested in this snapshot. No device changes were made.

## #1633 diagnostic image and offline RC check

GitHub Actions run 47628081000 succeeded on peer82 at
695391e04d0202fbed79676941a5ac8885954ae6. The downloaded TRX matched
the CI report: 14581236 bytes, SHA-256
b152024a7f635f7d26360adc0aae9a6ddde26f56fac55e26355c84f4407d2bbf.
The report verifies board structure, ROMFS and radio feature code.

The local working-tree check-runtime-edit-backend.py exited 0.
The fixture exercises the edit lease, mailbox, RC activation and normal
OFF with injected driver and network actors. It retains the old close
identity and guard on isolation refusal and completes deferred shutdown
after cleanup. This is host evidence. Physical acceptance remains pending.

## Activation evidence before a physical retry

- The installed #1629 rc, httpd, MT7603 module and Classic IoT script
  match the four SHA-256 values independently extracted from the #1629 TRX.
- The current boot log says the saved IoT profile was disabled at startup.
  The subsequent mailbox rejection does not record an activation phase.
- Local check-config-edit-lease.py and check-config-edit-route.py exited 0.
  They cover stale and expired edits, single claim, dispatch and unknown
  result without replay, with simulated clock and device dependencies.
  The checks do not attribute the live rejection to lease expiry.
- #1633 contains early admission messages in rc. #1634 builds b16caa0a,
  which additionally records the phase at entry to rollback. Confirm the
  line in the extracted rc before using that artifact as evidence.
- During an authorized RAM-only activation, correlate the request ID with
  iot-activation-log, iot-runtime-state and client observation. An AP beacon,
  association, DHCP and isolation each require their own observation.
  Keep credentials and HTTP request payloads out of the report.

## #1634 offline TRX check — PASS

Run 47632573441 completed successfully at b16caa0a. The downloaded TRX
was 14581300 bytes, SHA-256
bb843757b0a5cf757968bee059520490d8cef837d868e393de5bbaff781e8818.
Independent header/payload CRC and embedded SquashFS checks passed.
The extracted rc contains early admission and rollback messages indexed
by request ID and the Band Steering readiness failure message.
The confirmed desktop copy is WR1200JS-IoT-WG2-DIAGNOSTIC-1634-b16caa0a.trx.
Physical runtime remains unverified. The Classic form renewal change is
being built separately in #1635 at e44e9938.


Use run 47632573441 and revision b16caa0ae5a5d1e6402a129258b077fcd2a359e4.
Match the downloaded TRX size and SHA-256 to isolated-image-verification.json.
Verify the U-Boot header and payload CRCs and extract the embedded SquashFS
on the host. Record SHA-256 of rc, httpd, the MT7603 module and the Classic
IoT script. In the extracted rc, verify the early admission diagnostics and
the request-scoped rollback message with runner, network, open and commit
fields. A compiled message establishes image contents only. The cause of
the earlier #1629 rejection still requires a matching request trace.

## Band Steering and owned 2.4 GHz restart

The #1629 event was logged as path=restart, on=1, reload=0, accepted.
The generated restart entry returns immediately for both OWNED and REFUSED;
the Band Steering initializer then samples the interface synchronously.
The RC restart scheduler distinguishes DONE from CANCELLED at retirement,
but its retirement return reports ownership release for either outcome.
A steering continuation therefore needs the matched restart identity and
terminal outcome, not the retirement boolean or ra0 flags alone. Test
pending with stale UP, successful retirement, cancelled retirement,
and a duplicate or unrelated completion. The existing service-owner host
test already proves the generic completion path starts at most one daemon.

The physical stop request and the post-RELEASE resume have different IDs.
The resume ID is generated by restart_scheduler_begin_fresh only after
RELEASE, so matching a steering waiter directly to that ID at submission
would be incorrect. Carry the original operation identity across the
physical-to-resume handoff and require it at terminal publication.

## #1635 offline image verification

Run 47635375452 completed successfully at
e44e993882864d45cc6fb074e5f4383141cf88f0. The desktop TRX is 14581032
bytes with SHA-256
22c1f5125af1e845f799cf4b4bac6df01c815ae4fc8a4f490615852663632450.
The extracted Classic IoT script is byte-identical to the source revision;
rc contains the request-scoped rollback message. The focused host edit/view
suite passed after aligning the Modern preview fixtures in 40c97372.
Physical ra2, Band Steering and persistence acceptance remain open.

## Offline execution and MT7603 fault models

- #1635 desktop TRX: independently verified SHA-256 and U-Boot header and
  payload CRC. Ran its BusyBox true and wr-band-steering --help from the
  extracted ROMFS with qemu-mipsel-static; both exited zero. This exercises
  target executable startup, not RC daemon behavior or the radio driver.
- Host initial admission and post-OPEN rollback fixtures passed. Identity
  faults fail closed; an ambiguous OPEN leads to one CLOSE and keeps
  ownership guards until rollback restores the baseline.
- #1635 job log confirms late timed-out ACK quarantine. Its negative control
  with checked-ID policy bypassed accepts a matching stale ACK after
  sequence reuse. Hardware epoch correctness remains unverified.
- WSL has mac80211_hwsim available as an unloaded module, but hostapd,
  wpa_supplicant and iw were absent and noninteractive sudo was unavailable.
  The virtual WPA2 association test was not run.

## #1629 controlled RAM-only activation

The owner authorized one activation of the existing profile via Classic.
The mailbox recorded bc8dbfa5c4256605c50497202bbaa9f5 with terminal
state 4 (REJECTED), created/observed at monotonic seconds 14241/14242.
The post-request snapshot showed ra2 down and no br-iot; ra0 and ra1
remained in br0 with carrier. The filtered log had no matching activation
stage message. The short interval does not distinguish early refusal from
a completed rollback. No request replay, flash commit or reboot was performed.

ABI #999 (47637877688, 40c97372) completed successfully after the preview
fixture correction. This is separate from physical steering and IoT acceptance.

## Host radio exclusion and shutdown routing

The updated investigate-native-radio-exclusion.py fixture exited 0.
With injected resources and driver replies, a current ON or OFF owner
blocks native stop preparation. A queued SIGTERM stays deferred until
the terminal mailbox result is published, then sets the normal shutdown
route without re-raising the signal. This excludes the old fixture's
assumption that a second signal is necessary. It does not show which
admission check rejected the physical #1629 request.

## #1637 diagnostic image verification

Run 47646554468 succeeded at 5550e598. The desktop TRX is 14581172 bytes,
SHA-256 299036f8d5b2518cf91b8dccb451cbdc679ef43f501f881490423cc83de59461.
Independent local validation passed product ID, header and payload CRC,
declared length, size and embedded HNAT policy. The extracted Classic script
matches the commit, the Services page omits the optional watchdog observer,
and rc contains request-scoped rollback diagnostics. CI passed the corrected
SSH image gate. Physical runtime and packet isolation remain unverified.

## MT7603 binary comparison

The #1629 and #1637 embedded mt76x3_ap.ko sections match except for
the GNU build ID and a single compilation-time string. The executable
code and relocation sections are byte-identical. The #1637 candidate
changes the Classic submission flow and RC evidence for IoT while
retaining the same MT7603 executable code.

## #1638 image and #1639 network phase evidence

Run 47651800515 succeeded at ba9b3ee4. The desktop #1638 TRX is 14581208
bytes, SHA-256 b5c14dbee92941a150820fa67d90d4fc390d4548e02cbb1f3bf7770870f17de0.
The extracted rc contains distinct IPv4 interface inventory, route snapshot,
and subnet overlap messages.

Commit 6345125d retains the attempted phase when network preparation enters
RECOVERY. Phase values in that revision: 0 bridge preparation, 1 quarantine,
2 bridge attachment, 3 bridge UP, 4 network enable, 5 DNS preparation,
6 firewall policy, 7 readiness. A phase describes the step being attempted,
including its prerequisite checks. The host test verifies the exact request
ID and phase 0, plus baseline restoration. Run 47654392334 builds this
revision. Neither image evidence nor host tests establish physical activation.

## #1639 diagnostic TRX validation

Run 47654392334 passed at 6345125d. The desktop image is 14581076 bytes,
SHA-256 223f68ec2d2e4c7bac4bfb3a29b65c4de53fd3beba315cbdeeb188da86d84d35.
Local board validation passed product ID, header and payload CRC, length,
size and embedded HNAT policy. The extracted rc contains the request ID
and network failure phase message. The host startup runner test passed
success, cancellation and rollback with injected component adapters.
No physical deployment or runtime acceptance was performed.

## Historical checkpoint — 2026-11-18

This historical checkpoint records evidence from 2026-11-18. See [current WR1200JS acceptance](WR1200JS-ACCEPTANCE.md) for evidence on the two Classic-only candidates. The owner superseded the previous Hybrid Modern release matrix on 2026-11-22.
Current published driver source is 7334562620fb6c9961a72bc5e8ce9de01920bc16.

| Requirement | Evidence / remaining action |
| --- | --- |
| Queued EAPOL association generation | Implemented in isolated peer82: persistent WCID generations, queued stamp, execution validation, no wrap; native enqueue host tests pass. Latest MAC-only ambiguity refusal and stale-slot publication fix need exact-revision optional target evidence. |
| ra2 requested/periodic GTK versus association mutations | Complete source arbitration composed; host fixtures execute native callback/request with retained peers. Optional1412 for730af649 is compiling; this checkpoint does not claim its result. |
| Optional direct key ioctl | Failed-copy refusal composed. Lifetime/BSS lookup and native-body factoring prepared but unbound. HOSTAPD target reachability awaits per-TU macro evidence from optional1413 or later. Do not enable the dormant feature based on host tests. |
| Existing target/image evidence | Optional1406 a59d9f1f module and selected TRX files independently audited. Image SHA2561f253cf79325bb240af06537972e091f60819942a43dde88def246368f1abe4e,14550238bytes; partition remainder1637154bytes. This predates complete arbitration and latest generation fixes. |
| Saved versus applied configuration | package-candidate-pair.py still requires configuration_flash_bound=false and configuration_loaded_promotion_bound=false. Complete owned saved/loaded integration before promotion; preserve current settings. |
| Main image | Isolated packaging exists; production installation remains false. Do not flip readiness flags to substitute for integration. |
| ACK and PCI/DMA/IRQ | Preserve current protections and established resource owners. Host/source/target evidence does not establish physical completion or safe device acceptance. |
| Modern/Band Steering/Zapret2 | Owner resumed Hybrid Modern settings/apply work on 2026-11-20; IoT remains first. Modern IoT host candidate reaches native HTTP handlers and actual mailbox submission/claim; RC persistence, target/image integration and device acceptance remain open. Preserve Band Steering. |
| Final release | Four HybridModern variants (Classic present/absent × CAKE present/absent), image/config/release gates and separately authorized device acceptance remain required before Mi Mini. |

CI snapshot: standard1409,1410,1411,1415 succeeded. ABI948–950 succeeded;
ABI951 was live at inspection. Standard1416/1417 and ABI952/953 wait.
Optional1412/44383452431 is live;1413/44383458093 and1414/44383465494 wait.
Optional1418/44387982878 queued exactc6544dd5 after standard1415 success.
These are a timestamped snapshot, not a standing current-status claim.

Next decisive actions: triage any first actionable optional failure through its
monitor/original step; obtain exact prepared-source/module/image evidence for
complete arbitration; use actual key-writer TU macros to bound optional ioctl
work; finish owned saved/loaded configuration and main-image integration.
No router-side change or runtime acceptance is authorized by this checkpoint.

## Physical Band Steering RAM test on #1647, 2026-12-07

Installed firmware: 4.4.198.9-1647_272d740f. Before the test, ra0 and
rai0 were UP/LOWER_UP in br0, ra2 was DOWN, and wr_bs_enable was 0.
The authorized RAM-only activation used the restart_wr_band_steering
rc event at 17:52:55 EET. rai0 cycled and recovered. ra0 went DOWN at
17:53:02 and steering did not start. At 10, 30 and 60 seconds,
wr_bs_apply_state=6 and wr_bs_off_confirmed=0.

The checked radio-off returned result 0. After its ACK, SCR, RQCR and
TQCR0 read zero and WPDMA_GLO_CFG remained 52000875 in both samples.
The driver then logged main close stop at stage 2, op=4,
shutdown_stage=6, mt_radio_off_stage=4 and virtual_down_stage=1.
Three automatic recovery attempts returned -1 and retained ownership.

The test restored wr_bs_enable=0 in RAM and applied the OFF event.
ra0 remained DOWN. A single normal interface-open attempt at 17:54:17
EET claimed the pending recovery and returned -1 in phase 3, attempt
4. rai0 stayed UP and WG2 SSH remained reachable. No flash write or
reboot was performed. This reproduces the failure with ra2 already
DOWN. A follow-up read-only log capture identified the specific guard:
`MT7603 AP release refused: transition 10 guard mcu-owner`.
In the exact image source, `wr_iot_ap_release_after_join()` reports this
guard only after the CLOSE ticket/IRQ and tasklet-join checks pass.
The MCU owner branch requires confirmed OFF for the same CLOSE serial,
a drained owner, and an empty message count for an existing release
claim or a successful new claim. This image logs the branch but not
which predicate failed.

### Source follow-up on the MCU owner gate

In 272d740f, the close fixture requires ACK, global tasklet join and IRQ
release before AP release, then MCU controller exit. The AP gate already
requires zero live MCU messages before it can claim release. The vendor
controller exit clears MCU queues after joining its command tasklet.
This puts the queue cleanup after the gate that can reject outstanding
messages. The fixture stubs AP release as successful, so its ordered
call assertions cannot detect a stranded message in a real MCU queue.
This is a candidate ordering dependency, conditional on a nonzero
message count and a queue holding that lease. The physical log only
proves the broader MCU owner guard refused. Before changing the order,
identify the live lease owner and verify the queue/tasklet barriers,
preserving the correlated ACK and the existing refusal on uncertain OFF.

The OFF command itself is a concrete candidate for the outstanding
lease. In the PCI wait path, a successful ACK removes the request from
ackq and queues the same message in tx_doneq before returning. The final
enqueue does not schedule AndesCmdMsgBh. An earlier schedule, or the RX
callback, can finish before that enqueue. The owned-OFF wrapper records
the firmware result and wakes sender waiters, but likewise does not
schedule the command bottom half. The normal destructor in that bottom
half releases the message lease. This proves a source-level ordering
window. It does not show that the physical failure took this path.

### WG2 management access on #1647

The router had wg2_access=internet, sshd_enable=2 and HTTP on port 80.
With both VPNs up, the router had distinct connected routes on wg1 and
wg2 and an active WG2 handshake. INPUT defaulted to DROP. WR_WG2_INPUT
accepted the UDP listener and tunnel ICMP, but no new SSH or WebUI
connections under that policy. With temporary INPUT permits scoped to
wg2, source 192.168.31.2/32 and destination 192.168.31.1/32, Gist
authenticated over SSH and HTTP returned the expected 401 challenge.
These temporary permits were applied in RAM. The diagnostic build
#1648 (a0cb6baf28) contains the MCU and IoT form changes, while the
HTTP/HTTPS policy sources and host test remain separate local work.

### Physical verification order for the next authorized image

1. Capture exact firmware revision, uptime, ra0/ra1/rai0 state and WG1/WG2
   reachability before changing settings. Confirm Main and Guest with clients.
2. With Band Steering OFF, submit the IoT profile in RAM. Record the status
   and request ID. Confirm stored_in_ram and read back the profile before
   submitting runtime activation. If recovery_required persists, capture
   the mailbox result and matching IoT configuration journal lines with
   the approved read-only helper before any further request. After a
   confirmed save and an accepted activation request, verify ra2
   opens, joins br-iot, emits the SSID and leases an address to a client.
   Check DNS, Internet and the denial of access to LAN and management.
3. Starting from a known-good Main/Guest state, enable Band Steering in RAM
   with ra2 OFF. Record the 2.4 and 5 GHz restart and service state, including
   the MCU owner diagnostics if ra0 fails. Check service liveness with no
   roaming and check client steering separately.
4. Only after both independent cases pass, repeat with IoT and Band Steering
   active together. Verify all three networks and management access through
   the intended WG1/WG2 policies. Collect logs before any recovery attempt.

### #1647 RAM-only form and configuration test

The installed script failed to parse in Chromium. A bind mount from tmpfs
of the exact #1647 script with ASCII Unicode escapes and no literal
translation opener allowed the form to read the profile and enable Apply.
Both transformations were tested together. No firmware or flash write
was performed. On Apply, request 13caca76059570a65fdd100ceb38bf92
reached RC and created a recognizable desired profile record in RAM.
The mailbox stayed at state 6 (recovery_required) after roughly 84
seconds, ra2 stayed DOWN, and br-iot was absent. The runtime command
was not sent. This places this failure in RAM save/readback or terminal
publication, before any activation OPEN in this request.

### Physical VPN export acceptance for #1651

Build #1651 targets commit 9d85cc8b81a70e91705bcb6f19119274b076f98e.
During an authorized device test, verify that both WG1 and WG2 offer
QR and .conf for router-generated clients over authenticated HTTPS.
Check that a plain HTTP export returns no profile or key. Use a disposable
client without copying its key or QR into evidence. Check Cache-Control
for no-store on successful exports and record only the response headers.
For WG2, also check
that an imported public-only peer cannot retrieve a stored private key.
After the authorized save and reboot, repeat the export and test SSH and
WebUI through each tunnel under its configured access policy.

### WR1200JS #1652 diagnostic image verification

CI run 48075635813 succeeded at f66c4ef18ca74f6dce321bd8f7c19ef176a96efd.
TRX WR1200JS-IoT-CANDIDATE-f66c4ef1.trx matched the CI manifest,
SHA-256 b0ee67e629997bb99f0ae7468005960f986c870e316d8c7dd16b33207add8988.
ROMFS inspection confirmed the shared endpoint section and protocol-specific
profile filters in both Classic client pages. Physical verification requires
an authorized installation, followed by the IoT and VPN checks above.

### WR1200JS #1652 quarantine refusal and #1654 candidate

On #1652 (f66c4ef18c), the approved read-only VPN routing probe showed
WG2 WAN, LAN and DROP dispatch as the first three IPv4 FORWARD rules,
followed by the four br-iot/ra2 DROP rules. Activation requests
1d6157523e625ec71e6e2036adb9cd4e and 7bdbb23d0418404f7099a4becfa05b44
reported phase 1 refusal and requested rollback with open=0 and commit=0.
The snapshot was collected after the attempts. It confirms the ordering
conflict, while the exact live snapshot inside phase 1 was not retained.

Run 48103505479 (#1654), revision 6d5310b9e8292fc34e3ee7a2af0b38d5e8babede,
moves the WG2 dispatcher after the IoT rules. At physical acceptance,
capture the FORWARD order again, verify the activation result and ra2
association, and check isolation and SSH/WebUI through WG2.


### WR1200JS #1652 boot observations and #1655 acceptance

The December 8 #1652 syslog shows rai0 and ra0 forwarding in br0 at
17:21:19. The MT7603 profile logged BndStrgBssIdx=0;0;0. Subsequent
read-only inspection found the request enabled, the boot profiles marked
ready, the apply state unset, and no wr-band-steering daemon. Main profile
fields agreed across bands at inspection time. These observations do not
establish the requested setting at boot.

Classic HTTPD assigned the 2.4 GHz restart event mask to wr_bs_enable,
but the key did not set the rt_modified change class. When this was the
only change, notification dispatch skipped rc. Commit
d24e1843d5a54a005ea4071b6fef881b3cf91caa classifies the change and logs
the boot profile decision. Generated C change classification, mocked rc
lifecycle/scheduler composition, and the exact-revision dual-radio
session check passed on the host.

At 17:22:50 the same boot logged that the saved IoT profile was disabled.
The subsequent two manual requests failed after submission in network
preparation, before opening ra2. The later FT cache expiry/Aid-WCID
warning should be investigated as a client reassociation issue if it
repeats. Later WPA2 key installation succeeded.

Read-only audit via WG2 confirmed dnsmasq on port 53 and Stubby listening
on 127.0.0.1:5453. dnsmasq had a Stubby upstream and separate VPN server
file. This verified socket ownership/configuration, not an actual query.
The hardware watchdog driver initialized at boot, but sysfs state and
timer fields were unavailable and no open watchdog descriptor was seen.
The journal showed successful SSH authentication over both VPNs.

CI run 48110380792 (#1655) combines the #1654 firewall ordering fix and
the Band Steering changes. Bind its future TRX to the exact SHA and
manifest before hardware testing. On the device, establish Main/Guest
and both VPN management paths, activate ra2 in RAM, verify client
association, DHCP and isolation, then apply Band Steering and confirm
the daemon, both radio states and ra2 recovery after the coordinated
restart. The full hardware acceptance remains open.


### WR1200JS #1655 verified diagnostic TRX

CI run 48110380792 succeeded at d24e1843d5a54a005ea4071b6fef881b3cf91caa.
Artifact 16192212184 contains WR1200JS-IoT-CANDIDATE-d24e1843.trx,
14589316 bytes. Local SHA-256 matched the artifact manifest:
5bce8f5da4ce4197e9ce800915068518580c5a6c639c17c71da70cfb7ec42e56.

Local SquashFS inspection confirmed the Band Steering daemon, the
Boot profile decision marker in sbin/rc, and the Classic IoT page.
The DOM fixture passed with classic-iot-config.js extracted from the
image and a simulated elapsed edit time of 24 hours. An unchanged
profile permits submission with a refreshed grant, and a conflicting
profile blocks submission. The fixture uses simulated HTTP responses.

The desktop TRX module mt76x3_ap.ko contains the checked radio-off
receipt: SCR and WPDMA before/after, transition serial, HCR, IRQ mask
and both RX ring DIDX values. Correlate that line by transition serial
with the close result and subsequent ra0/ra2 recovery. The format is
verified in the image; no physical receipt from #1655 has been collected.

Physical acceptance is pending authorization to install this exact image.

### #1655 Band Steering runtime baseline

December 8, 2026: driver reported Band Steering running at router log time 19:45:57. At 19:51:38 EET (18:51:38 Warsaw), PID 867 was running for ra0/rai0, apply state 5, router uptime 307.13 s. Log-clock delta exceeds boot uptime, so use monotonic uptime and process identity for subsequent duration checks. IoT boot request stopped in network phase 1 before opening ra2.


### #1655 phase 6 and #1657 candidate

The saved post-firewall script inserts the WG2 HTTP exception at INPUT 1.
This displaces the two IoT quarantine drops and reproduces phase 1 refusal
with the actual quarantine parser. A temporary RAM-only insertion after the
IoT block allowed manual request c23e5f016d49bbd8e307768cfe8276d1 to reach
phase 6 at 20:15:35 Warsaw time, before OPEN. ra2 was attached to br-iot
during preparation and detached on rollback. The temporary adjustment
does not survive reboot. The subsequent boot restored the original hook
and logged phase 1 failure again.

A separate source mismatch in #1655 prepended the mandatory IPv4 ra2 drops
during emission without including them in the expected readback prefix.
Commit 4540c74ec0 includes them in the shared active plan. The native
parser regression accepts the generated prefix and rejects omission of its
first direct-ra2 DROP. Phase 6 logs identify service, WAN and family-specific
readback failures. Successful physical activation remains unverified.

Run 48142307239 (#1657), 5697440a3cdd04458792931eaac33efe7bbfeecd, also
includes the VPN access-label and QR privacy changes. For acceptance,
account for the custom WG2 hook before activation and verify isolation,
DHCP, WG2 management access and Band Steering against the exact image.

At 20:28:43 Warsaw time, running #1655 had Band Steering PID 869,
start_ticks=3362, and apply state 5. Router monotonic uptime was 620.21 s.

### #1657 IoT activation, stop and profile-edit observations

On December 9, 2026, #1657 (5697440a) reached forwarding on ra2 at
16:46:54 router log time after the temporary WG2 INPUT order adjustment.
SSH confirmed carrier, br-iot membership, 192.168.40.1/24 and the active
firewall flag. The user confirmed the test SSID was visible. Client
association, DHCP and isolation remained unverified at that point.

OFF request de13116b40cba510aabfd9f22e410904 left ra2 down but attached
to br-iot, with recovery_required and an exclusive rc service lock.
After reboot the bridge and staged flags were absent. Boot attempt
76d8faff2ed2846ea82d7f9c694c28cd failed at quarantine phase 1.
RAM profile edit ff27e0f593d903ed597df8bcd616c3d1 was rejected after
submission. The user confirmed the password field was filled before
submission. The UI clears the field afterward. No request-specific
reason distinguished edit admission from configuration write refusal.
The user retrieved the existing credential locally for a new client
association test. No credential value is included in this report.

### #1657 physical ra2 client and WAN evidence

On December 9, 2026 at 16:51:16 Warsaw time, #1657 (5697440a) reported
APPLIED for RAM activation bf31b86a71a559c4a391b3b5abb39515 after the
temporary WG2 firewall-hook order correction. The owner confirmed Wi-Fi
association and Internet access using the existing saved credential.
ra2 had carrier and was a member of UP/LOWER_UP br-iot (192.168.40.1/24).
The client had DHCP lease 192.168.40.133, no hostname, and a REACHABLE
neighbor entry. IPv4 counters on the IoT rules showed DHCP 2 packets,
DNS 28, WAN egress 1171 and WAN return 1870. Scoped masquerade matched
44 packets. IPv4 LAN, VPN and router-management restrictions and IPv6 DROP
rules were installed. Targeted negative client probes were not run.

Band Steering was RUNNING, PID 869. Main ra0 and rai0 belonged to br0.
WG2 SSH succeeded, WebUI returned HTTP 401, and the last WG2 handshake
was 101 seconds old. No WG1 handshake was recorded in this snapshot.
The temporary hook correction remains RAM-only. Clean IoT OFF, editing
the saved profile, reboot persistence, Guest client and roaming/scan
recovery remain open. No credentials were collected.

## WR1200JS #1679 and initial-driver EBUSY follow-up — 2026-12-12

The local #1679 TRX is WR1200JS-IoT-CANDIDATE-de5635db.trx, 14,596,824
bytes, SHA-256
6b8c41bfec50a32bff1ff47e0e2f121bb18ed28ec5beb26237933e4b8595c2ad.
Full SquashFS extraction passed for 1,258 regular files. Extracted #1679
hashes: rc c53b656c9368ad57e62ce14593654d7bfe3edaaa8e828df583e7884afcb22246;
MT7603 module 8575cd9696fe5ffc13ecdbc7fbbac93bcc47eb3322ed67c9382103207f82d955;
httpd bc1b7a34858506bde1cf9bf50b769d2a7dfc4cc3c1ff35bb44b50c70a47006af.
The newest saved router snapshot is still from #1672 (3cf1a113), not
#1679: its rc, httpd, MT7603 module and Classic IoT JS hashes match
the #1672 TRX and differ from #1679. This establishes the version in the
saved snapshot only; current live version has not been refreshed.

That #1672 snapshot records initial idle ioctl errno 16 (EBUSY) during
IoT boot, followed by an APPLIED mailbox result for the queued boot
request. ra2 had carrier and was attached to br-iot; Band Steering
process wr-band-steering --foreground ra0 rai0 was present with apply
state 5. This is snapshot evidence, not current runtime or client/DHCP/
isolation acceptance.

Local source change distinguishes a pre-admission ioctl EBUSY from other
driver-read failures. It retries only when the socket closes successfully
and, if the second idle read fails, only after the temporary request snapshot
was successfully released. The serialized RC runner retains the same
request and retries admission at bounded intervals; no staging, bridge,
network, OPEN or duplicate HTTP submission occurs while waiting. The retry
budget is 24 initial-read attempts, spaced across five RC progress ticks,
then terminal rejection. A pending shutdown cancels before mutation.
Classic polls recovery_required by the same request ID for up to 120
status intervals; it never resubmits the request. This aligns the UI with
the RC continuation contract.

Host/native evidence for this change:
- tools/iot/check-host-compatibility.py PASS: 71 standalone fixtures,
  CLOSE composition and WDS producer capture. This includes the new RC
  admission/retry composition; it is still host-only evidence.
- check-start-admission.c PASS for first-read EBUSY, second-read EBUSY
  with successful snapshot release, and retained snapshot cleanup failure.
- check-start-runner.c and check-start-runner-composition.py PASS for
  same-request retry, bounded exhaustion, shutdown cancellation, and
  completion/rollback without duplicate OPEN.
- check-driver-api-client.c PASS for EBUSY classification only after
  successful socket close; other ioctl and close failures are not retryable.
- RC owner/backend/runtime/boot, startup close and OFF compositions PASS.
- check-classic-config.js PASS and check-classic-browser.py PASS in
  Edge DOM with mocked HTTP/SDK responses. No physical service call occurred.
- Band Steering check-session PASS for delayed two-radio readiness, staggered
  enable acknowledgements and a virtual day with no client events; it remains
  ACTIVE until a simulated 5 GHz status timeout, then fails closed. check-loop,
  lifecycle and service-owner fixtures also pass with mocked I/O. These do not
  establish physical daemon uptime or whether a real radio was disabled.

MIPS target compilation, new exact-revision CI, TRX packaging and physical
acceptance are pending. No router configuration, flash or reboot action was
performed for this follow-up.

## IoT RAM save read-only follow-up (2026-12-13)

Router log times 11:39:58 and 11:43:18 show generic RAM backend rejection
for requests 3e4b5483a5a866b7897c5e6581ccdd6a and
9c8ae1ad21f3769094c5b343a323f869, respectively. The mailbox snapshot for
the second ID showed state 4 (REJECTED). At the time of the runtime
snapshot, ra0 and ra2 had carrier, ra2 was attached to br-iot, and three
temporary IoT flags were set.

This confirms a backend rejection for both save attempts. The installed
revision was not independently confirmed for this snapshot, and the log
does not identify the first failing backend check. Keep these save
attempts separate from the earlier CLOSE_UNCERTAIN events. Carrier and
bridge membership alone do not verify client DHCP or LAN isolation.
Actions build #1682 (e3321ad5) succeeded and published the diagnostic TRX.
The additional save diagnostics in that image still need device evidence.
No configuration change, flash write or reboot was performed for this
read-only follow-up.

## WR1200JS #1682 physical CLOSE and save evidence (2026-12-13)

Desktop WR1200JS/syslog1.txt reports firmware 4.4.198.9-1682_e3321ad5.
After NTP corrected the router clock, ra2 entered forwarding in br-iot
and dnsmasq announced the IoT pool. Client DHCP and isolation were not tested.

At 13:28:58, RAM save b21cbdca907cd27b5735851390dc761d failed current
activation readback (code 3). The exact revision checks the observed
activation in tools/iot/rc-backend.c:527. The failed subcheck is unknown.

At 13:36:29, OFF 570b7e53cfa1270a54d6fb569cf69461 disabled the bridge
port. CLOSE submit returned ioctl=-1, errno=135, socket_close=0.
The driver recorded consumed=1, completed=0, uncertain=1, stage=5,
reason=1, verified=0. In e3321ad5, tools/iot/interface-reference.h and
tools/iot/mbss-close-checked.inc:154-158 map this to the initial
CMD_RTPRIV_IOCTL_MBSS_CR_DISABLE refusal. Stage 5 is the recorded
uncertainty state. The first unverified step precedes MBSS_Close and
the later DMA and TXS checks. The lower-level reason CR_DISABLE
returned failure is still unknown.

Band Steering hit EBUSY on ra0 in the same second and the daemon exited
with code 1. Its restart failed at quiesce initialization. At 13:36:30
recovery was deferred because driver OFF was unverified, and CLOSE
progress returned ioctl=-1, errno=16, socket_close=0. No clean OFF
completion, subsequent ON, Main/Guest continuity or Band Steering
recovery is evidenced by this log.

### #1682 RAM-save readback scope

At e3321ad5, tools/iot/config-backend.h maps diagnostic code 3 to
WR_IOT_CONFIG_BACKEND_ACTIVE. The backend had already passed its
normal-shutdown route, service guard, owner and coarse phase checks
before emitting the readback refusal. tools/iot/activation-observe.c
checks the activation request and owner, the staged settings and saved
snapshot, live bridge addressing and network services, active filter,
driver OPEN identity (epoch, generation, token), and DNS recovery state.
The log does not distinguish failures among these checks. Any further
diagnostics should expose the first failing predicate without printing
credentials or weakening the active-isolation and driver-identity checks.

### Approved read-only management path and live post-OFF state

On 2026-12-13 the owner confirmed 192.168.31.1 (WG2) for the approved
router diagnostics without flashing. Use the fixed read-only command
allowlist and retain strict SSH verification against the existing
192.168.20.1 host key. This approval is independent of whether the
direct LAN management path responds.

The live WG2 snapshot found the same OFF request
570b7e53cfa1270a54d6fb569cf69461 in mailbox state 5 (recovery required).
ra2 was DOWN in br-iot with profile/network/firewall temporary flags
still set. ra0 had carrier; ra1 was DOWN. Band Steering had no daemon,
its requested setting was still enabled, and OFF was unconfirmed.
Its second recovery attempt at 13:37:29 also hit EBUSY and was skipped.
The IPv4 direct-ra2 drops and br-iot LAN/VPN exclusions were present
ahead of the WG2 management HTTP rule. No client isolation probes ran.

WG1 and WG2 were UP with their respective connected /24 routes.
WG2 SSH and HTTP authentication challenge were confirmed. DNS live
listeners showed dnsmasq on loopback, LAN and IoT port 53 forwarding
to Stubby on loopback port 5453. No https_dns_proxy process was visible.
Watchdog sysfs attributes and open descriptors were unavailable or
not visible, so hardware timer activity remains unconfirmed.

### Reboot baseline on #1682

After the owner rebooted, iot boot activation was queued at router time
13:49:57. New request fadf754a1a5136c8b5e786f7b2ee733b reached APPLIED.
ra2 had carrier and belonged to br-iot. ra0 had carrier; ra1 was DOWN.
Band Steering apply state was 5 and process 874 ran on ra0 and rai0.
The read-only process filter was corrected to match wr-band-steering.
WG2 SSH from 192.168.31.2 and HTTP 401 were observed. On the follow-up
snapshot the 192.168.40.0/24 DHCP lease count was zero and ra2/br-iot
packet counters were zero. Client-side connectivity and isolation
remain open. No OFF or configuration edit was submitted here.

### Why the queued CLOSE could not finish on #1682

The driver trace's handoff=0 means both the per-BSS recovery work and
its follow-up poll were scheduled. In e3321ad5 the state selector in
tools/iot/mbss-close-recovery-owner.h returns RECONCILE for the matching
uncertain stage-5 record. tools/iot/mbss-recovery-work.inc executes
BEGIN_CLOSE and CONTINUE_CLOSE only, retaining the owner for RECONCILE.
The poll can requeue the retained owner up to three worker attempts but
does not add the missing reconciliation step. This is separate from the
unknown cause of the original CR_DISABLE refusal.

A recovery implementation needs to prove the effect of CR_DISABLE for
the same BSS and live ticket before advancing. The existing observer
in tools/iot/mt7603-closed-observe.h provides read-only configuration
and DMA/TxS checks, but by contract is not a CLOSE receipt. Keep the
existing checked remainder of CLOSE, reference retirement and isolation
fences. A missing or contradictory proof must retain ownership and
reject ON. Do not recover by replaying ndo_stop or using IFF_UP/DOWN
as a receipt. Host checks for exact-ticket handoff, recovery action
selection, caller scheduling and closed observation passed with mocks.

### Repeat RAM-save refusal on #1682

At router time 14:35:14, request 3f215dc7788e1e863f1e5a9a22856901
reached the RAM configuration backend over WG2 and was REJECTED
(mailbox state 4). The log repeated current activation readback refused
(code=3), with no failing subcheck identified. No OFF was submitted.

### Preconditions for continuing a CR_DISABLE refusal

The checked executor stops the netdev TX queue after CR_DISABLE succeeds
and before publishing stage 1. Stage 5 / reason CR / verified stage 0
therefore does not attest that this explicit queue stop ran. Even with
valid TBTT and ARB_BCNQCR0 readback, assigning stage 1 directly would
skip that operation. Recovery must revalidate the original device,
generation, open token and CLOSE ticket, confirm the beacon-disable
effect, and complete the queue stop before advancing. Subsequent vendor
close, DMA/TxS checks and reference retirement remain required.

### Diagnostic image #1685 and remaining device evidence

GitHub Actions run 49109471059 succeeded for
b40fb25e8d3f0d11ab2b21f4e9745269c148834e. The Desktop CI-1685 TRX
matched the manifest: 14,596,132 bytes, SHA-256
aaddb16fa2077a3f809e7bc84374bbd5816d3782bcf3fbb0ce57675d402c85fb.
Direct ROMFS extraction confirmed the TBTT, ARB_BCNQCR0 and invalid
BSS CR_DISABLE messages in mt76x3_ap.ko, and ACTIVE readback messages
for firewall and driver OPEN in rc. Physical verification is open.

The repeated #1682 RAM-save refusal stops before configuration write.
The live IPv6 snapshot showed the ra2/br-iot INPUT and bidirectional
FORWARD drops. Rule presence does not prove complete policy equality.
No client is available for a new client-side run. The #1657 DHCP and
Internet evidence remains specific to that earlier image.

If authorized to test a newer image, capture one RAM edit and one
separate OFF from a fresh baseline with a recovery path. Record each
request ID, first refusal, CLOSE progress, isolation, Main/Guest radio
state and Band Steering recovery. Do not retry OFF on #1682 solely to
reproduce the already recorded uncertainty.

### Read-only elimination checks on the installed #1682

The WG2 snapshot showed IFF_UP on ra2 and br-iot, exact bridge ownership
alias, only ra2 as a bridge port, 192.168.40.1/24, and disabled bridge
IPv6. Temporary gateway/mask/pool values matched dnsmasq configuration.
Both firewall snapshots passed the exact e3321ad5 prefix parser offline
using the reconstructed visible IPv4 ranges. On-router version.bind
returned an accepted NOTIMP shape. Local DHCPINFORM returned a reply
accepted by the exact e3321ad5 parser, without a lease request.

These checks were after the rejected save, not concurrent with it.
Neither establishes rc's in-memory snapshot or the driver's matching
OPEN receipt. The approved helper has no OPEN_CURRENT ioctl operation.
A read-only MIPS utility would need a verified toolchain, fixed operation
and exact activation identity. No remote binary was installed.

The temporary fixed OPEN_CURRENT reader returned epoch 2, generation 3
and token 16 for boot activation fadf754a1a5136c8b5e786f7b2ee733b
on #1682. The reader validated the echoed activation ID and framing.
It did not invoke the IDENTITY operation, which arms an OPEN nonce.
The binary checksum was verified in /tmp and its temporary file was
removed by the exit trap. The result is independent of rc's retained
epoch, generation, token and settings snapshot. Snapshot readback checks
the existing guard and compares all nine temporary fields against the
values suspended at activation, including the credential internally.
No credentials were collected.

### Classic SSH authorized_keys persistence on #1682

The owner reported a public SSH key worked after Apply but disappeared
after clicking the header Write button and rebooting. Direct extraction
from the exact #1682 image confirmed www/state.js posts commit_nvram for
the header button. The Services SSH textarea is scripts.authorized_keys.
The Administration settings page exposes commit_storage separately.
The observed UI routing explains why the header action cannot be used
as confirmation of an SSH-key storage write. Verify storage commit
result and an SSH login with the added key after an authorized reboot.
Do not collect key contents or infer persistence from an existing login.

The subsequent read-only WG2 check found /etc/storage/authorized_keys
present (306 bytes). Router log time 15:06:29 reported a Storage save
to /dev/mtdblock6 and 15:06:31 reported Done. This confirms completion
of that Storage operation, not authentication with the new key after
reboot. Key contents were not read. No flash write or reboot was
initiated by the helper.

The follow-up WG2 read-only check verified that mtd6 is named Storage
and compared the SHA-256 of the live nonempty authorized_keys against
the same member streamed from the bzip2/tar archive in /dev/mtdblock6.
The router returned SSH_STORAGE_KEY_MATCH=1. Neither the file contents
nor the digest left the router. This confirms that the current key file
is stored; post-reboot login with the specific new key remains open.

### WR1200JS #1686 reboot during pending IoT OFF (2026-12-13)

The owner reported that the standard WebUI reboot action showed a visual
transition in the browser, but the router did not reboot. The owner
subsequently rebooted successfully using:

```sh
sh -c 'sync && echo b > /proc/sysrq-trigger'
```

The last read-only capture before the reported reboot showed request
5c5482dc4ccf3dddb97342f7c9c10fda still in recovery_required, after
successful driver CLOSE progress and release. ra2 was DOWN in br-iot.
The cause of the failed standard reboot and its relationship to the
pending OFF remain unverified. The assistant did not trigger a reboot.
