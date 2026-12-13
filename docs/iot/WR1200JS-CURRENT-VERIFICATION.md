# WR1200JS current verification checkpoint — 2026-11-18

This checkpoint separates evidence scopes; it does not promote a release.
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
