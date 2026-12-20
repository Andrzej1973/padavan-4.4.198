# WR1200JS device readiness and first Linux 4.4 validation

## Рішення щодо фізичного приймання

Власник визначив Standard без CAKE/SQM єдиним профілем для фізичного приймання. SQM #1558 із заводським OFF має докази CI, статус фізичних перевірок — NOT RUN. Фізичне приймання SQM #1558 не заплановано. CAKE на фізичному пристрої не перевірявся.

## Встановлений Standard #1566

`df64e7f9`, TRX 13 066 023 байти, SHA-256 `1a9f956b9ef35b1deda4bc900a77983b0eac4a3e8bc6c9614f48bb5f9b083351`. Хеш байтів розділу firmware збігається з TRX. Хеш конфігурації ядра на пристрої також збігається зі звітом CI. [CI #1566](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46301768928)

Через RouterHome підтверджено handshake AmneziaWG, DNS і HTTPS по IPv4 та відповідь HTTP 401 від обох сторінок керування VPN без входу. DHCP слухає UDP 67, у файлі оренд два записи. Видачу нової оренди з клієнта LAN ще не перевірено. Stubby успішно перезапустився після оновлення, Band Steering повідомив active. Статус повного фізичного приймання — відкритий. [План і результати](status/WR1200JS-RUNTIME-ACCEPTANCE-PLAN.md)

У #1566 CI підтвердив наявність обробників резервного копіювання й відновлення NVRAM та /etc/storage і збереження перевірки безпечного входу у WebUI. Звіт SSH підтверджує включення можливості й елементів спостереження. Повний цикл резервного копіювання та відновлення на пристрої ще не перевірено.

## SQM #1567 — перевірка образу в CI

На тому самому коміті `df64e7f9` [CI #1567](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46342553850) перевірив TRX `WR1200JS_4.4.198.9-1567_df64e7f9.trx`, 13100939 байтів, SHA-256 `bed4092e3f2831437ee3c8290cfb88aaf71f7d87b6b6337e083ffc98ea2bc42a`. Звіт CAKE підтвердив заводський OFF і ручне керування. CI зберіг звіти.

За маніфестами ROMFS профіль SQM додає 23 файли й не вилучає файлів Standard. Змінено чотири спільні файли: libshared.so, modules.dep, rc і httpd. Перевірені параметри захисту ядра, VPN policy routing і HNAT збігаються. Фізичні перевірки SQM — NOT RUN і не заплановані.

## Попередні кандидати аудиту

- Standard #1562 на `19d3de0f`: `WR1200JS_4.4.198.9-1562_19d3de0f.trx`, 13065967 байтів, SHA-256 `89624a73f0fc2c4988d2e74e2dfd94518080a9841b1677f0fdfc4a8e5b04a27b`. Звіти TRX, ROMFS і ZIP збіглися. Фізичне приймання — NOT RUN. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46269702406)
- Standard #1560 на `363346cc9177ff44e582ac3768b47659ffe8d771`: `WR1200JS_4.4.198.9-1560_363346cc.trx`, 13064855 байтів, SHA-256 `d376a9cc581ac63b61f1fd5684f8e5393bcddf716d71d38a6a7d2d623cc5eb77`. CI зберіг лише звіти. Фізичне приймання — NOT RUN. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46265965409)
- Standard `30459122`: `WR1200JS_4.4.198.9-1559_30459122.trx`, SHA-256 `b8a2ebeca164ba6b13c69a66a97986ea97fd5a8ed4fef033a9afe8a05cd67d8a`. CI зберіг звіти перевірки. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46259312436)
- SQM #1561 на `363346cc`: `WR1200JS_4.4.198.9-1561_363346cc.trx`, 13099587 байтів, SHA-256 `c7f13eada1ae29e2249cc5c93edc68a6f68488e398f639336c66dbcdaf15edac`. CI підтвердив заводський OFF. Фізичне приймання не заплановано. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46266517245)
- SQM `9a997856`: `WR1200JS_4.4.198.9-1558_9a997856.trx`, SHA-256 `e94f03260d5ed6b98ec81914ad41aa900e5bf8ece3cdb17fd7fb604693e742ec`. CI зберіг звіти перевірки. [GitHub Actions](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46245382286)
- Локальний Standard `eb89aa66` із виправленням рецепта ipt2socks: `WR1200JS_4.4.198.9-1_eb89aa66.trx`, SHA-256 `17084612056a7bafec91ecc1f895b865aee4b7e0881d079dee6df2651363b00f`. TRX і тестовий ZIP є в робочому середовищі. [Історичний опис збірки](https://github.com/Andrzej1973/padavan-4.4.198/blob/323fdce07e76ef2d5654e13d5f2a84504df5f6c2/README-WR1200JS-OFFLINE.md).

Фізичне приймання попередніх кандидатів, перелічених вище, — **NOT RUN**. Протокол потрібен для вибраного TRX Standard за [планом приймання](status/WR1200JS-RUNTIME-ACCEPTANCE-PLAN.md). Записи нижче описують попередні перевірки.

Доступний локальний TRX на eb89aa66 придатний лише для приймання цієї ревізії. Для фізичного приймання виправлень VPN з 363346cc потрібен фактичний TRX Standard з цими змінами та звіт саме його збірки. На момент CI #1562 на 19d3de0f були доступні звіти збірки. Пізніше локально зібрано TRX 19d3de0f, а наступний Standard #1566 із цими правками встановлено та звірено за SHA-256. Відомості про точні образи наведено в плані приймання. У ROMFS #1560 та #1562 збігаються всі шляхи звичайних файлів і SHA-256 дев’яти VPN-файлів. Це підтверджує збереження цих компонентів після зміни ядра.

## Оцінка готовності аудиту

**NOT READY FOR RELEASE.** Фізичне приймання Standard залишається відкритим. Для SQM #1558 фізичне приймання не заплановано.

- **Build і CI.** Standard і SQM пройшли компіляцію з ізольованою мережею та перевірки TRX, ROMFS і ZIP. На локальному Standard перевірено також збережений ZIP. Новіший Standard у CI містить виправлений напис 802.11k для 5 ГГц.
- **VPN і DNS.** Тести очищення та відкату IPv4/IPv6 пройшли на хості, сценарії менеджера та служби пройшли під MIPS QEMU. Локальний тест DNS підтвердив зміну сервера без перезапуску dnsmasq із тестовими адаптерами NVRAM і доставки сигналу. Потрібна перевірка реального трафіку й маршрутів на роутері.
- **WebUI і Wi-Fi.** Перевірено склад Classic і відповідність маршрутів. Поведінка клієнтів, KVR, Band Steering і застосування збережених налаштувань потребують фізичного приймання.
- **Безпека та обладнання.** Фізичну ізоляцію Guest і доступність служб із LAN, Guest та WAN ще не підтверджено. CONFIG_DEVMEM залишено ввімкненим за рішенням власника. Метадані вузла на пристрої залишаються неперевіреними.
- **Документація та відтворюваність.** README описує входи локальної збірки, а план приймання визначає протокол для вибраного TRX Standard. Повторний Standard #1559 дав той самий SHA-256 TRX. Збіг між різними профілями й ревізіями не оцінюється цим тестом.

### Межі перевірки ядра

Ефективні конфігурації ядра Standard #1560 і SQM #1561 на 363346cc збігаються за всіма 11 параметрами з розділу kernel_security_config. Обидва звіти підтвердили CONFIG_DEVMEM=y, CONFIG_DEVKMEM=n, звичайний захист стека та вимкнені SECCOMP і підписування модулів. Для встановленого Standard #1566 збіг повної конфігурації ядра підтверджено за SHA-256. /dev/mem має права 0660 і власника root:root. У #1566 SECCOMP, підпис модулів і обмеження dmesg вимкнені. Звичайний захист стека і SYN cookies увімкнені. Вплив додаткового посилення на сумісність потребує окремої перевірки.

Локальний TRX має вбудовану конфігурацію з типовим захистом стека, вимкненими SECCOMP і підписами модулів та модульним USB/IP Core, VHCI і Host. Сумісність змін політики модулів і системних викликів потребує окремої збірки та перевірки служб. Локальний SDK закріплено на c25283e. Його Git-архів має скорочену історію, тому повнота перенесених виправлень безпеки залишається непідтвердженою.

У коміті `19d3de0f` додано backport `RT_TABLE_COMPAT` для заголовка правил Netlink. Повний номер лишається в `FRA_TABLE`. Компіляція об’єкта й граничні тести на MIPS пройшли. [Збірка Standard](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46269702406) пройшла перевірки образу. Фізичний сценарій окремо внесено до плану приймання.

Попередження `gro_cells_receive` про відсутній return існувало до backport. MACsec читає результат цієї функції, але в ефективній конфігурації перевіреного локального Standard MACsec вимкнено. Виправлення цього API потребує узгодження з усіма викликами vendor-драйверів.

Updated 2026-10-18. A successful build does not establish a working device port.

## Current evidence and authorization

Physical follow-up, 2026-10-18: read-only SSH confirms Stubby is enabled in strict mode, listening on `127.0.0.1:5453`, with established TCP sessions to configured DoT resolvers on port 853; dnsmasq selects the local Stubby listener and a local DNS query answered. The external DNS-check screenshot reports different resolver addresses and does not by itself show the router's DoT path is failing. See [DoT runtime check](runtime/WR1200JS-2026-10-18-DOT-CHECK.md). DoH is disabled (`doh_enable=0` in the later sample). Earlier 2026-10-13/14 Stubby-disabled observations are superseded for Stubby state by this check. Exact installed CI artifact identity and full DNS-path acceptance are not established.

Later read-only snapshot, 2026-10-18 18:19 device time: ZRAM is active with 30,912 kB swap; `hw_nat_mode=2` and `hw_nat` are present with the kernel reporting requested WAN↔LAN offload; Band Steering daemon/control returned `active` and both radio interfaces were up. These observations do not prove measured packet acceleration or client roaming. See [acceleration and steering snapshot](runtime/WR1200JS-2026-10-18-ACCELERATION-STEERING-SNAPSHOT.md). This later ZRAM observation supersedes the older inactive-swap report for the current sample only.

The latest independently downloaded and hashed artifact is test build 354,
`WR1200JS_4.4.198.9-354_d690a6a8.trx`, SHA256
`a72671cb8e1387092c7eb2d3ecbe9919c3c9604889d4000308e1a09a4d3cde48`. See
[build 354 evidence](evidence/WR1200JS-BUILD354.md). It is not installed on the
live router. Build 266 and earlier candidate records remain historical evidence.

[Read-only follow-up on 2026-10-14](runtime/WR1200JS-2026-10-14-FOLLOWUP.md) confirmed restored SSH, uptime above three days and an ordinary local DNS answer. ZRAM remains requested but inactive, and the installed client endpoint still returns `source_unavailable`. Installed artifact identity is unresolved. These observations do not validate the newer CI images.

The user deferred installation and requested continued code work. Read-only SSH checks are authorized; flashing, rebooting and enabling disabled DNS services are not authorized by that instruction. Preserve the AmneziaWG tunnel. SSH subsequently succeeded after the owner restored access. The older live image still reports no active swap and intentionally disabled Stubby/DoH; its client HTTP endpoint returns `source_unavailable`. Current standalone MIPS collectors ran successfully against the live sources: 19 networkmap records, a valid empty 58-entry radio-0 table and a valid 64-entry radio-1 table with three clients. See [client collection evidence](CLIENT-OBSERVATION-STATUS.md) and [diagnostic scope](CLIENT-DIAGNOSTICS.md). These probes do not replace testing the newly built HTTP handler or firmware.

VPN handshake/interface observation, DNS process-state refresh and ZRAM swap-state refresh now have source/native/image evidence. They still require physical browser and router verification. Process presence does not establish DNS/TLS health; a handshake does not establish routing. Keep the full hardware/configuration/features checklist below open, including reboot persistence and sustained traffic stability. CAKE/SQM is selected for inclusion with factory runtime OFF; its new target image and device acceptance remain pending.

## Historical candidate identity — 2026-10-03

The completed reference run [37135784110](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/37135784110) produced:
- `WR1200JS_4.4.198.9-100.trx`, 13,301,885 bytes.
- SHA-256 `2c81c722eda04d2b041d5ab630b6e31328b586ad955d02637781de6dcc953aff`.
- Combined archive artifact 11279750208, `padavan-4.4.198-router-downloads`.

See [build evidence](evidence/WR1200JS-BUILD-37135784110.md). These hashes refer to that exact run, not later images sharing its filename. Later commits change initial Privoxy editor rendering and add the FN1 Device Tree node. Runs 37139023256 and 37139282570 were still in progress when this document was prepared; their images must be checked separately.

## Historical access constraints — 2026-10-03

At that observation the router ran the user's working Padavan 3.4 firmware. Access was through an AmneziaWG tunnel; Breed was installed, but physical access and a recovery operator were unavailable. This is historical context, not a current access assessment. Before an authorized installation, establish the actual recovery route and preserve firmware, settings and tunnel configuration privately.

## Read-only baseline report

Use [tools/collect-wr1200js-readiness.sh](../tools/collect-wr1200js-readiness.sh) through the established SSH connection and redirect stdout to a file on the computer. The script only reads runtime state. It does not export NVRAM, dump VPN keys, write GPIOs, mount debugfs, restart services or reboot.

The collector also records requested wan_src_phy, VLAN/STB mode and the
read-only `switch 67` effective physical socket on WR1200JS. An older image
may reject that command; treat this as unavailable, never as original WAN.
Only ZeroTier's enable flag, process IDs and cache timestamp/size are collected;
identity files, membership text and tokens are not read. These observations do
not prove overlay authorization or connectivity. Keep the complete collection
private: other sections contain addresses, interfaces and kernel logs.

It collects the kernel version, partitions, RAM, routes/interface counters, wireless interfaces, loaded modules, CPU/interrupt/slab state, service process IDs, Device Tree identity/button properties, existing LED brightness/triggers and existing GPIO debug ownership. Missing Device Tree nodes on the old 3.4 firmware are expected and do not establish a hardware fault. Raw GPIO cells are shown as big-endian bytes, not guessed GPIO numbers.

Review reports before sharing: IP/MAC addresses and kernel logs may contain private information. A historical streamed execution returned exit 127. A subsequent execution from `/tmp/wrdiag-87a3ae3/readiness.sh`, copied into RAM over SCP and run explicitly with `sh`, reached `End of collection`, printed `collector_exit=0` and returned SSH exit 0. The private output is `C:\Users\ANDRZEJ\Documents\Codex\2026-09-29\private-router-check\readiness-20261014.txt`. The cause of the earlier exit 127 is not established. The collector intentionally continues past individual unavailable optional sources; exit 0 establishes script completion, not success of every observed subsystem.

Diagnostic follow-up, 2026-10-13: the collector now uses the router-supported `type` check, includes `/proc/swaps`, reads only the three requested enable switches `stubby_enable`, `doh_enable` and `zram_enable`, and identifies active global custom DNS lines for localhost ports 5453/65053 without printing domain lists or annotations. [CI 38439347604](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/38439347604) passed shell syntax and execution of the actual AWK filter for comments, exact ports and unrelated directives. This does not prove clean execution of the complete script under the installed router shell. Earlier connection timeouts are superseded by successful direct reads; they must not be treated as evidence of a router reboot or Internet failure.

## Hardware checks after installation with recovery available

1. Record exact TRX checksum, effective firmware/kernel configs and build commit.
2. Confirm Linux 4.4.198, WebUI/SSH, WAN IPoE, LAN and retained settings.
3. Confirm AmneziaWG restores access, routes and DNS using the existing profile.
4. Verify both radio bands and calibrated MAC addresses. Save boot logs and logs/counters after sustained Wi-Fi traffic. Compilation does not prove the kthread/HWNAT problem resolved.
5. Verify wired routing/NAT and the actual selected acceleration mode separately from Wi-Fi. Confirm retained configuration, DHCP/DNS, backup/restore controls and management access under traffic; do not infer driver support from a visible switch.
6. Confirm reset/WPS/FN1 detection and configured actions with an operator present. Do not test reset or destructive button actions remotely.
7. Confirm power/USB indicators and settings; inspect GPIO6 separately.
8. Verify WPAD PAC handling, Stubby and optional Privoxy editor/save/start/stop behavior. The Privoxy first-enable fix requires an actual browser and LAN-client check.
9. Perform reboot persistence and load/latency checks only with a reachable recovery route.
10. Verify the new client page using actual HTTP responses: initial/manual/automatic refresh, accurate band membership, stale/unavailable behavior, EN/UK/RU labels, local export and shared Wi-Fi changes from both band pages. Standalone collector success and synthetic DOM tests do not complete this item.
11. Verify actual ZRAM activation in `/proc/swaps`, DNS process indicators and functional DNS/TLS separately, and VPN interface/handshake indicators separately from real routing. Do not activate disabled services during read-only diagnostics. Schedule start/stop and reboot checks in the authorized maintenance window.

## GPIO source findings

The pinned 4.4 source discovers button capabilities through `/sys/firmware/devicetree/base/gpio-keys-polled`, not the old board.h GPIO defines. Its gpio-button-hotplug driver maps `KEY_FN_1` to `BUTTON=fn1`, consumed by rc/gpio_btn.c. Commit 684c2f03245968b0d3fe956751f2a5ee14f5d472 adds the previously missing GPIO18 FN1 node; physical polarity and functionality remain unverified.

Power GPIO7 and USB GPIO8 have labels `power` and `usb`, matching the shared LED control names. GPIO6 has label `blue:internet`, absent from that shared lookup. It has not been renamed or assigned new behavior without evidence about its intended function.
