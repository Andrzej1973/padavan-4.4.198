# Potential Firmware Recipients

## Active port development — TP-Link TL-WR840N v4

Start with retail v4, 8 MiB SPI NOR and stock TP-Link U-Boot. The retail image
recipe uses HWID `0x08400004` and extra revision `0x4`; the inspected dump has a
TP-Link v3 header at `0x20000`. [OpenWrt image recipe](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/image/mt76x8.mk) · [KB-6160 dump record](https://remont-aud.net/dump/planshety_i_ehl_knigi/tp_link/tp_link_wr840n_v4_shassi_main_board_kb_6160/466-1-0-52607)

The Archer C20 v4 reduced service set is the starting point for the
[Standard (-Os)](../.internal/firmware/boards/profiles/reference/tl-wr840n-v4.config)
and [Performance (-O2)](../.internal/firmware/boards/profiles/reference/tl-wr840n-v4-performance.config)
candidates. Both retain Classic HTTP WebUI, Dropbear SSH, Zapret2, IPSet, Lua and
curl with TLS for list updates. The board recipe and final images must exclude
USB, 5 GHz and Band Steering. Use `0x760000` (7,733,248 bytes) as the provisional
Padavan image budget. Confirm the layout and compare both finished images and
service inventories in Actions before admission. These are reference presets.

Development starts with the stock-loader path on Linux 4.4.302. Use the
[hardware contract and evidence](TL-WR840N-V4-PORT.md) to verify the OEM
Wi-Fi source, physical port mapping, factory data preservation and recovery
before admitting an installable image to Builder. Keep the replacement
loader path separate and build its own `uboot.bin` from pinned sources.

## Завершений етап: початкові дев’ять портів — 2026-12-29

Початковий перелік дев’яти моделей — ASUS RT-AC1200GU, Xiaomi Mi Router 3G v2,
TOTOLINK A3004NS, Xiaomi Mi Router 3G (R3G), Lenovo Newifi D1, Lenovo Newifi D2,
Xiaomi Mi Router 3 (SPI), Xiaomi Mi Router 3 (NAND) і Lenovo Newifi Mini — більше
не є чергою незавершених Builder-портів. Усі ці моделі присутні в canonical
board registry та доступні в Builder. Поточний перелік 16 build-enabled моделей
і розмежування CI/device acceptance наведені в
[архітектурі профілів плат](BOARD-PROFILE-ARCHITECTURE.md) та
[стані проєкту](PROJECT-STATUS.md).

Цей список збережено як історію початкового етапу. Він не означає, що кожну
плату перевірено на фізичному обладнанні або що всі завантажувачі приймають
зібрані образи.

### Two installation image variants

| Bootloader variant | Image contract | Status |
| --- | --- | --- |
| Factory TP-Link U-Boot v4 | TP-Link v3 header and TFTP recovery wrapper for the confirmed stock layout. | First implementation target. |
| Linaro's Padavan U-Boot for TL-WR840N v4 | Dedicated Padavan TRX for the corrected board-specific U-Boot, with its own image offsets and flash boundaries. | Second implementation target; recover and verify the corrected loader and its matching format first. |

Standard (-Os) and Performance (-O2) are optimization presets with identical
services. They are independent of the two bootloader variants. Verify size and
image format for every built combination and label outputs by bootloader and
profile. The firmware package must never overwrite the bootloader as part of a
normal update.

The owner-provided February 2018 correspondence confirms the corrected port
assignments in AP mode and a WDS connection on the historical Linaro
combination. Before enabling the new TRX build, establish the corrected loader's
provenance and checksum, confirm protected flash ranges and TRX offsets, and
validate the WAN/LAN map and recovery path.

## TP-Link Archer C20 V4

**Builder-enabled:** `archer-c20-v4`, product `TL_C20-V4`, profiles Standard and
Performance, shared recipient recipe, and TP-Link v3 `.bin` plus `tp_recovery.bin`
packaging. The previous image/ZIP verification is recorded in
[run #52599537655](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52599537655).
This board is no longer in the pending-recipient queue. Physical boot/runtime
acceptance remains pending; images are only for the stock TP-Link v4 bootloader.
The separate 16 MiB modified-flash reference is not an admitted hardware variant.
See the [port notes](ARCHER-C20-V4-PORT.md).
## vipshmily/padavan-4.4 porting queue

The owner deferred the technical audit of the 41 additional profiles to the
final stage of Builder modernization. Complete the active-board migration,
Build Engine validation and repository audit before starting this queue.

The [upstream board tree](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e/trunk/configs/boards)
contains 46 source profile directories in the preserved donor inventory. Five of
those upstream profiles are already represented by donor references in Builder;
the other 41 remain research candidates. These are counts of upstream profile
directories, not counts of Builder models: the canonical Builder registry now has
17 enabled IDs, including ports sourced from SDK and other reviewed overlays.
Several donor profiles may describe hardware variants that need separate identity
and flash-layout validation.

Use the saved profiles as reference evidence. Before enabling a build, confirm the
SoC, flash layout and image limit, bootloader, radio calibration, GPIO, USB and
wired port map. Select the compatible Linux 4.4.302 recipe and validate each
applicable profile with the existing image checks and ZIP packager.

| Upstream profile | Status |
| --- | --- |
| [B70](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/B70) | Queued for hardware and recipe audit |
| [BELL-A040WQ](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/BELL-A040WQ) | Queued for hardware and recipe audit |
| [C-Life-XG1](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/C-Life-XG1) | Queued for hardware and recipe audit |
| [CR660x](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/CR660x) | Queued for hardware and recipe audit |
| [DIR-878](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/DIR-878) | Queued for hardware and recipe audit |
| [DIR-882](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/DIR-882) | Queued for hardware and recipe audit |
| [EA7500](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/EA7500) | Queued for hardware and recipe audit |
| [G-AX1800](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/G-AX1800) | Queued for hardware and recipe audit |
| [GHL](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/GHL) | Queued for hardware and recipe audit |
| [HAR-20S2U1](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/HAR-20S2U1) | Queued for hardware and recipe audit |
| [JCG-836PRO](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/JCG-836PRO) | Queued for hardware and recipe audit |
| [JCG-AC860M](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/JCG-AC860M) | Queued for hardware and recipe audit |
| [JCG-Q11Pro](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/JCG-Q11Pro) | Queued for hardware and recipe audit |
| [JCG-Q20](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/JCG-Q20) | Queued for hardware and recipe audit |
| [JCG-Q20-PB](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/JCG-Q20-PB) | Queued for hardware and recipe audit |
| [JCG-Y2](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/JCG-Y2) | Queued for hardware and recipe audit |
| [K2P](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/K2P) | Queued for hardware and recipe audit |
| [K2P-USB](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/K2P-USB) | Queued for hardware and recipe audit |
| [MI-4](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MI-4) | Builder catalog: `mi-4` |
| [MI-R3G](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MI-R3G) | Builder catalog: `mi-r3g` |
| [MI-R3P](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MI-R3P) | Queued for hardware and recipe audit |
| [MI-R3P-PB](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MI-R3P-PB) | Queued for hardware and recipe audit |
| [MI-R3P-SPI](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MI-R3P-SPI) | Queued for hardware and recipe audit |
| [MI-R4A](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MI-R4A) | Queued for hardware and recipe audit |
| [MR2600](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MR2600) | Queued for hardware and recipe audit |
| [MSG1500](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MSG1500) | Queued for hardware and recipe audit |
| [MSG1500-Z](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/MSG1500-Z) | Queued for hardware and recipe audit |
| [NETGEAR-BZV](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/NETGEAR-BZV) | Queued for hardware and recipe audit |
| [NEWIFI](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/NEWIFI) | Builder catalog: `newifi` |
| [NEWIFI3](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/NEWIFI3) | Builder catalog: `newifi3` |
| [QM-B1](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/QM-B1) | Queued for hardware and recipe audit |
| [R2100](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/R2100) | Queued for hardware and recipe audit |
| [R6800](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/R6800) | Queued for hardware and recipe audit |
| [R7450](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/R7450) | Queued for hardware and recipe audit |
| [RE-CP-02](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/RE-CP-02) | Queued for hardware and recipe audit |
| [RE-SP-01B](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/RE-SP-01B) | Queued for hardware and recipe audit |
| [RM2100](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/RM2100) | Queued for hardware and recipe audit |
| [RT-AC85P](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/RT-AC85P) | Queued for hardware and recipe audit |
| [SIM-AX1800T](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/SIM-AX1800T) | Queued for hardware and recipe audit |
| [TX1801](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/TX1801) | Queued for hardware and recipe audit |
| [WE410443-TC](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/WE410443-TC) | Queued for hardware and recipe audit |
| [WIA3300-10](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/WIA3300-10) | Queued for hardware and recipe audit |
| [WR1200JS](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/WR1200JS) | Builder catalog: `wr1200js` |
| [XY-C1](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/XY-C1) | Queued for hardware and recipe audit |
| [ZTE-E8820S](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/ZTE-E8820S) | Queued for hardware and recipe audit |
| [ZTE-E8820V2](../.internal/firmware/reference/boards/vipshmily-padavan-4.4/trunk/configs/boards/ZTE-E8820V2) | Queued for hardware and recipe audit |

## ASUS RT-N56U

| Ревізія | Донорський профіль | SoC | Flash | USB | Статус |
| --- | --- | --- | ---: | ---: | --- |
| A1 | [RT-N56U](../.internal/firmware/reference/boards/asus-rt-n56u/boards/ASUS/RT-N56U) | RT3883 | 8 MiB паралельна NOR | 2 | [Порт](RT-N56U-A1-PORT.md) зібрано й перевірено в CI; на обладнанні не тестовано |
| B1 | [RT-N56UB1](../.internal/firmware/reference/boards/asus-rt-n56u/boards/ASUS/RT-N56UB1) | MT7621 | 16 MiB SPI | 2 | Вихідний профіль Linux 3.4 |

[Маніфест SHA-256](../.internal/firmware/reference/boards/asus-rt-n56u/SOURCE.json) фіксує
ревізію Nilabsent, конфіги збірки, параметри плат, ядра й розділів.
Для B1 перший кандидат на перенесення — рецепт WR1200JS. Потрібно звірити
DTS, GPIO, карту портів, калібрування обох радіо, USB і формат TRX.
Для A1 [порт готовий](RT-N56U-A1-PORT.md): один профіль Standard зі скороченим
складом, бо повний у розділ 7 929 856 байт
[не вміщується](RT-N56U-A1-ASSESSMENT.md).
Перед додаванням у матрицю збірки кожну ревізію слід перевірити окремо.
[Джерело Nilabsent](https://github.com/nilabsent/padavan-ng/tree/3e257a833ea437a3decf8bc1f39eeea44bde21e8/trunk/configs/boards/ASUS)

## Початкова ревізія документації

**Стан: початкову ревізію завершено; ASUS RT-AC1200GU — перша модель активної черги.** Знімок джерел — `818c683496`, уточнення — `7b4cfdc46f`. Записи в черзі демонструють наявність довідкового профілю в Git, а не готовність або фізичну перевірку порту. SNR-CPE-ME1 не входить до дев’яти моделей цієї черги; за окремим рішенням власника він залишається в матриці ручного bundle та потрапляє до ZIP за тими самими build/image gates без додаткового ліцензійного gate.

- Вхідні точки — [README](../README.md), [стан проєкту](PROJECT-STATUS.md), [каталог активних збірок](../.internal/firmware/boards/boards.json), [архітектура профілів](BOARD-PROFILE-ARCHITECTURE.md) і [система збірки](BUILD-SYSTEM.md). У поточному каталозі ручний bundle охоплює WR1200JS, Mi Mini, SNR-CPE-ME1 та сім плат MT7621 на рецепті WR1200JS. Наявність запису означає, що плату включено до build matrix, але не доводить повного паритету служб або роботи на обладнанні. Інші кандидати додаються до matrix після незалежного рецепта й потрібних image gates.
- Джерела для звірки — [довідкові профілі та їхнє походження](../.internal/firmware/reference/boards/PADAVAN-NG-SOURCES.md), `.internal/firmware/dependencies/sources.lock.json`, `.internal/firmware/boards/profiles/`, [накладки](../.internal/firmware/overlay/padavan-4.4) і [сценарії CI](../.github/workflows). Для кожної моделі потрібна звірка board.h, board.mk, kernel config, DTS, розділів і пакувальника з точними ревізіями джерел.
- Історичні записи в `docs/evidence/`, `docs/runtime/`, `docs/iot/`, `docs/history/` та `docs/donor-audits/` зберігаються як датовані докази. Старі статуси зі звітів не переносяться в актуальну документацію без повторної звірки.
- Перші розбіжності — статус R4 ще описував злиття PR як майбутній крок, а опис ручної збірки не пояснював, що її обмеження WR1200JS не стосується спільного пакета. Виправлення внесено в [стан проєкту](PROJECT-STATUS.md) і [систему збірки](BUILD-SYSTEM.md).

### Результати звірки

- Перевірено чинні [архітектуру профілів](BOARD-PROFILE-ARCHITECTURE.md), [профілі збірки](../.internal/firmware/boards/profiles/README.md), [карту репозиторію](REPOSITORY-STRUCTURE.md) і [обсяг випуску](PROJECT-DELIVERY-SCOPE.md). Виправлено твердження про вимкнені Mi Mini й R4, обов’язковий IoT для всіх плат і незавершене приймання ra2 WR1200JS.
- Для [матриці міграції](PORT-LINUX-4.4.198-CONFIG-MATRIX.md) і [аудиту залежностей Mi Mini](MI-MINI-DEPENDENCY-REVIEW.md) додано посилання на чинні правила. Первинні висновки та зафіксовані версії залишено в цих звітах.
- [Інвентар донорів](../.internal/firmware/reference/boards/PADAVAN-NG-SOURCES.md) тепер веде до цієї черги. Донорські ревізії Linux 3.4 залишаються вхідними даними для перевірки, а не підтвердженням сумісності з Linux 4.4.198.

### Межі апаратних джерел та образів

Пошук у Git охопив інструкції збірки, toolchain, DTS/GPIO, флеш і калібрування, формати образів, журнали CI, звіти про пристрої та індексовані Markdown-записи. Поточні точки перевірки — [WR1200JS TRX](../.internal/firmware/overlay/padavan-4.4/scripts/verify-wr1200js-image.py), [образи плат-реципієнтів](../tools/verify-rt-ac1200gu-image.py), [Mi Mini OS1](MI-MINI-FIRMWARE-IMAGE-ANALYSIS.md) та [опис Breed](../.internal/firmware/bootloaders/breed/README.md). Назва розширення `.trx` не означає спільного формату або одного способу встановлення для різних плат. Рецепти й тести чинних плат залишаються модельними.

Для дев’яти моделей і додаткової U-Boot-альтернативи R3G v2 звірено з [маніфестом донорського знімка](../.internal/firmware/reference/boards/nilabsent-padavan-ng/SOURCE.json) SHA-256 усіх 40 файлів `board.h`, `board.mk`, конфігів ядра та покажчиків розділів. Покажчики ведуть до п’яти різних шаблонів, чиї SHA-256 також збігаються:

- `pt_ralink_16m.config` — ASUS RT-AC1200GU, Xiaomi 3G v2 у звичайній гілці донора, A3004NS, MI-3 SPI і Newifi-Mini.
- `pt_xiaomi_16m_spi_orig.config` — окрема U-Boot-альтернатива 3G v2.
- `pt_ralink_32m.config` — Newifi D1 і D2. Донорські GPIO і кількість USB-портів відрізняються.
- `pt_xiaomi_128m.config` і `pt_xiaomi_128m_smalluboot.config` — відповідно R3G і MI-3 без SPI-модифікації.

Це звірка походження файлів, вибору шаблонів і меж документації. Апаратну ревізію, канали встановлення, місткість флешу, адресу та збереження калібрування потрібно позначити як підтверджені або неперевірені до прийняття програмного пакета.

### Підготовчі джерела для ASUS RT-AC1200GU

[Дані ASUS](https://www.asus.com/networking-iot-servers/wifi-routers/asus-wifi-routers/rt-ac1200gu/techspec/) описують роздрібну модель. Донор Nilabsent має окремий `RT-AC1200GU` профіль Linux 3.4 з MT7603E/MT7612E. [OpenWrt](https://firmware-selector.openwrt.org/?id=asus_rt-ac57u-v1) зіставляє модель з RT-AC57U **v1**. Її [DTS v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_asus_rt-ac57u-v1.dts) підтверджує за джерелом MT7621, SPI NOR, розміщення Factory за `0x40000` та дві області EEPROM у Factory `0x0` і `0x8000`. У донорі збігаються номери GPIO Reset/WPS і початок Firmware `0x50000`.

Критична різниця для порту — OpenWrt описує Firmware довжиною `0xfb0000`, а Padavan-донор обмежує його `0xf70000` і залишає останні `0x40000` під Storage. Кандидат дотримується донорської межі. Програмна перевірка може підтвердити ідентичність і розмір файла та відсутність виходу за обрану межу, але не може встановити, яку розмітку й контракт приймання використовує штатний завантажувач конкретної ревізії. ZIP можна передати лише з позначкою **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**; інструкції встановлення та сумісність зі штатним завантажувачем залишаються непідтвердженими.

## Єдиний стандарт портування

- Для плат класу **WR1200JS** готувати три образи Classic з однієї ревізії: Standard, SQM із CAKE із заводським OFF та IoT з ізольованою ra2. Перевіряти паритет усіх служб WR1200JS, які підтримує цільова плата. Апаратні обмеження та будь-які відхилення підтверджувати й записувати для конкретної моделі.
- Для плат класу **Xiaomi Mi Mini** спочатку перевіряти можливість перенесення того самого набору профілів і служб за зразком WR1200JS. Коли цей підхід технічно не підходить, використовувати перевірену реалізацію Mi Mini для відповідної функції та фіксувати причину й фактичний склад образу.
- Для Band Steering діє той самий пріоритет: спочатку WR1200JS, за несумісності — Mi Mini. Функцію включати після перевірок обох радіодрайверів, ABI, служби та Classic WebUI.
- Після перевірки всіх належних профілів, служб та SHA-256 злити PR у `main`, а тоді вручну запустити `Router firmware package bundle`. ZIP доступний у тимчасовому Actions Artifact; Release, Packages і теги не створюються. ASUS RT-AC1200GU завершив трипрофільні image gates і пакування у run #51606102163; окремий ASUS ZIP з SHA-256 зафіксовано нижче. Спільний Artifact run #43 не сформувався через помилки інших плат.

## Черга на базі WR1200JS

**Стан на 24 грудня 2026 року:** усі шість моделей і Xiaomi Mi Router 4 збираються за рецептом WR1200JS. Run [№51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) успішно зібрав Standard, SQM та IoT для кожної. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md). Записи про run #51606102163 нижче історичні. Обладнання не тестовано.

1. **ASUS RT-AC1200GU** — `ASUS/RT-AC1200GU`. У run [#51606102163](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163) Standard, SQM, IoT і пакувальник пройшли. В усіх профілях пройшли gates Band Steering, USB/IP, WAN reassignment, 5 ГГц 802.11v та версій спільних служб. ZIP `ASUS-RT-AC1200GU-Classic-e069f029-untested.zip`, SHA-256 `46bdb64571cd851bad71175459f8ba1cabf37283d199796164406da54c4fa223`; усі 39 контрольних записів збіглися. [Стан порту](RT-AC1200GU-PORT.md). Hardware/runtime і приймання stock-завантажувачем не тестувалися.
2. **Xiaomi Mi Router 3G v2** — `XIAOMI/MI-R3Gv2`. У run [#51606102163](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163) Standard, SQM, IoT і пакувальник пройшли. ZIP `Xiaomi-Mi-Router-3G-v2-Classic-build2-untested.zip`, SHA-256 `793b6462a01c3e7cdf26325a3f0809549d8f6bbc97a6269c2cdc1744da289cfc`; усі 36 контрольних записів збіглися. Обрано Xiaomi U-Boot SPI layout `0x180000`, але сумісність із фізичним stock loader не перевірена. USB-порт відсутній за донорським профілем, тому USB/IP і USB-друк є єдиним підтвердженим апаратним винятком. [Стан порту](MI-R3GV2-PORT.md).
3. **TOTOLINK A3004NS** — `TOTOLINK/A3004NS`. [Стан порту](A3004NS-PORT.md).
4. **Xiaomi Mi Router 3G (R3G)** — `XIAOMI/MI-R3G`. Варіанти v2 і SPI зареєстровані в донорі окремо. [Стан порту](MI-R3G-PORT.md).
5. **Lenovo Newifi D1** — `NEWIFI/NEWIFI-D1`. [Стан порту](NEWIFI-D1-PORT.md).
6. **Lenovo Newifi D2** — `NEWIFI/NEWIFI-D2`. [Стан порту](NEWIFI-D2-PORT.md).

## Черга на базі Xiaomi Mi Mini (R1CM)

7. **Xiaomi Mi Router 3 (MI-3 SPI)** — `XIAOMI/MI-3_SPI`. [Стан порту](MI-3-SPI-PORT.md).
8. **Xiaomi Mi Router 3 (MI-3)** — `XIAOMI/MI-3`. [Стан порту](MI-3-PORT.md).
9. **Lenovo Newifi-Mini** — `NEWIFI/NEWIFI-MINI`. [Стан порту](NEWIFI-MINI-PORT.md).

Шляхи в списках відносні до [інвентарю плат Nilabsent](../.internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards). Альтернативні джерела звіряти з [описом донорів](../.internal/firmware/reference/boards/PADAVAN-NG-SOURCES.md).

## Перевірка й пакування кожної моделі

Для кожного реципієнта використовувати один рецепт із підтримкою `workflow_call` у CI порту та в Router firmware bundle. В обох режимах використовувати `ccache` для ядра, модулів і користувацьких компонентів. Ключі кешу залежать від плати, SDK, тулчейна та профілю. Зберігати статистику в артефактах CI й повторно використовувати вже скомпільовані об’єкти навіть після збою пізнішого етапу.

Підтвердити точну модель і ревізію плати. Задокументувати SoC, пам’ять, тип і розмір флешу, радіочипи, Ethernet, GPIO, світлодіоди, кнопки, USB, формат завантаження та розділи, зокрема Factory і калібрування. Звірити їх зі створеним профілем, ефективним конфігом і готовим образом. Зафіксувати розміри та перевірені межі запису.

До переходу на наступну модель підтвердити компіляцію ядра й драйверів, перевірити ідентичність моделі, формат, цілісність та розмір образу, зберегти SHA-256, Git SHA і CI run. Оновити статус у каталозі та документації. Окремо вказати неперевірені фізичні властивості. Якщо невідомі межі образу роблять програмну перевірку неоднозначною, залишити модель у роботі й описати блокер.

Після перевірок порту оформити PR і злити його в `main`. До злиття додати модель, її незалежний рецепт і шляхи залежностей у [`.internal/firmware/boards/boards.json`](../.internal/firmware/boards/boards.json), а також підключити рецепт до [Router firmware bundle](../.github/workflows/router-firmware-bundle.yml) за схемою WR1200JS, Mi Mini та R4. У `main` спільний workflow має збирати модель, коли змінені її вхідні файли, і повторно використовувати перевірений ZIP, коли вони не змінені.

Після злиття моделі в `main` вручну запустити спільний bundle та перевірити успішні gates, ZIP моделі, manifest і SHA-256. Зберегти посилання на Actions run та зафіксувати результат; Artifact доступний три дні. Це є програмним пакуванням, а не публікацією firmware Release. Після виконання всіх критеріїв перейти до наступної моделі.

Кожен ZIP без фізичного приймання має містити позначку **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**. Компіляція й аудит образу підтверджують склад артефакту. Завантаження й робота на обладнанні залишаються неперевіреними. Фізичні операції не входять до цього етапу.
