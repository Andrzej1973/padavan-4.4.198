## VPN and DNS evidence for diagnostic #1647

Artifact revision 272d740f. The diagnostic TRX contains separate WireGuard
and AmneziaWG server and client pages. The WG2 server page exposes settings,
peer accounts, connected-client status and QR/config export. The WG2 script
contains the peer editor, settings rollback and the WAN NAT policy check.
These checks establish image contents.

The #1647 MIPS dnsmasq binary (SHA-256
7f72a937840dba6020a205e302aad7fbfc35a22a93a99024c3cb44b80a8cc36c)
accepted two top-level servers-file directives under QEMU. With two loopback
test resolvers and distinct query names, answers followed default DNS,
VPN-domain DNS after atomically replacing the VPN file and signaling SIGHUP,
then default DNS again after clearing the file and signaling SIGHUP. The same
dnsmasq process served all three queries. The source-revision VPN service
fixture separately passed aggregation and cleanup of opt-in VPN DNS entries.

Physical acceptance remains open. Use the approved read-only helper to
identify running resolvers and listener ownership. A separately authorized
VPN lifecycle test must check actual DNS selection, independent WG1/WG2
traffic, management access, and persistence. Capture the dnsmasq PID before
and after profile changes and compare it with the isolated QEMU result.
Verify Stubby and DoH forwarding and TLS separately.

Offline verification of the two encrypted resolvers on #1647:

- Stubby: the image binary and generated configuration started on
  127.0.0.1:5453 under QEMU MIPS. Three external names resolved and the
  service log confirmed authenticated TLS.
- DoH: the image https_dns_proxy under QEMU MIPS returned A records for
  example.com through the configured Cloudflare HTTPS endpoint using the
  bundled CA certificate file. This exercised the proxy directly.
- The listener-conflict fixture passed for the exact revision. It rejected
  overlapping wildcard and loopback bindings and permitted equal ports on
  distinct specific addresses.

On-device listener ownership, rc startup order and end-to-end forwarding
through dnsmasq with WG1/WG2 active remain unverified.


## Read-only service audit on the installed WR1200JS

Use the approved helper. Record firmware revision, uptime and collection
time first. Keep configuration, process presence, listener ownership and
observed traffic as separate findings. Redact private keys, passwords and
identifying client data before sharing evidence.

- **DNS.** Record dnsmasq, Stubby and DoH process state, listening addresses
  and ports, and the effective upstream directives. For each resolver,
  identify its upstream and which listener feeds it. Shared port numbers
  on different addresses are not evidence of duplicate service. A zombie,
  a configured upstream with no listener, and an invalid servers-file
  directive are separate failure conditions. Mark cache or fallback as
  possible if a single lookup succeeds while the intended upstream is absent.
- **VPN.** Read wg1/wg2 interface addresses, peer handshake ages without
  key material, routing tables, and firewall chain order and counters.
  Compare LAN, WAN, WebUI and SSH separately. A recent handshake proves
  peer exchange, while routed traffic and management access need their
  own observations. For WG2, compare the effective LAN/WAN rules with
  both toggles, including forwarding DROP and WAN masquerade.
- **Wi-Fi.** Compare boot timestamps for the MT7603 driver, rc, Main/Guest,
  IoT admission and Band Steering. Capture ra0/ra1/ra2, rai0/rai1 and br-iot link
  state, Band Steering PID and exit status, and the request-scoped rc
  stage if present. A quiet client log alone does not establish a daemon
  exit. Capture uptime with every process observation.
- **Watchdog.** Check the driver binding and any readable watchdog sysfs
  attributes. If available, inspect symlink targets in the existing
  watchdog process's /proc/PID/fd directory without opening their targets.
  A device node proves registration, and an existing device descriptor
  identifies a userspace owner. Drivers exposing state or timeleft can
  supply stronger evidence. The audited old kernel starts the timer when
  its device is opened, so the helper must not open /dev/watchdog or
  /dev/watchdog0 or use a test that deliberately stops keepalives. Mark
  active timer/keepalive evidence unavailable if the exported attributes
  are missing. The optional rt_timer_wdg control is independent.

Reboot, restart, Apply, radio scans and persistence tests require separate
authorization for the exact operation. Report this passive audit separately
from client connectivity, recovery and image acceptance.

## Physical #1629 follow-up

FAIL IoT activation: saved profile now ON in NVRAM, ra2 DOWN, br-iot
absent. At boot rc logged saved profile disabled. Later request
ea84e62a9e79c6c4cbe4a58b2702bde0 was rejected; the first refusal stage is
unknown. Diagnostic commit 9c8b350c adds request-scoped logging:
https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47622125013

PASS Guest ra1 UP/LOWER_UP in br0 after enabling it in RAM. Client traffic
and persistence NOT RUN. PASS SSH and HTTP authentication challenge via
Gist (192.168.31.2). HTTP access uses the source-scoped post-firewall rule
saved to Storage; restoration after reboot NOT RUN.

## WR1200JS #1630 activation diagnostics

PASS diagnostic TRX verification at 9c8b350c, artifact 15975734573.
Desktop/WR1200JS/WR1200JS-IoT-WG2-DIAGNOSTIC-1630-9c8b350c.trx
Size: 14578472 bytes. SHA-256: ad735d3e8caeed03efa490ad6e14d4abc3a1b4c02e85eb3ee672aecbcd722d07.
ROMFS rc contains request-scoped activation refusal diagnostics.
Physical acceptance: NOT RUN. If activation is rejected, correlate the
request ID and terminal result with the first matching rc diagnostic.

Follow-up 8402755e adds Classic localization, runtime lease renewal and
USB/IP switches: https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47624104046

## WR1200JS #1629 diagnostic TRX

PASS image verification for 43dc1082, Actions run 47613868728,
artifact 15972518589. Desktop/WR1200JS/WR1200JS-IoT-WG2-DIAGNOSTIC-1629-43dc1082.trx
Size: 14578368 bytes. SHA-256: eead159baf0a4872079ccea7337a8cf13d97c258936000acc8b0d00487b8d2ed.
Board identity, header/payload CRC and selected IoT/WG2 ROMFS checks passed.
Physical flash and combined runtime acceptance: NOT RUN.

## WG2 Windows forwarding acceptance

On candidate 43dc1082, the full-IPv4 export contains AllowedIPs = 0.0.0.0/0
and no ::/0. For the forwarding test, record the chosen Windows interface
for the IPv4 test destination and DNS server first. Require Gist, then
verify DNS and public HTTPS through it. During concurrent tunnel checks,
confirm the management destination still selects RouterHome before and
after a separately authorized WG2 restart. Inspect IPv6 route selection
independently and record whether IPv6 takes another interface or is blocked.
Do not count traffic on RouterHome as a WG2 forwarding pass.

## WR1200JS #1625 combined image evidence

PASS at 43dc1082d7ede3070d03307a9a2f3f022fbed276.
CI: https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47565415006
Artifact 15952157671 contains image and WG2 content reports with matching
SHA-256 b0c8766503d04546ed82d27ca2359bf3a854c57dbb433af45c872c5caf6db659.
TRX size 14577912 bytes, partition headroom 1609480 bytes. Complete ROMFS
extraction, WG2 content, Classic-only and SQM exclusion passed. Reports-only
run: TRX upload skipped. Physical acceptance NOT RUN.

## IoT profile readback after RouterHome restoration

The corrected read-only probe reported configured_record=empty,
result=absent, ra2 DOWN and ra0 carrier=1. This supersedes the earlier
helper's nonempty-output inference for the current observation.
For physical acceptance, first capture the Apply request ID and
stored_in_ram result, confirm the profile on a fresh read, then test
activation separately. Do not infer flash persistence from this read.

## IoT DHCP host verification on 43dc1082

PASS native pinned dnsmasq configuration parser and network startup
sequencer. The isolated WSL transaction fixture stopped before any DHCP/DNS
packets because ip6tables-legacy-restore could not initialize ip6_tables.
DHCP/DNS transactions and physical client lease remain NOT RUN.

## Scan and ACK evidence in #1625

PASS in the original job log: the automatic channel loop retained all
11 or 13 channels on success and stopped at each injected failure.
The checked ACK fixture rejected an old ACK across 30 allocations and
stopped at exhaustion without reuse. The MCU responses were injected.

Physical scan acceptance: NOT RUN. Capture the configured channel list,
completion of the scan, and protected command/ACK evidence. Check ra2
association and bidirectional traffic before and after the scan, plus
Main/Guest connectivity and isolation. A scan that safely stops before
covering the configured channels is not a full scan PASS.

## Combined Band Steering and IoT acceptance on 43dc1082

Diagnostic TRX run #1629 for the same SHA: https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47613868728
Verify the uploaded TRX against its own run report, including SHA-256,
board identity, size and ROMFS. Do not substitute desktop #1621.


Candidate: 43dc1082d7ede3070d03307a9a2f3f022fbed276 over #1621.
Reports-only peer82 CI: https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47561061518
The earlier ea78194b run used legacy and does not qualify as peer82 evidence.

If one radio is initially unavailable, observe WAITING_RADIOS then verify
that the coordinator starts once when both main interfaces are ready.
Check that this transition neither reopens the radios nor interrupts IoT.
If profile generation falls back to steering OFF, record the fallback and
verify radio operation separately. A fallback is not a steering PASS.

Physical acceptance: NOT RUN. Use a single verified image and wired
management. With both radios enabled, Band Steering ON and the IoT profile
saved, record boot ID, ra0/rai0 carrier, steering daemon ownership and ra2
state. Confirm a Main client roams while an IoT client retains its lease
and can reach DNS/WAN, with LAN and router administration blocked. Repeat
traffic checks after a complete scan and an authorized reboot. Verify both
Main and Guest traffic before and after each transition. Capture the first
failure with matching timestamps and IoT boot notes.

## Band Steering and IoT regression criteria

- Idle operation: with both Main radios ready and steering enabled, confirm
  the daemon remains ACTIVE and handles heartbeats even if no clients change
  bands. Client roaming is a separate acceptance check.
- Crash recovery: after an authorized daemon-only failure, confirm rc clears
  stale RUNNING status, logs the exit and performs bounded recovery without
  reopening either radio. Verify Main/Guest and any active IoT client remain
  connected. Require verified driver OFF before starting a replacement.
- Restart completion: a queued 2.4 GHz restart is not completion. Start
  steering once, only after the matching restart completes successfully.
  Test stale UP, refusal, cancellation, duplicate and unrelated completion.
- IoT independence: repeat with IoT OFF, after IoT rejection and completed
  rollback, and with IoT active. In the first two cases steering must work
  once both Main radios are ready and no radio resources are retained. Use
  actual ownership, not the REJECTED outcome alone, to gate restart. If
  rollback still owns resources, wait for safe release; keep ACK and shutdown
  safeguards. With IoT active, verify ra2 association, DHCP, DNS/WAN, and
  isolation when steering is operating.
