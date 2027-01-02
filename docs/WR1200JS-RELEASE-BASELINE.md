# WR1200JS release baseline

## Чинне рішення власника — 2026-12-24

Попередні нижченаведені вказівки про GitHub firmware Release замінено:
нові ZIP створюють пакувальники під час ручного `Router firmware package
bundle` з `main`. Aggregate workflow видає тимчасовий Actions Artifact на три
дні й не створює GitHub Release, Package або нові firmware tags.

Того ж дня власник дозволив публікувати реліз WR1200JS вручну, коли відомих
дефектів не лишилося. Умови наведено в [AGENTS.md](../AGENTS.md#7-git-та-публікація).
Цей документ залишається baseline для складу профілів та перевірок образів.

## Історичне рішення власника — 2026-12-15; superseded 2026-12-24

Підготувати один GitHub Release WR1200JS Padavan Classic і один ZIP із трьома образами з однієї ревізії.

Базова ревізія релізу — `58c7f2185fd4fbff048bb9b2c6f82ca35510a88f` зі [збірки №1704](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50119886596). Усі три профілі збираються з однієї спільної релізної ревізії, підготовленої на цій базі.

| Профіль | Склад |
|---|---|
| Standard | Classic, Main і Guest, без ізольованої IoT та CAKE/SQM |
| SQM | Classic, Main і Guest, CAKE/SQM із заводським OFF, без IoT |
| IoT | Classic, Main, Guest та ізольована IoT 2,4 ГГц (ra2), без CAKE/SQM |

Спільний ZIP містить три TRX, маніфест SHA-256, звіти перевірки, посібник
роутера/служб та українську й англійську інструкції ra2. За рішенням
власника від 2026-12-18 для фізичного приймання IoT зараховуються перевірки
на №1704, описані у [звіті Дарії](iot/WR1200JS-IOT-RESTART-GAPS.md).
Для випуску на цій базі повторне прошивання й окреме фізичне приймання
релізного кандидата пропускаються. Під час аудиту образів слід звірити
збереження коду IoT та штатних служб №1704 і виділити зміни збірки,
пакування, документації та вилучення підтверджено зайвої діагностики.

У №1704 Apply застосовує зміни ON/OFF/SSID/пароля ra2 під час роботи.
Commit записує профіль у флеш. Для перевірки збереженого профілю дочекайтеся
підтвердження запису, повністю перезавантажте WR1200JS і звірте стан ra2.
До завершення завантаження не змінюйте ra0/ra1. У профілі IoT зміни
основної та гостьової мереж 2,4 ГГц і Band Steering набувають чинності
після перезавантаження.
[Інструкція українською](WR1200JS-RA2-USER-GUIDE-UK.md) ·
[English guide](WR1200JS-RA2-USER-GUIDE-EN.md).

На #1696 під час редагування SSID/пароля зафіксовано збій перезапуску
радіо. [Звіт про приймання #1696](runtime/WR1200JS-1696-RA2-ACCEPTANCE.md).

### Збереження функціональності в кожному оновленні

Для Standard, SQM та IoT окремо порівняти новий образ із відповідним
профілем попереднього опублікованого релізу. Для IoT додатково звіряти
підтверджену поведінку з №1704. Оновлення має зберігати всі наявні
користувацькі сценарії та додавати нові можливості там, де їх реалізовано.
Підтверджена регресія будь-якого профілю відкладає випуск до виправлення.

1. Звірити перелік усіх сторінок Classic, меню, вкладок, посилань, кнопок та
   повідомлень. Перевірити навігацію з меню й прямі посилання. Однакові дії
   мають узгоджені назви, вигляд і стани на всіх відповідних сторінках.
   Для мережевих індикаторів окремо перевірити, що спільна верхня панель
   та сторінка мережі однаково відображають увімкнену або вимкнену мережу.
2. Перевірити повний шлях штатних дій: завантаження налаштувань, застосування,
   збереження, відображення помилки та відновлення стану. Звіряти Classic
   із HTTPD, rc, NVRAM і фактичними модулями в ROMFS. Для IoT перевірити
   SSID, пароль і документований порядок збереження після перезавантаження.
3. Звірити всі служби за ефективним конфігом, ROMFS і каталогом служб.
   Перевірити запуск, зупинку, статус, параметри за замовчуванням і сумісність
   зі збереженими налаштуваннями для кожної служби. Враховувати відмінності
   між профілями, зокрема заводський OFF для SQM та Band Steering.
4. Записати докази перевірки для кожного профілю в релізний звіт. Перелік
   файлів і зелений результат компіляції підтверджують склад образу.
   Поведінку перевіряють через відповідні сценарії, а фізичне приймання
   фіксують окремо в межах наявних доказів.

### Аудит релізних образів після успішної збірки

Після успішної спільної збірки розпакувати всі три TRX однієї ревізії та
звірити ROMFS, модулі, бінарники і WebUI зі змінами, внесеними для діагностики
під час розробки. Перевірити тимчасові утиліти, діагностичні сторінки та
маршрути, додаткове журналювання й тестові режими, що потрапили в образ.
Скласти перелік усіх тимчасових діагностичних процедур, доданих під
час розробки. Звірити його з кожним TRX, включно з діагностикою,
вбудованою в ядро, модулі та штатні бінарники. Вилучити з усіх релізних
образів усі процедури, призначені лише для розробки. Для діагностики,
яку використовують штатні служби або сценарії відновлення, зафіксувати
конкретну залежність. Тести CI, звіти Дарії та матеріали приймання №1704
зберегти в репозиторії.

Після очищення повторно зібрати всі три профілі й перевірити вміст TRX,
контрольні суми й відповідність складу штатних служб та IoT базі №1704.

#### Результат першого аудиту

У [пакеті CI №32](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50304934400)
усі три TRX мали спільну ревізію `9b57c6865e` та коректні SHA-256.
У всіх трьох ROMFS знайдено `/usr/bin/wr1200js-diagnostics`.
Коміт `327cf1a86a` вилучає встановлення утиліти та додає перевірку її
відсутності. Результат повторної збірки перевіряється окремо.

У профілі IoT з №32 набір шляхів ROMFS, `httpd` і Classic JavaScript
відповідають еталонному образу №1704. Бінарники `rc` і MT7603 відрізняються.
У `rc` змінилися повідомлення про відмову підготовки профілю. Перевірки
готовності DNS і DHCP є частиною штатної активації IoT, їх слід зберегти.
У модулі №32 відсутні повідомлення MT7603 про два зчитування регістрів
під час CLOSE, які є в №1704. Параметр збірки модуля для перевіреного
перезавантаження мікропрограми відновлено в `327cf1a86a`. Підтвердження
поведінки модуля потребує перевірки артефакта нової ревізії.

Трасування PSM (`WR_IOT_PSM_DIAG`) збирається окремо для перевірок CI.
Пакування IoT використовує модуль із `ra2-no-host-module`. Маркер
`wr_ps event=` відсутній у модулях усіх трьох TRX №32 та еталона №1704.

#### Повторна перевірка пакета №33

[Збірка №33](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50324295440)
створила всі три TRX ревізії `327cf1a86ac1db2ae7ecb178fb8b433606419e24`.
Розмір і SHA-256 кожного файла звірено зі звітом та `SHA256SUMS`.
В усіх ROMFS відсутня `/usr/bin/wr1200js-diagnostics`. У модулі IoT
наявні повідомлення повторного зчитування CLOSE після ACK. Маркер
трасування PSM `wr_ps event=` відсутній. `httpd` і Classic JavaScript
побайтово збігаються з №1704. Для MT7603 звірено вміст секцій ELF
і глобальні визначені символи. Код, релокації робочих секцій і набір
символів ідентичні. У секціях, що завантажуються, відрізняються лише
ідентифікатор збірки та рядки дати й часу. Також відрізняються секції
налагоджувальних даних. Для `rc` відрізняються, зокрема, код і дані.
Відповідність служб та шляхів IoT у `rc` перевіряється окремо.
Локальні тести поточного коду підтвердили результати ON/OFF, захист від
повторних запитів, одноразовий запис у RAM та блокування повторного запуску
радіо після зупинки. Зовнішні виклики в цих тестах моделюються.

Оригінальний архів CI №33 має 40 786 244 байти та SHA-256
`3f5ef5be8c46840dafe7955e7f6a1652ca0a2f46cc8fa27a760388ca3c2d6ff1`.
Хеш збігається з метаданими GitHub. Перевірка цілісності ZIP пройшла.

Workflow та результати exact-SHA перевіряються окремо. Історичні baseline та
CI-докази нижче відображають свої дати й не визначають поточний scope.

## Архівний baseline станом на 2026-11-25

## Рішення власника від 2026-11-30 щодо IoT Wi-Fi

Відновлення IoT Wi-Fi (ra2) є першим пріоритетом розробки WR1200JS у межах чинного аудиту. Рішення від 2026-11-24 про призупинення розробки замінено. Standard зберігає Classic і Main/Guest без CAKE/SQM. Включення IoT у Standard потребує фізичного підтвердження стабільності на актуальній ревізії. SQM залишається окремим профілем із заводським OFF. Фізичні дії потребують окремого дозволу власника.

Owner decision, 2026-11-24, reaffirmed for the technical audit on 2026-11-25.
This file is the current release-policy source for WR1200JS. Older planning
notes remain in the repository as history and are superseded where they differ
from this baseline.

## Standard image

- Classic WebUI.
- Main and Guest Wi-Fi.
- Isolated IoT Wi-Fi and its `ra2` payload excluded.
- CAKE/SQM excluded.
- Existing production services retained according to the board's supported
  kernel, backend, configuration and image contents.
- Factory defaults do not enable experimental services or overwrite saved
  user selections.

The default Standard workflow input is `sqm_profile=excluded` and does not run
experimental candidate checks. `candidate_scope=iot` only selects an isolated
candidate compilation when `run_candidate_checks=true`; it does not add IoT to
the Standard image.

## Experimental candidates

Isolated IoT/MT7603 work and the optional SQM image remain development
candidates. The SQM candidate is selected explicitly with `sqm_profile=profile`
and keeps runtime `sqm_enable=0` by default. Neither candidate is part of the
Standard release image.

## Verified CI candidates

- [Standard #1543](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46121413500)
  and [SQM #1545](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46127361867)
  each produced matching TRX SHA-256 values across two successful attempts on
  d93e0ac8. The SQM image passed the factory-OFF check.
- [Service CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46131574569)
  passed on 4c95cef6. [Standard #1546](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46131780143)
  passed image verification on that revision. Its 13,065,507-byte TRX
  leaves 3,121,885 bytes in Firmware. The linked image and final-content
  reports confirm both CRCs, declared length, Classic-only, IoT and SQM
  exclusion, and the exact VPN service script from that revision.
- [SQM #1547](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46133859566)
  passed on the same 4c95cef6 revision. The 13,100,191-byte TRX leaves
  3,087,201 bytes in Firmware. TRX, ROMFS and CAKE reports agree on SHA-256
  `66b91cc43c458c486d3ec0b07e59c62625cdd1b3e64662fdda1999f435e24dec`.
  Classic-only, IoT exclusion and SQM factory OFF passed, and the VPN
  service digest matches Standard #1546. The reproducibility result from
  SQM #1545 applies to d93e0ac8.

See [historical project status](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/PROJECT_STATUS.md) for hashes and test scope.

The matching hashes on d93e0ac8 establish reproducibility for those CI inputs.
The two profiles on 4c95cef6 have one verified build each.
The workflow still installs runner packages and can fetch missing pinned
source archives. A full network-disabled build has yet to be verified.
One enabled dependency outside the five owned build archives is
`vlmcsd-svn1113.tar.gz`. When absent from the assembled SDK, the workflow
fetches it from Wind4's GitHub `svn1113` tag and verifies SHA-256
`62f55c48f5de1249c2348ab6b96dabbe7e38899230954b0c8774efb01d9c42cc`.
The verified local SDK archive recorded in `.internal/firmware/dependencies/sources.lock.json` already
contains `trunk/user/vlmcsd/vlmcsd-svn1113.tar.gz`. Its embedded archive
matches the expected digest, so this SDK supplies the package offline.

The current workflow also fetches two Git trees directly: the Padavan
SDK at `c25283e915a2a00a763774dd255b14aff997285e` and the nilabsent
donor at `d2c5846299949c57a4e867284069900b561dd2a4`. The donor uses a sparse
partial checkout. An offline build needs the blobs for all selected donor
paths as well as the pinned commit. The compiler cache and the five local
package archives do not supply these source trees.
The eight donor paths selected by the workflow contain 172 Git blobs
totaling 64,129,460 bytes at the pinned revision. This inventory used
individual directory queries and complete subtrees. The historical
nilabsent reference ZIP has a different revision and lacks most of these
paths. The selected donor files are available locally in
`.scratch/nilabsent-d2c58462-wr1200js-donor.tar` (64,266,240 bytes,
SHA-256 `105c3eaf95742e21e04ea5320175f0f2d3e71b549268167b9635e9b61ec8c5a2`).
All 172 members were verified against the
[donor manifest](../sources/wr1200js-nilabsent-donor.lock.json) after writing
the archive. In a temporary SDK extracted from the pinned base, all five
donor consumer scripts passed with networking disabled:
`add-amneziawg.py`, `prepare-openssl35.py`, `prepare-quic.py`,
`add-logo-ddns-selectors.py`, and `integrate-dnsmasq-regex.py`.
After applying the integration scripts to the pinned SDK, the resulting
`download_test` and `extract_test` targets passed without networking
for OpenSSL 3.5, curl with QUIC selected, nghttp2, nghttp3, ngtcp2, and
dnsmasq 2.93. No patch reject files were produced. The original donor
curl recipe also passed with each explicit `SSL_VER` value (1.1 and 3.5).
These checks verify source preparation through extraction and patching.
The production workflow still fetches the donor over Git, and the
complete offline build has not been run.

The local source compiler archive and its producer report match
`.internal/firmware/dependencies/manifests/owned-ssp-toolchain.json`. Firmware builds now require the
stack-protection toolchain from
[toolchain-source-ssp-v2](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2).
The relocated GCC 10.5.0 toolchain passed the MIPS32r2 O32 C/C++ link and QEMU
probes with uClibc 1.0.48 and Linux 4.4.198 headers. The local probe report is
`.scratch/toolchain-audit-4381588/verification/verification.json`.
The runner still provisions host packages through APT. Offline qualification
needs a preprovisioned runner or a verified package bundle and a full run
with networking disabled.

The audited Ubuntu 24.04 amd64 WSL environment had 39 of the 41 packages
explicitly listed by the runner installer. APT simulation with repository
sources disabled and downloads disallowed resolved the remaining requirements
using these three local packages in `.scratch/wr1200js-noble-host-debs/`:

| Package | Version | SHA-256 |
| --- | --- | --- |
| libgcrypt20-dev | 1.10.3-2ubuntu0.2 | `06cecc29957bdf1a2731dc74e12c64af7d8ef67798c9225aeb211f3d5b9f7f7c` |
| libgpg-error-dev | 1.47-3build2.1 | `54e6a40671bd698e260be85765429fe42111b2aac3357c89ee3e1d78a5379b7b` |
| libncurses-dev | 6.4+20240113-1ubuntu2.2 | `2c32ce182e90e6636ddb037ba2810cace9e1f076b13fac89034277d8ba943c38` |

The simulation planned three additions and no upgrades or removals. This
package set supplements the audited WSL installation. A clean runner requires
its own dependency inventory.

Two enabled SDK recipes need additional source archives. The local copies
in `.scratch/wr1200js-nested-sources/` passed decompression checks and
match the checksums published in the corresponding Buildroot package updates:

| Archive | SHA-256 | Checksum record |
| --- | --- | --- |
| `dropbear-2024.85.tar.bz2` | `86b036c433a69d89ce51ebae335d65c47738ccf90d13e5eb0fea832e556da502` | [Dropbear](https://lists.busybox.net/pipermail/buildroot/2024-May/752445.html) |
| `tcpdump-4.99.4.tar.gz` | `0232231bb2f29d6bf2426e70a08a7e0c63a0d59a9b44863b7f5e2357a6e49fea` | [tcpdump](https://lists.buildroot.org/pipermail/buildroot/2023-May/352498.html) |

To seed the five nested archives along with the five bundled dependencies, run
the following from the repository root with an assembled SDK tree:

```bash
python3 -B tools/prepare-owned-build-dependencies.py "$sdk" "$cache" \
  --wr1200js-nested-bundle .scratch/wr1200js-nested-sources
```

The script verifies the [nested archive manifest](../.internal/firmware/dependencies/manifests/wr1200js-nested-source-archives.json)
before using the staged archives. With an empty cache, local preparation
verified all ten archives. The original `download_test` targets for
Dropbear, tcpdump, dosfstools, Inadyn, and MiniUPnPd passed with `wget`
unavailable in PATH. The manifest records checksums for all five nested
archives.
The ten archive preparations and all five `download_test` targets also
passed under `unshare --user --map-root-user --net`. The five SDK
`extract_test` targets passed in the same network isolation with
`TAR_OPTIONS=--no-same-owner` and produced no patch reject files. Without
that setting, GNU tar attempted to restore the dosfstools archive's
UID/GID 1000, which were unmapped in the temporary user namespace.
Upstream signatures and a full network-disabled build remain unverified.

For an offline qualification run, use the preparation order in
`build-padavan-4.4-wr1200js.yml`. Its build entry point is
`make WR1200JS TOOLCHAIN=mipsel-linux-uclibc CONFIG_CCACHE=y` in the
prepared SDK, with `SOURCE_DATE_EPOCH` set by the workflow. The repository's
historical `pre-build.sh` is a different entry point and clones the
Hadzhioglu tree for USB/IP; running it against the local archives does
not reproduce the current Standard lane.
Both archives contain a top-level `LICENSE`. The Dropbear license SHA-256
is `a99ce657d790b761c132ee7e0de18edb437ae6361e536d991c6a12f36e770445`,
matching the Buildroot license record. The tcpdump BSD license SHA-256 is
`8a54594d257e14a5260ac770f1633516cb51e3fc28c40136ce2697014eda7afd`.
The pinned SDK already contains `trunk/libs/libpcap/libpcap-1.10.4.tar.gz`.
Its top-level `LICENSE` has the same SHA-256 as the tcpdump notice, so the
two source archives carry identical license text. The control TRX #1528
contains `lib/libpcap.so.1.10.4`, whose ELF SONAME matches tcpdump's
`libpcap.so.1` dependency. Running the extracted `tcpdump --version`
with the image libraries in MIPS QEMU reported tcpdump 4.99.4 and
libpcap 1.10.4 and exited 0. The package component list names both
components and points to their shared license text. Packet capture and
attribution across the full dependency set remain open.
The control TRX #1528 (`a8e25769`) contains the Dropbear and tcpdump
binaries. Its SquashFS listing has no separate license path named for
either component. The local WR1200JS packaging change stages both notices
beside the TRX, requested configuration and setup guide.
[`stage-firmware-download.py`](../tools/stage-firmware-download.py) checks
both SHA-256 digests before creating the output directory. Local staging
with #1528 passed, and a modified tcpdump notice was rejected before
package creation. The reusable workflow also checks the assembled SDK
recipe versions and notice digests before including the notices in the
primary artifact. The combined download inherits them when it copies the
primary artifact. For historical builds, the workflow loads notices from
the dispatch revision. The staging commands passed locally with both
notice layouts. A local ZIP round trip preserved both notice hashes.
Verify the notices in both GitHub Actions download artifacts before
qualifying a release package.

| Donor path at the pinned revision | Git tree SHA |
| --- | --- |
| `trunk/linux-3.4.x/net/amneziawg` | `b21a61370c52a0dabb5037e648dd77d75ebe386a` |
| `trunk/libs/libssl/3.5` | `746dc45e67137fc72716df52e807507d882810ed` |
| `trunk/libs/libcurl` | `629a44d60f42a7896b99ca4aea23f6facbbc6b4a` |
| `trunk/libs/libnghttp2` | `1025aaf350e2e169c566268322df04c6df25cbc8` |
| `trunk/libs/libnghttp3` | `03cac861f472a3fecdb90f1ba8d93d9b108aa316` |
| `trunk/libs/libngtcp2` | `7f3f480606c3458c4f3f4319b953ff754a9c988d` |
| `trunk/user/www/logo` | `1f03d65459787a69794b0260a1bca6f162803730` |
| `trunk/user/dnsmasq` | `e86d5afd3e21079cd4f8d0889854436981def891` |
See [.internal/firmware/dependencies/sources.lock.json](../.internal/firmware/dependencies/sources.lock.json) for source pins and
the recorded self-contained build status.

### Build evidence for 363346cc

[Standard #1560](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46265965409)
and [SQM #1561](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46266517245)
passed with compilation inside a network namespace after dependency staging.
A local Standard build at eb89aa66 with the ipt2socks recipe correction also
passed offline compilation and TRX/ZIP verification. CI runner setup can still
require network access. Audit branch commit b85cb86f changes AGENTS.md and this
policy only. The firmware evidence above identifies 363346cc.

## Acceptance evidence

For each candidate, bind the build and artifact to the exact source commit,
toolchain and effective configuration. Inspect the final TRX size and SHA-256,
ROMFS feature inventory and the release gates. CI success and image inspection
do not establish physical router operation.

Physical acceptance applies to the selected Standard TRX without CAKE/SQM.
Record ACCEPTED only after the agreed tests pass on that exact image. SQM with
factory default OFF retains its CI evidence and a physical status of NOT RUN.
Do not mark the Standard image READY FOR RELEASE
while required IPv6 routing/cleanup, current-HEAD CI, image composition or
critical security findings remain unresolved.