- Evidence: #1566 showed ACTIVE after 6 h 13 min. #1629 reproduced
  START_ERROR with ra2 down and no br-iot. A shared restart dependency is
  present in source; the exact failure branch is unresolved. Record boot
  ID, daemon ownership, radio and bridge state, and matched request outcome.
  Device changes require explicit authorization; tests use RAM only.

### Radio restart ownership boundary

A terminal IoT rejection after rollback can have released its startup
snapshot while retaining evidence of an earlier OPEN or CLOSE. This
does not establish that the physical radio was never opened. Keep the
native stop path's never-opened requirement. Exercise separately:
rejection before OPEN, rejection after OPEN and verified CLOSE, and
incomplete rollback with an owner retained. For the owned restart path,
use its matching terminal completion to gate Band Steering startup.

The service owner retains the address passed as its apply result when
initialization returns PENDING. Current RC callers pass stack variables.
Before returning PENDING in the generated callback, give the pending
result stable RC-owned storage and consume it only with the matching
restart result. Cover delayed completion after the caller has returned,
a second apply while waiting, and cancellation before completion.

### Open fixes and evidence from the diagnostic builds

- Keep daemon startup and crash recovery separate from radio restart. RC's
  old 5 s wait could expire during the daemon's 10 s radio query and 5 s
  enable phases. The 17 s wait and delayed dual-band host simulation cover
  that mismatch. Physical validation and the matched restart continuation
  remain open. After an unexpected exit, verify bounded recovery and exit
  reporting even if RC no longer exposes the old PID as current.
- On #1629, the first IoT rejection preceded the Band Steering test. The
  later RAM-only request bc8dbfa5c4256605c50497202bbaa9f5 also returned
  REJECTED with steering OFF, ra2 down and no br-iot. These observations
  leave the exact IoT refusal open. A short elapsed time rules out a full
  3 s route dump timeout, while quick route errors and the 200 ms DNS/DHCP
  probes remain possible. A missing bridge afterward cannot distinguish
  early refusal from completed rollback.
- Preserve the Classic workflow: Apply renews the edit authorization
  automatically and stores in RAM; the explicit Write action saves to flash.
  The runtime toggle uses the existing profile. Correlate each authorized
  activation with its request ID and observe ra2, br-iot and Main/Guest.
- #1639 was verified offline and logs the failing network phase by request
  ID. #1640 (8dc7f472) adds separate dnsmasq listener, DNS and DHCP failures.
  Verify its compiled rc before crediting these markers. Keep the local
  first/second MT7603 read, snapshot and observation-drift diagnostics and
  the matching host test in the next verified package.
- Keep host simulation, target/image validation and physical results
  separate. The pinned dnsmasq host test passed with IoT/LAN isolation and
  rejected a stopped daemon. QEMU confirmed target binaries launch.
  Virtual WPA2 with mac80211_hwsim remains pending. None of these checks
  establishes a physical ra2 beacon, association or isolation.

### Verified diagnostic image and idle simulation

- #1640 (8dc7f472), run 47657462665: the downloaded TRX is 14581196 bytes.
  SHA-256: 6c515afc9a48c897468b4b765b3323ff45de12f02b88b717add3e7db935f396c.
  The extracted rc contains distinct dnsmasq listener, DNS and DHCP failures.
- Commit 2c7e8672: the service session stays ACTIVE for 24 virtual hours
  without client events when both radios answer status queries. With only
  the 5 GHz replies withheld, it requests steering OFF on both radios
  and logs rai0 and 16000 ms at the modeled timeout. This is host evidence.
- #1641 (2c7e8672, run 47660313040) passed. The desktop TRX is 14581256
  bytes, SHA-256 bfcaa8f31c18f2612fb9dec96ff6061c4c8674ee8eefb4fdcad44abd1d4242c2.
  Local validation passed the board ID, CRCs, size and embedded HNAT policy.
  The extracted binaries contain the MT7603 admission and radio-status
  expiry messages. ABI #1000 (run 47660498579) passed on the same SHA;
  the job log confirms the session test ran, including the idle scenario.
  Matched radio restart completion in rc and physical acceptance remain open.

## IoT activation follow-up on installed #1615 — 2026-12-05

Current readback from the Classic IoT page is configured ON for
`RouterHome-IoT` (`192.168.40.1/24`, DHCP `192.168.40.100–199`). The single
activation request returned an unknown/recovery result. Read-only verification
found `ra2` DOWN, without carrier/traffic and outside `br0`. Treat runtime
activation as FAIL; do not replay the unknown request or claim flash
persistence from the readback. The saved-config record is present, but applied
enable/profile/network/firewall flags are unset.

Before another activation test, use an image whose exact TRX and module
identity are verified and whose diagnostics retain the request ID and result
state. Capture in one run: configured readback; request acceptance; every
status transition; RC activation phase and refusal; `ra2` carrier, bridge,
address and counters; DHCP lease; client Internet/DNS; denied access to main
LAN and router services; Main/Guest continuity; then scan and reboot recovery.
Keep all ACK/resource guards. Record each item PASS/FAIL/NOT RUN. A new
physical image test requires separate owner authorization.

The local, uncommitted Classic client now reports separate `recovery_required`,
`unknown`, status-query failure and mismatched-ID outcomes, with the request ID
and no automatic replay. Its host DOM regression passes. This UI change is not
in the installed image or the verified #1621 artifact.

The untracked WG2 lifecycle script passes its host fixture
(`python3 -B tools/check-wg2-server.py`) for mocked startup, preflight, firewall,
ownership, and rollback cases. Before physical acceptance, verify it is in the
exact TRX, then test simultaneous fresh WG1/WG2 handshakes, SSH through WG2,
continuous SSH through WG1 during a WG2 restart, and separate Internet/NAT/DNS
behavior. Those device checks remain NOT RUN.

The latest read-only attempt to `192.168.31.1` entered through WG1
(`192.168.30.201`); Windows has no Gist route and only RouterHome is UP. WG2's
latest handshake was stale by 7,665 s, so simultaneous-handshake acceptance
is FAIL for this snapshot. Keep the restart/continuity test NOT RUN until Gist
is active and a fresh WG2 route is confirmed.

## Classic VPN settings acceptance (CI #1607)

Source: `220adceef1213e24a0df93697e3a93f9576828d0`.
[CI #1607](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47408520272)
completed successfully in reports-only mode. The image inventory records
all four dedicated VPN pages. The packaged wg2-server.sh SHA-256
`f357c6ef5258c46e6526db953057e3e91da830361513cfe730562168cb8444a3`
matches the source bytes on this revision. The image hash reported by CI is
`2d3763bf7d33fffaf5242f77d7f02691228b7cfaba185d51cc4b428c26f05b38`.
Local lifecycle, firewall rule generation, and Classic navigation fixtures
passed. Final visual and physical checks remain NOT RUN.

- In the final ROMFS, verify editable UDP port and MTU, key rotation,
  persisted endpoint, tunnel address and access policy on the WireGuard
  server page. Verify the dedicated AmneziaWG client hides the inherited
  protocol selector while preserving the fixed AmneziaWG submission.
- On the device, change WG2 port and MTU, then read back the active
  interface and confirm the updated export. Reject the WG1 port and
  verify SSH through WG1 throughout.
- Verify Internet-only blocks WG2 traffic to the main LAN and that
  Internet-and-LAN mode restores the intended forwarding. Repeat after
  firewall regeneration. Test DNS and WAN traffic independently.
- With WG2 stopped, rotate the key and verify the peer list is preserved,
  the public key changes, and an updated client configuration connects.
  Recheck saved settings and key after reboot.

Device acceptance: NOT RUN.

# WR1200JS — план фізичного приймання

## Рішення щодо фізичного приймання

Фізичне приймання проводиться лише для Standard без CAKE/SQM. Статус ACCEPTED присвоюється конкретному TRX Standard після успішного проходження погоджених перевірок. Для SQM #1558 із заводським OFF фізичне приймання не заплановано, статус фізичних перевірок — NOT RUN. CAKE на фізичному пристрої не перевірявся. Результат Standard не поширюється на SQM.

Цільовий образ визначає [політика випуску](../WR1200JS-RELEASE-BASELINE.md).
Перед тестом записати модель і ревізію плати, номер збірки, повний SHA,
SHA-256 TRX і профіль. Підготувати локальний доступ по Ethernet, приватний
експорт конфігурації та перевірений образ відновлення. Прошивання, зміни
налаштувань, перезавантаження та скидання потребують окремого дозволу.

Фізичний протокол вести для вибраного TRX Standard. Перед встановленням звірити
SHA-256 фактичного TRX зі звітом тієї збірки, яка його створила, а після запуску звірити номер збірки
і ревізію у Classic або діагностичному звіті. Результат зараховується
лише для образу, ідентичність якого підтверджено до та після встановлення.

Звіти [Standard #1549](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46161910675)
і [SQM #1550](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46162023724)
на `a9e7ccb6` підтверджують склад образів у CI. Ці запуски не видавали TRX.
Перед фізичним прийманням потрібен файл вибраного TRX Standard
та звіт тієї збірки, яка його створила. Звірити їхні SHA-256, модель,
розмір і профіль. Збіг лише ревізії Git не ідентифікує файл прошивки.

Для кожного рядка записати фактичний результат, час і шлях до приватного
журналу. Поки вимірів на вибраному образі немає, ці поля залишаються порожніми,
а статус — NOT RUN. Діагностику роутера збирати погодженим read-only helper.

| Тест | Дія або команда | Очікуваний результат | Факт і журнал | Статус |
| --- | --- | --- | --- | --- |
| Холодний запуск | Погоджений цикл живлення, діагностика uptime | LAN і WebUI доступні, циклу старту немає | — | NOT RUN |
| Перезавантаження | Classic → Перезапуск, знімки uptime до і після | Новий uptime, доступ і конфігурація відновлені | — | NOT RUN |
| Заводський стан | Погоджене скидання на тестовому пристрої | Classic і штатні заводські параметри, стандартний образ без IoT/SQM | — | NOT RUN |
| Застосування налаштувань Classic | Через Ethernet змінити погоджений параметр тестової служби, перечитати сторінку, звірити фактичний стан і повернути початкове значення | Значення у WebUI відповідає стану служби. Після повернення початкового значення відновлюється попередня поведінка | — | NOT RUN |
| Експорт VPN | У двох сесіях адміністратора одночасно експортувати різні синтетичні профілі і зчитати їхні QR-коди локально | Кожен файл і QR відповідають своєму профілю. Після запитів тимчасові конфігурації прибрано, ключів у системному журналі немає | — | NOT RUN |
| Резервна копія | На тестовому пристрої з дозволом окремо експортувати й відновити NVRAM та сховище. Звірити вибрані параметри, доступ і права каталогу профілів | Параметри та доступ відновлено. Каталог VPN має права 0700. Приватні матеріали залишаються в локальному захищеному сховищі | — | NOT RUN |
| 2,4 ГГц | Підключити клієнтів Main і Guest, перевірити ping та RX/TX | Обидва SSID передають дані, ізоляція Guest відповідає налаштуванням | — | NOT RUN |
| 5 ГГц | Повторити тест Main і Guest на 5 ГГц | Передавання в обидва боки та очікувана ізоляція | — | NOT RUN |
| WAN/LAN | З LAN перевірити шлюз та доступний WAN вузол | LAN і WAN доступні за відповідними маршрутами | — | NOT RUN |
| DHCP | Перепідключити тестового клієнта | Коректні адреса, шлюз і DNS | — | NOT RUN |
| DNS | На клієнті виконати nslookup для погодженого імені через роутер | Відповідь через кожну вибрану схему DNS, включно з DoH і Stubby | — | NOT RUN |
| DNS після втрати WAN | У погоджене вікно перевірити Stubby і DoH окремо та разом до втрати WAN, під час неї й після відновлення. Використати некешовані імена контрольованого домену та журнал WAN | Після відновлення DNS знову працює. За політики лише зашифрованого DNS вихідних незашифрованих запитів немає | — | NOT RUN |
| WPAD / PAC | З LAN отримати /wpad.dat і /proxy.pac та звірити MIME і вміст. Перевірити, чи DHCP або DNS оголошує PAC відповідно до налаштувань | Обидва шляхи повертають чинний PAC. Заводський PAC задає DIRECT. Автоматичне оголошення відповідає політиці | — | NOT RUN |
| Privoxy | З LAN зробити запит через проксі до контрольованого HTTP-сервера. Після погодженого перезапуску служби повторити і звірити доступність із WAN із заданою політикою | Проксі обробляє запит до й після перезапуску. Підключення з WAN відповідає політиці | — | NOT RUN |
| WireGuard | Підключити тестового піра та передати дані | Свіжий handshake і двобічний трафік | — | NOT RUN |
| AmneziaWG | Повторити з окремим погодженим профілем AWG | Свіжий handshake і двобічний трафік | — | NOT RUN |
| WG + AWG | З локальним керуванням через Ethernet підняти WG, запустити безперервний тестовий трафік, потім підняти AWG і перевірити його окремим потоком. Використати різні тестові підмережі. Повторити у зворотному порядку | Обидва тунелі передають трафік в обидва боки. Запуск другого не перериває перший і не змінює шлях керування. Правила та маршрути IPv4/IPv6 відповідають профілям | — | NOT RUN |
| Зупинка одного VPN | Залишити обидва тестові потоки активними, зупинити AWG, а потім повторити окремий прогін зі зупинкою WG. Звірити інтерфейси, маршрути й правила до та після | Зникають лише ресурси зупиненого профілю. Другий тунель і керування доступні. Повторний down успішний | — | NOT RUN |
| ZeroTier | Підключити авторизований тестовий вузол | Доступ відповідає політиці роутера | — | NOT RUN |
| IPv4 policy routing | Через Ethernet зняти `ip -4 rule show` і `ip -4 route show table all` до запуску, з активним профілем і після зупинки. Звірити маршрут і двобічний трафік до адреси в політиці, адреси поза політикою та зовнішньої адреси піра | Цільовий трафік іде за політикою профілю. Зовнішня адреса піра та шлях керування залишаються доступними. Після зупинки відновлюються початкові маршрути й правила | — | NOT RUN |
| VPN DNS і перечитування servers-file | За окремим дозволом активувати профіль із тестовим DNS. Через LAN запросити у роутера унікальне ім’я й підтвердити запит у журналі тестового DNS. Змінити DNS профілю на другий контрольований сервер і повторити з новим ім’ям. Після зупинки VPN повторити запит і звірити файл та журнал | Перший і другий запити надходять до відповідних DNS. Після зупинки запис профілю прибрано й запит обслуговується за звичайною політикою DNS. Записати PID dnsmasq до та після зміни, щоб відрізнити перечитування від перезапуску | — | NOT RUN |
| Переназначення WAN | За окремим дозволом перевірити штатний WAN і кожен варіант LAN1–LAN4, зберігаючи керування через інший LAN-порт. Після кожного перемикання звірити фізичний роз’єм, отримання адреси WAN і доступ із LAN. Наприкінці повернути штатну схему | Вибраний порт працює як WAN. Початковий WAN ізольований під час переназначення. Решта LAN-портів зберігають доступ. Після повернення штатної схеми доступ і початковий WAN відновлюються | — | NOT RUN |
| Ізоляція служб керування | На погодженому тестовому пристрої звірити адреси прослуховування й правила INPUT для IPv4 та IPv6. Із тестових LAN, Guest і WAN перевірити доступність увімкнених служб за чинною політикою. Окремо перевірити TCP 1688 при заводському OFF і після погодженого ввімкнення служби | Вимкнена служба не прослуховує порт. Кожна ввімкнена служба доступна лише з дозволених мереж в обох сім’ях адрес | — | NOT RUN |
| IPv6 policy routing | Через Ethernet зняти `ip -6 rule show` і `ip -6 route show table all` до старту VPN, з активним профілем і після його вимкнення. Перевірити `ip -6 route get` та двобічний трафік для дозволеного префікса, адреси поза політикою й IPv6-адреси піра. Повторити з двома тунелями й після зупинки лише одного | Тестові потоки йдуть через очікувані інтерфейси, адреса піра доступна через зовнішній маршрут. Після зупинки прибрано лише правила та маршрути цього профілю, другий тунель і доступ до керування працюють | — | NOT RUN |
| Повний номер VPN-таблиці | Для образу з backport RT_TABLE_COMPAT записати повний номер таблиці з плану профілю. Зіставити його з виводом `ip -4 rule show`, `ip -6 rule show` і результатами читання маршрутів у цій таблиці. Після погодженого Down звірити стан обох профілів | У виводі видно повний номер таблиці в обох сім’ях. Down прибирає правила лише вибраного профілю, а правила другого профілю залишаються | — | NOT RUN |
| VPN IPv6 поза тунелем | На погодженому тестовому пристрої з увімкненим IPv6 WAN перевірити контрольний IPv6-потік під час роботи IPv4-only профілю. Повторити з dual-stack профілем до і після погодженого відключення піра. Одночасно звірити маршрут і трафік на WAN | Трафік відповідає задокументованій політиці профілю. Потік, для якого задано блокування без тунелю, не з’являється на WAN. Якщо політика дозволяє прямий IPv6, це записано у фактичному результаті | — | NOT RUN |
| VPN failover | На тестовому клієнті від’єднати основний тунель | Очікуваний резервний шлях або блокування відповідно до обраної політики | — | NOT RUN |
| VPN rollback і повторний запуск | На тестовому пристрої з локальним Ethernet-керуванням залишити один тунель активним. За окремим дозволом викликати контрольований збій після початку застосування другого тестового профілю. Зняти знімки адрес, правил і маршрутів обох сімей та DNS до спроби, після збою і після повторного `down`. Усунути причину збою та запустити профіль знову | Після збою прибрано ресурси лише невдалого запуску. Перший тунель і керування залишаються доступними. Якщо відкат неповний, помилка видима, а повторний `down` завершує очищення. Після усунення причини другий профіль відновлює двобічний трафік | — | NOT RUN |
| Відновлення попередньої прошивки | У погоджене вікно на тестовому WR1200JS звірити SHA-256 відомого робочого TRX, виконати погоджений сценарій повернення й зафіксувати ревізію після завантаження. Через Ethernet перевірити WebUI, WAN, DHCP і DNS | Завантажується саме погоджений образ відновлення, керування через LAN і базові служби доступні | — | NOT RUN |
| USBIP | Підключити й від’єднати тестовий USB-пристрій із LAN | Експорт доступний з LAN за налаштуванням | — | NOT RUN |
| Довідка USB-принтера | У ROMFS вибраного TRX і після запуску в Classic → USB → Принтер перевірити довідку EN/UK/RU та обидва посилання з ПК | Для профілю з USB/IP є інструкція з друку й підключення через USB/IP, застереження щодо сумісності ASUS та чинні посилання на usbip-win2 і ASUS. Для профілю без USB/IP секції USB/IP немає | — | NOT RUN |
| USB-принтер у Windows | Записати модель принтера, версії Windows, драйвера виробника та USB/IP-клієнта. Надрукувати тестову сторінку через доступну штатну службу друку, потім окремо під’єднати експортований принтер через USB/IP і повторити друк | Windows розпізнає пристрій через Plug and Play після USB/IP attach. Обидва сценарії друку мають окремі результати. Після від’єднання USB/IP штатний друк знову доступний | — | NOT RUN |
| МФУ через USB/IP | Перевірити сканування та двосторонній статус у програмі виробника на сумісному МФУ. Повторити підключення після погодженого обриву LAN або перепідключення USB | Зафіксовано результат кожної функції та спосіб відновлення, автоматичний або ручний. Підтримку ASUS Utility зараховувати окремо лише після тесту саме з цією утилітою | — | NOT RUN |
| QoS/HWNAT | Погоджений прогін iperf3 на контрольованих вузлах | Пропускна здатність і лічильники відповідають вибраному режиму | — | NOT RUN |
| CAKE/SQM, окремий профіль | Після погодженого заводського скидання звірити стан SQM у Classic і знімок `tc qdisc show`. Увімкнути SQM, перевірити обидва напрямки через iperf3, вимкнути й повторити знімок. Окремо перевірити відновлення збереженого стану ON після перезавантаження | Заводський стан OFF. Після ввімкнення CAKE працює для вихідного трафіку й на IFB для вхідного. Після вимкнення правила SQM прибрано. Після погодженого перезавантаження збережений стан ON відновлюється | — | NOT RUN |
| SQM і прискорення | На окремому профілі зафіксувати налаштування HWNAT/Shortcut-FE, завантажені модулі та лічильники контрольного потоку до ввімкнення SQM, під час шейпінгу й після вимкнення. Повторити з початково вимкненим прискоренням | Поки SQM працює, модулі прискорення не обслуговують контрольний потік. Після успішного очищення черг відновлюється саме початково налаштований режим. Якщо очищення не вдалося, RC повідомляє про помилку й залишає прискорення заблокованим | — | NOT RUN |
| zram | Переглянути стан у Classic під контрольованим навантаженням | Статус відповідає налаштуванню, помилок ядра немає | — | NOT RUN |
| 802.11k/v/r окремо на 2,4 і 5 ГГц | Для кожного діапазону зафіксувати стан підтримуваних параметрів у Classic. З сумісним клієнтом і другим тестовим BSSID на тому самому діапазоні перевірити Neighbor Report (k), BSS Transition Management (v) та FT-перехід (r). Записати фактичний обмін кадрами або діагностику клієнта для кожного протоколу | Статус кожного протоколу зазначено окремо для обох діапазонів. Успішний перехід без підтвердження протоколу залишає відповідну перевірку відкритою | — | NOT RUN |
| Band Steering | Перемістити сумісного клієнта між діапазонами | Перехід видно в журналі, зв’язок відновлюється | — | NOT RUN |
| Перезапуск Wi‑Fi з Band Steering | З Ethernet зафіксувати стан RC, обох радіо, Main/Guest і демона. За окремим дозволом послідовно перезапустити 2,4 і 5 ГГц, дочекавшись відновлення після кожної дії. Зняти журнал RC і стан інтерфейсів до та після | Main і Guest на перезапущеному радіо знову передають дані. Другий діапазон і Ethernet залишаються доступними. Після відновлення працює один координатор Band Steering, перехід клієнта між діапазонами підтверджено | — | NOT RUN |
| Аварійне відновлення Band Steering (#1564 або новіша ревізія з виправленням) | На тестовому WR1200JS з окремим дозволом і керуванням через Ethernet зафіксувати PID, статус обох радіо та безперервний трафік клієнтів. Після контрольованого аварійного завершення лише демона перевірити журнал, новий PID і стан steering. Окремо перевірити швидкий повторний збій та штатне вимкнення | Після першого збою піднявся новий екземпляр і підтверджено активність steering на обох діапазонах. Wi-Fi не перезапускається. При повторному збої протягом 60 секунд і після штатного вимкнення автоматичного повторного запуску немає. Результат переходу клієнта між діапазонами записати окремо | — | NOT RUN |
| Стабільність 24 год | Погоджений тривалий трафік і періодичні виміри з клієнтів | Без зависань, самовільних reboot і втрат керування | — | NOT RUN |

При втраті керування, помилці ядра або порушенні ізоляції припинити
приймання, зафіксувати стан і застосовувати відновлення лише за окремим
дозволом.

## Ідентифікація кандидатів із перевіркою пакування

CI перевірив два образи з ревізії `600028c62570ba07a30fe7d564f11a89ca9620f9`. Обидва запуски опублікували звіти. Перед фізичним прийманням звірити SHA‑256 фактично наданого TRX із записом для того самого профілю та ревізії.

- Standard, `WR1200JS_4.4.198.9-1553_600028c6.trx`, 13064967 байтів, SHA‑256 `2e9a876914a24e3c7d924a6a29b447f7c6af50d5f97c01b847c4ff222b3591ec`. [Звіт CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46231663426)
- SQM, `WR1200JS_4.4.198.9-1554_600028c6.trx`, 13099779 байтів, SHA‑256 `ab3c595aa53c876fa09928c44a9923d6bda454bb4b1d070282bfab80fec7047b`. [Звіт CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46231665766)

Фізичні перевірки для цих образів — NOT RUN.

Standard #1559 на `30459122fe4339b41cc5cf2f7d23d666e6558d68`: `WR1200JS_4.4.198.9-1559_30459122.trx`, 13064879 байтів, SHA-256 `b8a2ebeca164ba6b13c69a66a97986ea97fd5a8ed4fef033a9afe8a05cd67d8a`. Дві спроби збіглися за SHA-256 TRX. CI зберіг лише звіти. Для фізичної перевірки потрібен файл із цим SHA-256. [Друга спроба CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46259312436/attempts/2)

Standard #1560 на `363346cc9177ff44e582ac3768b47659ffe8d771`: `WR1200JS_4.4.198.9-1560_363346cc.trx`, 13064855 байтів, SHA-256 `d376a9cc581ac63b61f1fd5684f8e5393bcddf716d71d38a6a7d2d623cc5eb77`. CI зберіг лише звіти. Фізичне приймання — NOT RUN. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46265965409)

Standard #1562 на `19d3de0f` із backport RT_TABLE_COMPAT: `WR1200JS_4.4.198.9-1562_19d3de0f.trx`, 13065967 байтів, SHA-256 `89624a73f0fc2c4988d2e74e2dfd94518080a9841b1677f0fdfc4a8e5b04a27b`. Звіти VPN і ROMFS узгоджено. CI зберіг лише звіти. Фізичне приймання — NOT RUN. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46269702406)

Для Standard #1562 звіти збірки, ROMFS, TRX і ZIP посилаються на той самий SHA-256 образу. У маніфесті зі 1247 звичайних файлів ROMFS збігаються SHA-256 усіх дев’яти VPN-файлів зі звіту пакування. Перевірка TRX підтвердила ідентифікатор плати, довжину, контрольні суми та політику вбудованого DTB. Звіт ZIP підтвердив шість очікуваних вкладень, включно з конфігурацією, інструкцією та ліцензійними матеріалами. Ці результати підтверджують склад і структуру образу CI. Фізичні сценарії VPN та Wi-Fi потребують виконання на вибраному TRX.

Правило для довідки USB-принтера: локальна збірка Standard на `19d3de0f` передує зміні Classic WebUI. Рядок перевірки довідки виконується на окремому Standard TRX із ревізії, що містить цю зміну. Записати SHA ревізії та SHA-256 цього TRX. Результати перевірок старішого образу не підтверджують наявність довідки.

## Standard #1566 — відновлення DNS

[CI #1566](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46301768928) пройшов на `df64e7f9`. TRX `WR1200JS_4.4.198.9-1566_df64e7f9.trx`, 13066023 байти, SHA-256 `1a9f956b9ef35b1deda4bc900a77983b0eac4a3e8bc6c9614f48bb5f9b083351`. У SquashFS підтверджено виправлення Stubby та конфігурації dnsmasq.

Після встановлення записати версію, маршрут WAN, стан процесу Stubby та слухача 5453. Із клієнта LAN та окремо через VPN перевірити доступ за зовнішньою IP-адресою, некешований DNS-запит і HTTPS. За окремим дозволом перевірити перехід Stubby → DNS провайдера → Stubby. У режимі DNS провайдера підтвердити фактичні upstream-сервери dnsmasq та успіх нового DNS-запиту. Після повернення до Stubby підтвердити слухач 5453 і повторити DNS та HTTPS. В обох режимах перевірити відсутність помилки вкладеного servers-file.

Фізичний знімок 2026-11-29: PASS для завантаження саме #1566, ідентичності байтів TRX у розділі firmware за SHA-256, SSH через RouterHome, DNS-запиту Windows через роутер і HTTPS IPv4 через тунель (HTTP 200, локальна адреса клієнта з VPN). Stubby прийняв повторний запуск, новий екземпляр слухав TCP/UDP 5453, dnsmasq використовував дві окремі директиви servers-file. Band Steering повідомив active. Сирі журнали збережено приватно на ПК.

Повторна перевірка #1566 через RouterHome: Windows отримала відповідь роутера для www.iana.org, а під час перевірки було одне встановлене TCP-з’єднання на порт 853. SSH через wg1 підтвердив двосторонній доступ, останній успішний handshake був 27 секунд тому. HTTPS-запит до сервера Codex повернув HTTP 405 через VPN, що підтверджує доступність сервера для клієнта. Авторизований обмін застосунку Codex окремо не тестувався.

Цільовий тест DNS для #1566: dnsmasq та бібліотеки витягнуто з TRX і запущено під MIPS QEMU на loopback. Демон завантажив штатний і VPN-списки, а після SIGHUP перечитав обидва зі зміненими адресами без перезапуску та без illegal option. Фізичне перемикання між Stubby і DNS провайдера має окремий статус NOT RUN.

NOT RUN: клієнтський тест із LAN, перемикання Stubby і DNS провайдера, IPv6 через VPN, аварійне відновлення Band Steering і фактичний перехід між діапазонами, USB/IP із Windows та повне приймання.

Перевірка передумов IPv6 через RouterHome: Windows не мала маршруту до зовнішньої IPv6-адреси, інтерфейс мав лише link-local і multicast маршрути. На #1566 не виявлено IPv6-маршруту за замовчуванням чи глобальної IPv6-адреси на wg1. Наскрізний тест IPv6 через тунель — NOT RUN через відсутність налаштованого IPv6-шляху. Це спостереження не оцінює IPv6 policy routing на двостековій конфігурації.

Відтворюваність #1566: у GitHub Actions підтверджено один успішний запуск на точному SHA, спроба 1. Порівняння з #1565 показало однакові runner, компілятор, readelf і п’ять контрольних сум конфігурацій та реєстрів залежностей. Час ядра і SquashFS змінився з ревізією. Перевірка повторної збірки з тією самою ревізією та номером збірки залишається відкритою.

Цільові тести VPN для #1566: 43 сценарії менеджера під MIPS QEMU/PRoot і 9 перевірок оболонки служби під BusyBox образу пройшли. Звіт служби прив’язаний до SHA-256 TRX. Перевірено блокування, вибір профілю, публікацію та очищення DNS. Мережеві команди підставні. Фізичний Apply/Down і відкат policy routing залишаються NOT RUN.

Фізичні спостереження #1566: Main 2,4 і 5 ГГц підняті, ra0 і rai0 входять до br0 разом з eth2. Guest вимкнено на обох діапазонах, трафік та ізоляція Guest — NOT RUN. Через RouterHome обидва PAC-ендпойнти, /wpad.dat і /proxy.pac, відповіли HTTP 200 з application/x-ns-proxy-autoconfig та однаковим вмістом. Автоматичне оголошення PAC через DHCP/DNS з клієнта LAN — NOT RUN.

Межа штатного VPN-сервера #1566: Classic та wgs.sh використовують один серверний профіль vpns_wg_protocol і один інтерфейс wg1. Перемикання на WireGuard замінить активний сервер AmneziaWG. Тест штатного WireGuard потребує незалежного доступу до роутера. Одночасна робота протоколів потребує окремих інтерфейсів і незалежного профілю, а зміна протоколу в Classic цей сценарій не перевіряє. Статус обох сценаріїв — NOT RUN.

Повторний знімок Standard #1566 після 6 годин 13 хвилин роботи показав активний Band Steering і слухача Stubby на TCP/UDP 5453. У доступному журналі за цей проміжок не знайдено помилок вкладеного servers-file, невдалого перезапуску Stubby або зупинки Band Steering. HTTPS через RouterHome повернув HTTP 200. Це пасивне спостереження, фізичний тест відновлення після примусового збою ще відкритий.

Окрема збірка [SQM #1567](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46342553850) запущена на тому самому df64e7f9 у режимі «Лише звіти». Вона перевіряє профіль CAKE/SQM із заводським OFF. Звіт CAKE підтвердив заводський OFF, наявність модулів і ручного керування, а також відсутність CAKE як дисципліни черги за замовчуванням. CI завершився успішно. TRX `WR1200JS_4.4.198.9-1567_df64e7f9.trx`, 13100939 байтів, SHA-256 `bed4092e3f2831437ee3c8290cfb88aaf71f7d87b6b6337e083ffc98ea2bc42a`. Звіти TRX, ROMFS, входів збірки й ZIP узгоджені. Фізичне приймання не заплановано.

Резервні копії #1566: тест JavaScript на сторінці Classic і state.js із точного TRX пройшов для дозволеного сеансу, скасування, форм і повідомлень про результат. Окремий локальний тест відновлення прав каталогу VPN пройшов для 0700/0600 та відмови на символічному посиланні. На фізичній #1566 каталог профілів відсутній. Фізичне відновлення резервної копії та перевірка прав після нього — NOT RUN.

## Одночасні вхідні сервери AmneziaWG і WireGuard

**PASS — пакування wg2.** [Standard #1573](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46694607413) перевірив вміст TRX на ревізії `8000431604a7b69aaba865b46e6c6412f05865ea`. SHA‑256 образу `8bd0bd346ea5110769bd5c8e06aa15b59ea4b3146bbf4c6be73ea2f7d984956a`. CI працював у режимі «Лише звіти». Фізичне приймання — NOT RUN.

У #1566 штатний `wgs.sh` використовує лише `wg1`. На гілці аудиту `1f22f650` спостерігач handshake також опитує лише `wg0` та `wg1`. Підтримка окремого сервера `wg2` потребує власної конфігурації, запуску й зупинки, правил firewall і спостереження в Classic.

Межі інтеграції wg2: чинні поля vpns_* запускають EVM_RESTART_VPNSVR, а restart_wireguard_server передає restart скрипту wgs.sh для wg1. Для wg2 потрібні власний простір налаштувань і власна подія Apply. У перевірці RC підставити обробники та підтвердити, що Apply/stop/restart wg2 не викликають wgs.sh або його спільний vpns_post_script.sh. Експорт wg2 формує файл і QR у браузері через HTTPS із X25519. Перевірити, що приватний ключ клієнта лишається в браузері, а обидва формати містять однаковий профіль вибраного піра. Додатково відхиляти конфлікт порту або підмережі до змін активного стану.

Приймання окремого `wg2`: звірити унікальні ключі, UDP-порт і підмережу, встановити обидва handshake й підтвердити доступ через кожен тунель. Під час Apply, stop і restart `wg2` вести безперервний тест на `wg1` і звіряти його інтерфейс, маршрути та правила до й після. Окремо перевірити DNS, routing і NAT для клієнта `wg2`, експорт конфігурації Windows і відкат після відмови запуску. Статус фізичних сценаріїв — NOT RUN.

**VPN-матеріали для публікації — відкрито.** Зафіксовані архіви WireGuard Tools 1.0.20210914 і AmneziaWG Tools ee0f0a9a містять однаковий GPLv2 COPYING із SHA-256 `8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643`. Артефакт distribution-notices #1574 не містить цих матеріалів. Перед публікацією звірити повідомлення й точні джерела з фактичними VPN-бінарниками та модулями вибраного образу.

**Автозапуск wg2 із затриманим WAN — NOT RUN.** У #1573 початкові ipt_filter_default та ipt_nat_default не створювали ланцюги WR_WG2_*. Коміт 9b56a2ff оголошує їх у початковому firewall і викликає start-managed. [Standard #1574](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46702285042) підтвердив пакування wg2 в режимі «Лише звіти» на `9b56a2ffc06c22d693a2b5e63cb8df82be7383e4`, SHA-256 TRX `afff361089af0a3c56ab63898556d921f8eae105b377ed1ec402b92ef330dfcd`. Перевірити завантаження без WAN, підключення WAN після старту та появу правил після штатного start_firewall_ex. Звірити журнал запуску, handshake і доступ через wg2 після підняття WAN.

**Повне тунелювання wg2.** Окремі ланцюги WR_WG2_FORWARD і WR_WG2_SNAT дозволяють IPv4-трафік активного wg2 через поточний WAN, якщо ввімкнено NAT. Зворотний трафік використовує штатну обробку ESTABLISHED/RELATED. PASS на стенді WSL з veth: UDP пройшов обидва ланцюги, WAN-вузол побачив адресу після MASQUERADE, відповідь повернулася клієнту. PASS у локальному тесті JavaScript: файл і QR містять однаковий необов’язковий DNS у повному режимі. Для WR1200JS перевірити доступ за IP і DNS через справжній тунель, зміну WAN, очищення після Stop і безперервність wg1. Статус цих перевірок — NOT RUN.

**Стенд WSL — PASS.** Два нативні тунелі WireGuard встановили handshake і передавали ICMP. Під час видалення й повторного створення серверного wg2 через wg1 пройшли 20 із 20 пакетів. Після ручного перезапуску клієнтського wg2 підтверджено новий handshake і відповідь на ping. Автоматичне відновлення клієнта, пара AmneziaWG + WireGuard, безперервний SSH і робота штатних обробників Padavan на роутері — NOT RUN.

**Перевірка залежностей wg2.** У ROMFS Standard #1571 (77d0d877) підтверджено наявність ip, wg-standard, flock, netstat, awk і stat. Під QEMU MIPS пройшли локальні перевірки параметрів ip для читання адрес і таблиць маршрутів, netstat для UDP, flock і stat. wg-standard повідомив версію 1.0.20210914. Створення тунелю та передавання трафіку на роутері — NOT RUN.

**QR-код для обох VPN-серверів.** Для обох використовувати локальний рендерер `wifi-qrcode-renderer.js` із нової реалізації QR для Wi-Fi. У QR-коді передавати конфігурацію відповідного VPN-клієнта. Classic має показувати окремий QR-код вибраного піра для AmneziaWG RouterHome (wg1) і для WireGuard (wg2) після явної дії адміністратора. Перевірити імпорт у відповідному клієнті, збіг із конфігурацією того самого піра, правильний endpoint і handshake. Перевірити, що зміна профілю або піра очищає попередній QR-код, а ключі не потрапляють у журнали чи кеш. Статус приймання — NOT RUN.

**WG2 apply failure semantics.** Preflight rejection preserves the active
interface. After successful preflight, Apply stops the previous wg2 before
starting its replacement. Rollback at that point removes the failed
replacement and refreshes the wg2 firewall chains. Restoring the previous
wg2 session is not covered by this path. The host fixture passes cleanup
and wg1 ownership checks. On hardware, check wg1 SSH continuity and the
wg2 interface and chains during both preflight and post-stop failures.

**WG2 Standard image reference for physical acceptance.** [Standard #1575](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46705654564) built source `9b56a2ffc06c22d693a2b5e63cb8df82be7383e4` in reports-only mode. Both attempts with ccache disabled produced TRX SHA-256 `b98c3f7a010289464254f3e43ecda359a41387e4f81ccf5d0cfbc0eb1f7369eb`. Match the actual test image to its source and TRX hash before attributing results. Physical WG2 acceptance remains NOT RUN.

**PASS, Standard #1576 reports-only (`879569901e3ede728549917f19b5319110c621c0`).**
The packaged wg2 lifecycle fixture passed under MIPS BusyBox ash with a mocked
network. Artifact `15524072919` contains both pinned tools' GPLv2 COPYING files,
each with SHA-256 `8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643`.
Board build status reports TRX SHA-256
`950f667cf6334e98655e621b133415a4fcd6aca33c4bd55a6421ca19975c038f`.
The final image report sets `wg2_content_verified: true`.
Physical interoperability and distribution review for the selected release
image remain open. [CI #1576](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46714067731)

## WR1200JS experimental IoT + WG2 #1585

**PASS, CI image verification.** The board, IoT and WG2 reports agree on TRX SHA-256 `58b23e1749b5067640aa49f1b647b8cc5d2b026befbdcd824220d5334048d3e7`. The image is 14,532,550 bytes with 1,654,842 bytes remaining in the firmware partition. The original gate still lists 20 experimental results. Artifact 15611353972 contains reports only, with no downloadable TRX.

[Run #1585](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46892179826)
uses source `4ffa0669319024e0d1cfc923a4ffb1ddcd37c1f5` for Classic without SQM.
The owner authorized packaging with the exact 20 experimental results
from #1579. Before attributing any image PASS, verify that the original
gate still reports those exact results, that the image board/content
reports share one TRX SHA-256, and that both IoT and WG2 content reports
refer to that digest. The public CI artifact contains reports only.
Full scan, ra2 recovery, concurrent WG1/WG2 handshake and continuous SSH
through WG1 during WG2 restart are physical checks and remain NOT RUN.

**PASS, combined MIPS binary identity and WG2 markers.** In artifact
15611353972, the downloaded rc and HTTPD SHA-256 values match the
staging report. The relinked rc includes the WG2 start/apply/stop event
names, and HTTPD includes InitWG2Server, ApplyWG2Server,
WG2PeerExportInfo and WG2ServerStatus. Execution and simultaneous
tunnels remain NOT RUN.

**PASS, local WSL combined image.** Source `4ffa0669319024e0d1cfc923a4ffb1ddcd37c1f5`.
TRX SHA-256 `b9ee373528fabea9e3ea8fc7eb33ac8a8cd33bc33856e9a03ba65c21665be507`,
14,535,470 bytes. Board structure, CRCs, complete extracted ROMFS and WG2
content checks passed. The local SHA differs from CI #1585. Use the local
SHA to identify the file during physical acceptance. Device tests are NOT RUN.

**Local candidate coverage.** The wg2 script extracted from the local
TRX passed its MIPS BusyBox ash lifecycle fixture under QEMU with a mocked
network. On hardware, use this image to check ra2 startup, DHCP and
isolation, Main/Guest continuity and wg1/wg2 coexistence. The checked
MCU allocator at this revision issues IDs 1 through 15. This image
cannot test firmware echo for IDs above 15. A complete 11/13-channel scan
requires 22/26 checked commands plus restore; retain the exhaustion stop
and record it separately from successful scan recovery. Hardware tests
remain NOT RUN.

## Classic VPN navigation in the combined IoT + WG2 image

**PASS, CI #1586 image contents.** Source `c7b7a12d1c6b93f585a6e5616dc13c4a3cab3d56`.
The IoT and WG2 reports identify the same 14,566,168-byte TRX with SHA-256
`47f8d2324a5d0b3bf1834c53ae8d75049e38d52badeaf3b7c0ef0f23e219e7ee`.
Its extracted SquashFS inventory contains ZeroTier, both catalog choosers
and the four protocol-specific server and client pages.
[Combined image reports](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46931794450/artifacts/15635086096)

The dedicated-form initialization fix in `4069f315` is tracked in a
[separate CI run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46933599305).
**PASS, CI #1587 image contents.** Exact source `4069f3156679a9e5020e9a37888ae689762c2665`, 14,565,540 bytes, SHA-256 `2104b7aad8bf38a3ff390bc9bb6a1df18d978876a20a8d4df30bc83ddcf24865`. The IoT and WG2 reports agree, and all seven tunnel navigation pages are present in the extracted image.

Physical page navigation, Apply and tunnel coexistence are NOT RUN.

**PASS, updated local MCU diagnostic image.** Source `3e9408bf1cbf4a33ca847fb2f35132f00d2a8d04`
with the local MCU ACK diagnostic overlay. Verified TRX SHA-256 `561d098d1027e56c1f0393a54d4f55aa70bdff16517d8b2c1fcf6ae43e1c2896`,
14,568,764 bytes. The extracted MT7603 module matches the
staging hash and contains both diagnostic log markers. This image includes
the dedicated VPN pages and supersedes the older diagnostic image for
combined hardware testing. Driver startup, MCU echo, full scan and VPN
coexistence remain NOT RUN.

**PASS, local diagnostic/control image comparison.** The uImage payload
before SquashFS is byte-identical across the two `3e9408bf` images.
The SquashFS listings agree on 1,660 paths, modes, numeric
owners and symlink targets. Of 1,257 regular files, only the MT7603 module
has a different SHA-256.

**PASS, packaged VPN scripts under MIPS BusyBox/QEMU.** On the same local
diagnostic TRX, the scripted WG2 fixture passed preflight, startup,
rollback and ownership. The shipped WG1 server/export fixture passed
AmneziaWG validation, WireGuard option exclusion and failed-start cleanup.
The fixtures used simulated network operations. Physical interoperability,
SSH continuity and Windows import remain NOT RUN.

## Standard #1565 з відновленням Band Steering і виправленням USB/IP

[CI #1565](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46295805836) пройшов на `2818c80b0f7171538e25bfaad8ca1458958e07b6`. TRX `WR1200JS_4.4.198.9-1565_2818c80b.trx` має 13066091 байт. SHA-256 `3642632a2407801f552a7d11afad43a35601703e25ae08c09933eeb28254833f`. Перевірки структури й профілю Standard пройшли. У SquashFS підтверджено код відновлення Band Steering у `sbin/rc`, відсутність `RPATH`/`RUNPATH` в обох утилітах USB/IP зі збереженням `libudev.so.1` та правки Classic WebUI.

Для відкату збережено TRX встановленої ревізії [#1526](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/45453759722), `ba84894e`, SHA-256 `ee353dac70cb65210d43a38db0b208084e39312d67b3f34948047005de8eed42`. Дозвіл власника на прошивання #1565 отримано. Прямий Ethernet-доступ, можливість увійти в Breed і актуальність приватних резервних копій ще потребують підтвердження. Маршрут керування під час перевірки йшов через VPN RouterHome. Фізичне приймання — NOT RUN.

## Standard #1563 із правками Classic WebUI

[CI #1563](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46290619263) пройшов на `5b0da3ce86b4cf795ad9a260e98d040ac936d658`. Завантажений TRX `WR1200JS_4.4.198.9-1563_5b0da3ce.trx` має 13066075 байтів. SHA-256 `388b0aa16d1567c1acc3c134a9119f9f38a4df4ea4ec91a204f7e59ba4724b50` збігається зі звітами збірки, ROMFS і ZIP.

У SquashFS цього TRX підтверджено лівий відступ 10 px на сторінках VPN-клієнта та VPN-сервера і довідку USB-принтера з посиланнями для Windows та перекладами EN/UK/RU. Перевірка структури образу й статичний перегляд виконані. Фізичні сценарії та сумісність Windows — NOT RUN.

## Локальний кандидат Standard для фізичного приймання

### Standard 19d3de0f, локальна збірка WSL

- TRX `WR1200JS_4.4.198.9-1562_19d3de0f.trx`, 13066031 байт, SHA-256 `ac0ca8c6f3f9118321937b6e451b571a4844697a47a60b6c88a5b68878f9be22`.
- Локальний `WR1200JS_4.4.198.9-1562_19d3de0f_TEST.zip`, 13032360 байтів, SHA-256 `a5c3d84a38aeda4be6fdc3a4fb7ab48bc3dc002c9cc464b5acc00b761d66dbbe`.
- Перевірки TRX, ROMFS, вбудованої конфігурації ядра та всіх шести вкладень ZIP пройшли. Синтетичний тест SquashFS повторено без успадкованого `SOURCE_DATE_EPOCH`, який конфліктував із власними параметрами часу тесту.
- Локальний TRX має інший SHA-256, ніж однойменний CI TRX. Склад шляхів ROMFS і конфігурація ядра збігаються. SHA-256 16 файлів ROMFS відрізняються, зокрема `usbip` і `usbipd`. Конфігурації прошивки збігаються після підстановки шляху компілятора CI. Деталі у локальному `.scratch/wr1200js-local-19d3de0f/compare-local-to-ci-1562.json`.
- Фізичне приймання — NOT RUN. Для протоколу ідентифікувати образ за локальним SHA-256. Довідку USB-принтера перевіряти на наступній ревізії, що містить зміну WebUI.

### Попередній локальний образ eb89aa66

Образ `WR1200JS_4.4.198.9-1_eb89aa66.trx` має 13065471 байтів. SHA-256 `17084612056a7bafec91ecc1f895b865aee4b7e0881d079dee6df2651363b00f` збігається у файлі та звітах TRX, ROMFS і ZIP.

Ревізія overlay — `eb89aa66` із локальним виправленням рецепта ipt2socks. Перед початком приймання звірити хеш фактично наданого файла. Статус фізичних перевірок — NOT RUN. Збірку та її входи описано в [історичному описі збірки](https://github.com/Andrzej1973/padavan-4.4.198/blob/323fdce07e76ef2d5654e13d5f2a84504df5f6c2/README-WR1200JS-OFFLINE.md).

Для локального Standard під MIPS QEMU пройшли перевірка синтаксису dnsmasq, перечитування servers-file після прямого SIGHUP без перезапуску та перевірка публікації списку службою VPN перед запитом сигналу. Останній тест підміняв killall і охопив IPv4/IPv6, заміну та очищення. Наскрізний тест під MIPS QEMU також підтвердив, що після виклику dns-sync наступний DNS-запит обслуговує новий сервер без перезапуску dnsmasq. У тесті підмінено NVRAM і пошук процесу через killall. На фізичному пристрої потрібно перевірити штатну доставку сигналу й пересилання запитів із LAN через дійсний VPN-профіль. Статус фізичного сценарію — NOT RUN.

Локальний тестовий пакет `WR1200JS_4.4.198.9-1_eb89aa66_TEST.zip` містить шість перевірених вкладень. SHA-256 ZIP — `a49ff213f93b17b1c5dd82b8672b92a95cd5d0901493e48206638b7dd6f4cc27`. Перед прийманням звірити також SHA-256 TRX після розпакування.

## Метадані /dev/mem

Статус Standard #1566: **PASS для метаданих**. На роутері /dev/mem — символьний вузол 1:1, власник і група 0:0, права 0660. /proc/config.gz та звіт CI збігаються щодо CONFIG_DEVMEM=y і вимкненого CONFIG_DEVKMEM. Для вибраного образу Standard звірити
`CONFIG_DEVMEM=y` у звіті ефективної конфігурації ядра, прив’язаному до TRX.
На погодженому тестовому роутері через read-only helper записати наявність,
тип вузла, власника, групу та права `/dev/mem`. Для цього достатньо
метаданих файлової системи. Якщо вузол доступний для читання або запису
всім користувачам, зафіксувати FAIL і зберегти вивід перевірки.

У локальному Standard вбудована конфігурація підтвердила CONFIG_DEVMEM=y і вимкнений CONFIG_DEVKMEM. У вихідному драйвері відкриття /dev/mem перевіряє CAP_SYS_RAWIO. Ефективна конфігурація не містить CONFIG_STRICT_DEVMEM, тому цей профіль не дає підстав вважати доступ до фізичної пам’яті обмеженим політикою STRICT_DEVMEM. Режим, власник і група вузла на пристрої ще потребують перевірки метаданих.

## Додаткова перевірка очищення VPN після зникнення інтерфейсу

Перед фізичним тестом зафіксовано контрольний результат WSL: після видалення тестового інтерфейсу адреси й маршрути IPv4/IPv6 зникли, а правила з iif залишилися в стані detached. Цільовий MIPS ip під QEMU повертав Cannot find device для адрес і маршрутів. Видалення правил через MIPS ip під QEMU повернуло Operation not supported, тому фізичний сценарій має окремо підтвердити видалення кожного правила та збереження сторонніх правил.

Статус Standard: **NOT RUN**. Виконувати лише на погодженому
тестовому пристрої з локальним Ethernet-доступом і незалежним тунелем
для контролю. Перед тестом зафіксувати точний TRX та знімки policy rules,
маршрутів, адрес і DNS обох профілів.

Після погодженого зникнення інтерфейсу тестового профілю виконати штатний
`down` двічі. Маршрути й адреси зниклого інтерфейсу можуть уже бути
відсутні. Незалежно звірити відсутність policy rules цього профілю для
IPv4 та IPv6 і повернення DNS до попередньої політики. Другий тунель
має зберегти маршрути, правила та двобічний трафік. Якщо стан правила
невідомий або очищення не завершилося, зафіксувати помилку та перевірити,
що стан для повторного очищення збережено.

## EoIP

У поточній конфігурації Standard EoIP не вибрано. Для готового TRX
зафіксувати результат перевірки відсутності модуля, контролера й сторінки
Classic. Для окремого образу з EoIP перевірити двобічний трафік між
погодженими пірами, прив'язку до вибраного мосту та очищення після
вимкнення зі збереженням сторонніх інтерфейсів. Перевірки TRX і пристрою
для поточного кандидата — NOT RUN.

## Історичний протокол peer82

Наступні записи збережено для історії експериментального IoT-кандидата.

## Тестовий кандидат peer82 №1485

Для узгодження першого тесту використати артефакт 14749514550, образ
WR1200JS-IoT-CANDIDATE-a084c769.trx, 14 573 403 байти, SHA-256
d70876d2ee843ba288887243ef374ef48f7b79b8a91c48a6104c0f9a96263c0b.
[Аудит образу](../evidence/WR1200JS-OPTIONAL1485-INDEPENDENT-IMAGE.json).

Перед погодженням звірити модель і ревізію плати, поточну конфігурацію,
можливість локального доступу й придатний образ для відновлення. Перелік
нижче містить приклади з попереднього образу. Мережеві адреси, служби та
очікування CAKE слід звірити з фактичною конфігурацією і профілем образу.

Після окремо погодженого прошивання спочатку підтвердити доступ по LAN і
роботу Main та Guest. Для подальших окремо погоджених змін перевірити:

1. ON, OFF і повторний ON IoT через Hybrid Modern. Усі три переходи мають
   завершитись, поки активні клієнти Main і Guest зберігають зв'язок.
2. Клієнт IoT одержує адресу DHCP, користується DNS і виходить в інтернет.
   Перевірити блокування доступу з IoT до Main, Guest і керування роутером.
3. Розрізнити підтвердження запису в RAM та у flash. Після погодженого
   перезавантаження звірити збережені поля і фактичний стан IoT.
4. Зупинити приймання при втраті доступу, помилці ядра, порушенні ізоляції
   або невизначеному результаті переходу. Записати стан і час збою.

## Передумови поточного приймання

- Контрольний SHA-256 відповідає обраному TRX і профілю. Для локального Standard використати локальні звіти TRX і ZIP.
- До початку підтвердити локальний доступ Ethernet, доступ до процедури відновлення та наявність перевіреного попереднього образу й приватного експорту налаштувань.
- При втраті LAN, циклі перезапуску, помилці ядра або невизначеному застосуванні зупинити тест. За можливості зберегти діагностику приватно. Повернення образу або відновлення налаштувань потребує окремого дозволу.

## Історичний протокол попереднього образу

Нижче наведено приклад із попереднього образу. Адреси, активні служби й очікування CAKE належать тому прикладу.

### Передумови історичного протоколу

1. Є зелений CI-образ і його SHA256 (наприклад, build #533:
   `f096e4f5b30d836d2cd57c2242ffb7cfacdef8cf6182206494ef623be71d0d4d`).
2. Є приватний бекап EEPROM/Config:
   `router-backups/2026-10-22/` (Factory `mtd2`, Config `mtd1`).
3. Є експорт поточних налаштувань через WebUI (файл зберігати приватно).
4. Є доступ по SSH і через тунель; відомо, як підняти тунель, якщо він
   відпаде.
5. Підтверджено, що новий образ не змінює пароль/ключі доступу.

### Після прошивки — read-only перевірки (у цьому порядку)

| # | Перевірка | Команда / місце | Критерій |
| --- | --- | --- | --- |
| 1 | Пристрій піднявся | `uptime`, `nvram get firmver` | uptime зростає, версія очікувана |
| 2 | SSH живий | повторний вхід | вхід без помилок |
| 3 | LAN | `ip -4 addr show br0` | 192.168.20.1/24 |
| 4 | Тунель | `wg show wg1` | interface є, handshake < 3 хв |
| 5 | WebUI через LAN | `curl --noproxy '*' -s -o /dev/null -w '%{http_code}' http://192.168.20.1/` | 401 (сторінка жива, потрібен логін) |
| 6 | WebUI через тунель | те саме на 192.168.30.1 | 401 |
| 7 | DNS | `nslookup openwrt.org 127.0.0.1` | відповідь з адресами |
| 8 | Інтернет | `ping -c 2 1.1.1.1` | 0% втрат |
| 9 | VPN-профілі | `grep -c wr_vpn_profile_rows /www/vpncli.asp` | ≥1 |
| 10 | Band Steering: демон | `pidof wr-band-steering` | PID є |
| 11 | Band Steering: стан | `wr-band-steering-ctl status` | не `Control endpoint unavailable` |
| 12 | Band Steering: діагностика | `grep -E 'band-steering (loop fault|poll failure)' /tmp/syslog.log` | рядків немає (якщо є — зафіксувати) |
| 13 | Шум Band Steering | `grep -c -E 'BndStrg|Reaped' /tmp/syslog.log` | без періодичного спаму |
| 14 | CAKE | `ls /lib/modules/4.4.198 | grep -c cake` | 0 |
| 15 | Сервіси | `pidof httpd dropbear dnsmasq stubby` | усі мають PID |
| 16 | Помилки ядра | `dmesg`, пошук oops/panic/call trace | 0 збігів |
| 17 | Пам'ять | `free` | вільно > 20 МБ після 10 хв |
| 18 | Налаштування | `/www/Advanced_SettingBackup_Content.asp` доступна; `mtd_storage.sh` є | є |

### Критерії приймання

- Усі пункти 1–8 виконані (доступ не втрачено).
- Пункт 10–11: демон живий, endpoint доступний.
- Немає reboot-loop і немає `oops/panic/call trace`.
- Будь-який невдалий пункт фіксується як дефект; успішний CI не підміняє
  runtime-результат.

### Якщо щось пішло не так

1. Не робити повторних перезавантажень «на удачу».
2. Зберегти `/tmp/syslog.log` (приватно) і `dmesg` для розбору.
3. Відновити налаштування з приватного експорту; EEPROM/Config не чіпати без
   окремого рішення.
4. Повернутися до попереднього образу лише за окремим дозволом.

## Router-side follow-up over RouterHome on #1615

PASS: one router snapshot at epoch 1796489779 reported WG1 handshake
age 56 s and WG2 handshake age 78 s. WG2 was enabled, listening on UDP
51821 with one peer. Windows used RouterHome for this SSH session and
Gist was locally disconnected. WG2 restart continuity remains NOT RUN.

FAIL: ra2 remains down with the configured record present and runtime
flags unset. No readable IoT mailbox result was found. The snapshot
does not identify the activation failure stage.

## Concurrent VPN handshakes after Gist connection

PASS on Windows: wg.exe reported peer handshake ages in one snapshot:
RouterHome (WG1) 95 s and Gist (WG2) 122 s. This measures negotiation for
both tunnels. WG2 management and WAN/DNS traffic remain unverified.
WG1 SSH continuity during WG2 restart remains NOT RUN.

## WG2 readback after power restoration on #1615

Read-only SSH returned wg2_enable=0 and interface=absent. The boot failure
filter returned no entries. WG1 had a handshake 38 seconds old. Concurrent
handshakes, WG2 forwarding, and WG1 continuity during WG2 restart remain
NOT RUN. The readback does not identify when or why wg2_enable became 0.

## Read-only аудит служб на тестовому образі IoT/WG2

Збирати знімки погодженим SSH-helper до і після тесту. Для DNS
запустити `dns-service-ownership`, для VPN — `vpn-runtime` і
`vpn-routing-policy`, для порядку запуску Wi-Fi — `wifi2-start-log`.
Звіряти результати з точним номером прошивки та uptime.

- DNS. Звірити процес і власника TCP/UDP 53, локальні порти Stubby та DoH,
  `no-resolv`, `server=` і обидва `servers-file`. Окремо підтвердити
  відповідь на DNS-запит із клієнта. Сам факт наявності процесу недостатній.
- VPN. Для WG1 і WG2 окремо звірити маршрут на клієнті, джерело SSH,
  свіжість handshake, правила INPUT/FORWARD і відповідь WebUI. Повторити
  після погодженого перезавантаження для збереженої політики доступу.
- Wi-Fi. Зіставити порядок запуску rc, готовність ra0/rai0, появу демона
  Band Steering і стан IoT за журналом. Підтвердити liveness демона без
  переходів клієнтів, а самі переходи перевірити окремо.
- Watchdog. Використати `hardware-watchdog` для читання sysfs і переліку
  відкритих дескрипторів процесів. Вузол `watchdog0` без читабельного
  стану або підтвердженого обслуговування не доводить активність таймера.
  Не відкривати `/dev/watchdog*` під час аудиту.

### Classic WebUI visibility for IoT clients and ra2

- Network Map must show associated IoT clients under a separate IoT/2.4 GHz
  group, identified by their ra2 association. Show MAC and DHCP IP, with the
  hostname when available. A missing hostname must not hide a client. A
  retained DHCP lease alone must not mark a client as connected.
- Interface Status must show ra2 separately from 2.4 GHz Main and Guest.
  Show its actual operational state, SSID, br-iot membership and associated
  stations. When inactive, show its observed inactive state.
- Acceptance on WR1200JS: connect a client to ra2, confirm the same IPv4
  address as the br-iot DHCP lease on both pages, then disconnect it and
  verify that the retained lease does not appear as a live association.
  Preserve the network separation and existing Main/Guest visibility.
- Baseline #1657: the observed DHCP lease was 192.168.40.133 with no
  hostname. The user reported it missing from Network Map and provided
  a 2.4 GHz Interface Status screenshot with only the Main stations list.

### Classic IoT profile deletion and fresh setup

Provide an explicit Delete IoT profile action with confirmation. If ra2 is
active, complete the existing checked OFF operation before removing the
desired profile. If OFF requires recovery, retain the saved record and
report the failing operation. Once OFF is confirmed, remove the desired
profile in RAM through rc ownership, verify absence, and reload an empty
form with new-password entry enabled. Use the existing explicit flash-save
policy for persistence. Acceptance covers active and inactive deletion,
failed OFF preservation, creation with a new SSID/PSK and DHCP settings,
controlled activation, and a client joining with the new profile.

### WG2 WebUI rule ordering after reboot

The next WR1200JS IoT candidate must retain the working WG2 WebUI
exception after the complete IoT INPUT prefix, both in quarantine and
in the active policy. Cover the existing saved post-firewall hook that
inserts the exception at INPUT 1 on the owner's router. A RAM-only hook
edit is a test workaround and must not be required after reboot.
Preserve the existing peer, destination, interface and port scope,
and the exact IoT firewall verification. Handle the saved legacy rule
without overwriting unrelated user hooks or writing flash implicitly.

Acceptance: after reboot and an ordinary firewall reload, verify the
IPv4 INPUT order in both IoT states, successful automatic activation
with a saved enabled profile, WG2 WebUI and SSH from the authorized
peer, and continued denial of IoT access to router administration.

### Interpreting the #1658 IoT OFF trace

For one authorized OFF using the saved profile, capture the request ID,
all matching `IoT OFF` transitions and the final mailbox result in the
same boot. CLOSE 1 is submitted, 2 is reference retired, 3 is uncertain,
4/5 are release pending/uncertain, and 6 is owner released. Separately,
OFF 2 is CLOSE, 3 is isolation, 4 is services and 11 is completion.
After a transition to OFF 3 with CLOSE 6, the next step still requires a
fresh matching CLOSED receipt before reapplying quarantine. A trace
stopping there alone does not distinguish receipt refusal from quarantine
failure. A port DOWN event alone proves neither receipt nor release.

Acceptance requires APPLIED, ra2 DOWN and detached, no br-iot, cleared
runtime gates and released service lock. Verify Main/Guest, Band Steering,
and management access through both available VPN paths. Preserve the
trace before restarting if recovery remains required.

### Classic Network Map visibility for VPN peers

Show active server peers in the existing client list using the current
row layout, colors, typography and label style. In the existing network
and IP fields, show WireGuard (wg2) or AmneziaWG (wg1) and the peer's
tunnel IP address. In the existing MAC cell for a VPN peer, show the
observed endpoint IP without its port when available. Leave that cell
empty when the endpoint is unavailable. Do not add a separate VPN section,
menu item, column,
badge or handshake timestamp. Use recent handshake data internally to
determine visibility. A saved peer alone must not appear as connected.

Acceptance: with one remote client on each server, match the network
label and IP address to the corresponding Connected Clients view.
Verify that stale peers age out and existing LAN, Wi-Fi and IoT client
rows retain their layout and behavior.

### Перед наступним прошиванням WR1200JS — рішення від 2026-12-09

Виправити та перевірити наведені пункти в одному кандидаті до наступного
прошивання роутера. #1658 є діагностичною збіркою з частиною змін.
Щоб не вимагати повторних прошивань, до встановлення звірити точну
ревізію, результати тестів, TRX, маніфест і вміст ROMFS. Фізичне
приймання виконати після окремо погодженого встановлення.

- ra2: штатний запуск, вимкнення, повторне ввімкнення та відновлення.
  Знайти і виправити причину зависання OFF/CLOSE. Підтвердити APPLIED,
  від'єднання ra2, відсутність br-iot, очищення прапорців і звільнення
  блокування. Зберегти MCU ACK protection, перевірки власника і безпечну
  зупинку. Журнал OFF має пов'язувати фази CLOSE з ID запиту.
- Профіль IoT: збереження нового SSID, пароля і параметрів DHCP після
  завершеного відкату. Реалізувати явне видалення з підтвердженням,
  безпечне OFF перед очищенням, порожню форму і створення нового профілю.
  При незавершеному OFF профіль зберігається. Зберегти «Застосувати» без
  ліміту заповнення і окремий явний запис у флеш.
- Firewall: після перезавантаження й повторної перебудови дозвіл
  WebUI через WG2 лишається після повного блоку IoT в карантині та
  активному режимі. Старий збережений скрипт не має вимагати ручної
  RAM-правки. Зберегти доступ WG2 і перевірку ізоляції.
- Classic: показати ra2 у «Статусі інтерфейсів» з фактичним станом,
  SSID, br-iot і клієнтами. Для IoT, WireGuard і AmneziaWG на «Карті
  мережі» використовувати наявний список, назву мережі й IP клієнта,
  чинні кольори, написи та оформлення. Без додаткових груп, колонок
  чи позначок. Оренда DHCP або збережений пір самі по собі не доводять
  активного підключення. Цей пункт уточнює попередні вимоги до карти.
- VPN: звірити чотири окремі сторінки WG1/WG2 (сервери й клієнти),
  назви та зміст полів, політики доступу, статус підключень, QR і .conf.
  Перевірити повторний експорт, імпорт, одночасне підключення, WebUI/SSH
  з WG2 і збереження профілів після перезавантаження. Включити посібник
  налаштування ra2, серверів WG1/WG2 та їхніх клієнтів.
- Фізичне приймання: перевірити автозапуск ra2 без ручної правки, DHCP,
  DNS, інтернет і блокування доступу IoT до LAN, VPN та керування.
  Підтвердити роботу Main/Guest і Band Steering разом з IoT, зокрема
  відновлення ra2 після контрольованого перезапуску або сканування.

### Застосування нового пароля IoT одним натисканням

Форма Classic завантажує профіль автоматично. «Застосувати» приймає
новий пароль активної ra2 без ручного OFF або повторного читання
профілю. Внутрішня перевірка ревізії та підтвердження драйвера
залишаються обов'язковими. Підтвердження успіху означає, що новий
пароль фактично застосовано. «Записати» залишається окремою дією.

Приймання: після одного «Застосувати» новий пароль приймається,
старий відхиляється, клієнт отримує DHCP і зберігає ізоляцію.
Перевірити Main, Guest, Band Steering та WG1/WG2 під час переходу.
Видалення профілю перевіряється окремо.

Перевірка вихідного коду. Classic після `stored_in_ram` перечитує бажаний
профіль. Драйвер окремо звіряє завантажений SSID і PMK для точного
інтерфейсу третьої BSS у режимі WPA2/AES
(`tools/iot/precreated-loaded-config.h`). Тому підтвердження запису в RAM
ще не означає, що радіо використовує новий пароль.

Для зміни лише пароля активної ra2 потрібна операція в межах тієї самої
BSS із захистом від одночасних OPEN, CLOSE та обробки ключів. Обробник
MediaTek `Set_AP_WPAPSK_Proc` оновлює PMK і WPAKeyString, але містить
трасування вхідного пароля. Шлях ra2 має підтвердити застосований ключ
без передачі пароля в журнал і завершити старі сеанси лише в цій BSS.
Перевірити відмову драйвера та втрату підтвердження, включно з тим,
що WebUI не показує успіх, доки стан ключа не підтверджено.

### WR1200JS IoT #1662

[GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/48574094919)
успішно зібрав діагностичний образ із ревізії
`b98a1bf07f8cba60f882968a3ebe1099acdacde2`. Завантажений TRX
`WR1200JS-IoT-CANDIDATE-b98a1bf0.trx` має 14 593 876 байтів.
SHA-256 `394e229c508fafcb3310f68aeddf29a4d67050d89e6b123278d9d5f1f10c76d0`
звірено з маніфестом артефакту та копією на робочому столі.

З єдиної файлової системи SquashFS цього TRX прочитано IoT ASP, штатну
функцію показу пароля в state.js і httpd. У них підтверджено кнопку показу
введеного пароля, статус станцій ra2 та CGI застосування IoT у RAM.

Фізичне приймання ще відкрите. Після окремо погодженого встановлення
потрібні запуск ra0 і ra2, асоціація клієнта IoT, DHCP та ізоляція,
контрольоване вимкнення ra2 з журналом CLOSE, перевірка Main/Guest,
Band Steering і доступу WG1/WG2, а також read-only аудит служб вище.
Зміну ключа активної ra2 одним натисканням перевіряти після реалізації.

### Band Steering ABI на f5680e4e49

[GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/48612172262)
успішно завершив перевірки `physical-stop`, знімка налаштувань радіо,
відновлення постійних ARP-записів LAN і транзакцій DHCP/DNS для IoT та LAN
на ревізії `f5680e4e499d3159563a9fa9c18f9abedfadb479`.
Фізичні перевірки образу #1662 залишаються відкритими.

### Знімок WR1200JS #1657 від 10 грудня

Через погоджений SSH-helper звірено SHA-256 rc, httpd, mt76x3_ap.ko і
classic-iot-config.js з TRX 5697440a. ra0 має carrier=1 і входить до br0,
ra2 має carrier=1 і входить до br-iot, ra1 DOWN. Band Steering увімкнено
в конфігурації, але процес відсутній після трьох виходів із кодом 1.

WG2 прийняв SSH із 192.168.31.2. Після додавання клієнтського маршруту
192.168.20.1/32 через WG2 підтверджено SSH і відповідь WebUI HTTP 401.
Handshake WG1 був близько 26 годин тому. dnsmasq слухає 53 на LAN та IoT
і пересилає запити до Stubby на 127.0.0.1:5453. Процес DoH відсутній.
Активність watchdog, видача нової оренди DHCP та ізоляція клієнта IoT
ще потребують підтвердження. Локальний журнал аудиту
`docs/runtime/WR1200JS-1657-WG2-AUDIT-2026-12-10.log`.

### Мінімізація записів у флеш

Для фінальних образів статуси служб, повторні запуски, DHCP-оренди,
журнали й діагностику тримати в RAM. Конфігурацію записувати лише за
явною командою збереження або за ввімкненою політикою автозбереження,
пропускаючи запис, коли вміст збігається зі збереженим. Перевірити
окремо шляхи NVRAM і Storage для WG1, WG2 та IoT, включно зі стартом,
перезапуском і відкатом. Зміни політики перевіряти за лічильниками
викликів запису в тестах і доступними read-only даними на пристрої.

На #1657 у коді знайдено nvram commit у wgs.sh, commit-checked і
mtd_storage.sh save у wg2-server.sh та окремий запис NVRAM у
native-flash-save.inc. Фактичну частоту записів ще не виміряно.

### Band Steering у WR1200JS #1666

[Діагностична збірка #1666](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/48816619643)
пройшла на `7455b3d844b4084ddbd86e27a44fc38998400b46`. Розмір TRX
14 594 528 байтів, SHA-256
`ce8b640b78aeec56c27233f2021c7052d2dfd1c2eed116801acb3b8187fe3763`.
Звірено з маніфестом і копією на робочому столі. У SquashFS перевірено
повідомлення rc про відкладення відновлення через паузу.

Фізичне приймання відкрите. Після окремо погодженого встановлення
звірити відбиток образу, запуск Main/Guest/IoT і стан демона.
У разі повторного збою в межах 60 секунд зберегти журнал,
перевірити відкладену спробу після паузи, новий PID, готовність
обох радіо, доступ WG1/WG2 і стан ra2. Вимкнення служби має
скасовувати відкладену спробу. Для зчитування використати
погоджений SSH-helper і перевірку band-steering-state.

### Автозапуск ra2 після перезавантаження #1657

Після примусового перезавантаження Band Steering запустився. Через WG2
підтверджено PID 868 для ra0 і rai0. Попередній фільтр процесів пропускав
назву wr-band-steering. На тому самому завантаженні запит IoT
9075d4544ba9922c33a8758053335884 відхилено після другого читання драйвера.
ra2 DOWN, br-iot відсутній. Перше читання пройшло, зміни профілю не почалися.

[Діагностична збірка #1667](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/48824003014)
додає окремі повідомлення про socket, ioctl, close та перевірку відповіді.
При повторі зберегти журнал того самого завантаження. EBUSY вказує на
відмову допуску до спостереження, EAGAIN також можливий при невдалому
підтвердженні стану, EUCLEAN означає утриманий контекст проби.
Сам код помилки треба зіставити зі станом драйвера в тому самому запуску.

#### Умови запису VPN у ревізії af3911863a

WG1 викликає nvram commit під час генерації відсутнього серверного
ключа, за ознакою nvram_modified під час підготовки конфігурації
та після створення клієнта. WG2 у режимі автозбереження викликає
commit-checked після успішного застосування. Якщо commit був
спробований і потрібен відкат, WG2 викликає його повторно для
відновлення попередніх налаштувань. Окремий шлях зміни конфігурації
WG2 викликає mtd_storage.sh save. Це виклики з коду, фактичні
цикли стирання на пристрої ще не підраховано.


## Classic IoT station display acceptance

After the authorized candidate boot, use a physical Wi-Fi client to join the
saved ra2 SSID and obtain a DHCP lease. Record the client's current MAC
(including any per-network private MAC) and its assigned IPv4 address.
In Interface Status, open Wireless (2.4 GHz) and refresh the page. Require
the same MAC and address in IoT Stations List, under the ra2 UP and br-iot
entries. Check the same client on the Network Map. A DHCP lease alone is
insufficient evidence that the client is currently associated.

Repeat after disconnecting the client. The live station list must remove its
row even if the DHCP lease still exists. During a separate run without an
IPv4 lease, an associated station may show its MAC with an IP placeholder.
Main/Guest clients must stay out of the IoT section. Record unavailable
driver data separately from a successful empty station list.

MIPS image contents confirmed on #1670. The host renderer fixture exercised
AP index 2 selection, IP and MAC-only rows, driver errors, and carrier/bridge
gates. Physical Classic rendering, DHCP and disconnect readback remain open.


## WR1200JS flash readback before reboot

For diagnostic build #1672, compare the uploaded file and the first
14,595,820 bytes read from the firmware partition against the independently
verified desktop artifact. A successful legacy mtd_write verify exit code
is insufficient because the inspected vendor source skips its verify body.
Use the explicit readback command, which prints only the partition hash:

```sh
mtd_write -l 14595820 dump firmware | sha256sum
```

Expected SHA-256 for #1672 (3cf1a113):
b2578bc9ea8c1941f1fd0ad8586187a94fc93f475d34099d722e4a9606076eee.

A matching readback verifies the flash bytes. Confirm the running revision
separately with the boot log, uptime, and fingerprints after the authorized
reboot. Separate any diagnostic read error from a confirmed hash mismatch.


## #1672 IoT password and stop acceptance

Physical boot on 3cf1a113 brought up ra2 with carrier and br-iot attached.
A later OFF request entered CLOSE_UNCERTAIN before isolation cleanup.
Band Steering exited with EBUSY at the same time and both services returned
after reboot. Treat concurrent failure as correlation until the driver reports
the failing operation. Preserve the radio/bridge and firewall checks.

Test a single password replacement in RAM with IoT active. Require an exact
mailbox result of stored_in_ram and a fresh profile readback. Record the route
used for WebUI access (direct LAN or WG2), the request ID and whether the active
BSS continued to serve the old profile. Do not equate profile persistence with
live credential replacement. On #1672 both observed WG2-side save requests
reached rc and were rejected. A direct-LAN comparison is still pending.
After separately authorized flash save and reboot, verify association with the
new password, DHCP, isolation, and row appearance/removal in Classic.
