# SNR-CPE-ME1 — аудит порту Linux 4.4.302

**Kernel baseline:** the canonical Builder registry selects Linux 4.4.302 for this board. Historical CI links below may point to the former `padavan-4.4.198` repository name; preserve them as evidence for those exact historical runs, not as the current build location.

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

## Поточний стан — 24 грудня 2026 року

Плату збирає [рецепт WR1200JS](../.github/workflows/build-padavan-4.4-wr1200js.yml) через
[реєстр плат](../.internal/firmware/boards/boards.json), як і сім інших плат MT7621. Нові версії служб
WR1200JS потрапляють до неї без ручного перенесення.

Run [№51646961856](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51646961856) на
`974dcd91025948f2b765ee788a06351ded31595d` зібрав і перевірив три профілі. Розділ прошивки —
16 187 392 байти.

| Профіль | Розмір, байт | Частка розділу | SHA-256 TRX |
|---|---:|---:|---|
| Standard | 13 101 918 | 80.9% | `68addf2d13fae9d1c6bf0eeab0fcc8012ca9f1a52bdfab1fd11faf8270dc99e2` |
| SQM | 13 133 378 | 81.1% | `58d7a2dcc6bc12182be379945710fa4f23d8ecda8884f9dafae2b850a192b403` |
| IoT | 13 427 368 | 82.9% | `288743da2f5c4aacf32cf4bfa3a022be9bef96bc949b75325d3e8c90f9c42fd5` |

Ефективне ядро не має втрат проти профілю WR1200JS. Перевірки 802.11k/v/r на 2,4 ГГц,
802.11v на 5 ГГц, Band Steering, USB/IP та версій служб пройшли в кожному профілі.

### Виправлено під час переходу

- **MAC 5 ГГц.** Драйвер MT7610E збирався без `RT_READ_MAC_FROM_MTD`, тому не читав свою
  адресу з Factory. Ця помилка була і в попередніх образах SNR.
- **Кількість клієнтів 5 ГГц.** Без `RT_MAX_CLIENTS` драйвер обмежувався 32 клієнтами.
  Тепер 64, як на WR1200JS.
- **Живлення USB.** Порт живиться через GPIO 17. Ядро 3.4 вмикало його з `rc`, а SDK 4.4
  цього не робить. Тепер живлення вмикає регулятор у device tree.
- **802.11r на 5 ГГц.** MT7610E не має FT, тому рядок `wl_HT_80211R` прибрано зі сторінки.

### Чим плата відрізняється від WR1200JS

- MT7610E не підтримує 802.11k і 802.11r та не має порогів RSSI.
- Роз'єми WAN і LAN1–4 відповідають PHY 4, 3, 2, 1, 0.

На роутері треба перевірити завантаження, обидва радіо, живлення USB, роз'єми WAN і LAN та
перемикання клієнтів між діапазонами.

## Історія порту

Нижче — записи попередніх етапів. Вони описують стан на свої дати.

Робоча гілка `codex/snr-me1-port` від `c81a09c720`. Порт розпочато
після публікації трьох профілів ASUS RT-AC1200GU.

## Shared update parity audit — 2026-12-23

The current profile and build recipe stage the SSP toolchain, OpenSSL 3.5.10,
curl 8.24.0 with QUIC, HTTP/3 libraries, PCRE2 10.50, Inadyn 2.13.0,
Dropbear 2026.95, tcpdump 4.99.7 and the reviewed Zapret2 snapshot. A final-ROMFS
service-version report now verifies package versions in each profile.

The pinned MT7610E donor still has no WNM implementation. An original GPL-2.0-only
BTM implementation is now staged separately for MT7610E. CI run #51446795653
compiled Standard, SQM and IoT and passed the final-image WNM gate in all three.
The shared packager requires those reports and rejects an image without them.
On-router action-frame and client roaming behavior remain unverified.

## Повторна перевірка Nilabsent та джерела WNM — 2026-12-23

Запуск [Nilabsent upstream updates №51361469736](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51361469736)
завершився успішно на SHA `d828f9ba23ef205d46ad9ad17b540b6a041b3d7e`;
відкритих сповіщень Nilabsent не знайдено. Поточний upstream `master` має
ревізію `a1004d9be44d1b663ba3116f5ca52120b2f40300`. У ній `mt7610_ap/Makefile`
і дерево `mt7610` досі не містять WNM-модуля чи прапорців 802.11v. Це
підтверджує, що відсутність реалізації збереглася після pinned ревізії
`d2c5846`. Джерела: поточний [MT7610E AP Makefile](https://github.com/nilabsent/padavan-ng/blob/a1004d9be44d1b663ba3116f5ca52120b2f40300/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610_ap/Makefile) і [дерево MT7610](https://github.com/nilabsent/padavan-ng/tree/a1004d9be44d1b663ba3116f5ca52120b2f40300/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610).

MT7612E WNM з upstream не переносився. Для MT7610E є окремий оригінальний
BTM код за IEEE Std 802.11-2016 під GPL-2.0-only у `tools/mt7610-wnm/`.
Підготовчий скрипт стадіює його в окремий `mt7610_ap` module та додає hooks.
Run #51446795653 підтвердив компіляцію, лінкування й image gates у Standard,
SQM та IoT. Band Steering MT7610E — окрема функція й окремий image gate.

## Рішення власника — 2026-12-23

SNR активний. Власна MT7610E BTM реалізація пройшла програмні image gates для
всіх трьох профілів у run #51446795653. Ручний package workflow включає ZIP
SNR, коли всі image gates успішні; GitHub Firmware Release не створюється.
Фізичне тестування клієнтського BTM залишається окремим етапом.

Pinned source: [MT7610E AP Makefile](https://github.com/nilabsent/padavan-ng/blob/d2c5846299949c57a4e867284069900b561dd2a4/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610_ap/Makefile) · [MT7610E AP Kconfig](https://github.com/nilabsent/padavan-ng/blob/d2c5846299949c57a4e867284069900b561dd2a4/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610_ap/Kconfig).

## Власна реалізація 802.11v BTM для MT7610E — 2026-12-23

На запит Дарії додано оригінальну реалізацію BSS Transition Management для
MT7610E, написану за IEEE Std 802.11-2016, під GPL-2.0-only. Код MT76x2 WNM не
копіювався й не переносився. Вендорні файли MT7610E отримують лише виклики
нового коду, як і в наявних патчах Factory/proc та Band Steering. Це і є
ліцензований шлях, якого вимагало рішення власника.

Що реалізовано:
- `WNMEnable=<main>;<guest>` із наявного RC; заводське значення 0;
- біт 19 Extended Capabilities у Beacon, Probe Response та (Re)Association
  Response увімкненого BSS;
- BTM Query → BTM Request із тим самим dialog token;
- розбір BTM Response;
- команди `iwpriv`: `BtmReq`, `BtmNeighbor`, `BtmInfo`;
- у WebUI перемикач 5 ГГц тепер підписаний «802.11v», бо 802.11k у MT7610E немає.

Workflow SNR застосовує підготовку, перевіряє символи модуля та формує
`wifi-5g-wnm-image.json` для кожного профілю. Результати CI та обмеження
описано в [звіті](evidence/SNR-MT7610E-WNM-BTM-2026-12-23.md). Run
[№51446795653](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51446795653)
зібрав три профілі; звіти 802.11v — PASS. Реліз не публікувався. Робота на
роутері не перевірялася. Capability manifest
[`tools/wifi-capabilities/boards/snr-me1.json`](../tools/wifi-capabilities/boards/snr-me1.json)
відмічає підтримку як build-verified, але runtime-unverified; його читає
фінальний image gate.

Окрема розбіжність: рядок 802.11r (`wl_HT_80211R`) на сторінці 5 ГГц SNR
видимий, хоча MT7610E не має FT (`DOT11R_FT_SUPPORT` відсутній). Цю зміну
не вносили, вона лишається відкритою.

## Плата та джерела

- Nilabsent Padavan 3.4 має профіль `SNR/SNR-ME1` з MT7621, MT7603E на 2,4 ГГц і MT7610E на 5 ГГц. Донор вимагає single MAC mode, один USB і прапорець `BOARD_SNRME1`. Профіль містить власні board.h, board.mk, kernel config і таблицю розділів. [Маніфест донора](../.internal/firmware/reference/boards/nilabsent-padavan-ng/SOURCE.json)
- OpenWrt v24.10.5 підтверджує MT7603EN на PCIe0 та MT7610EN на PCIe1, GPIO 14 для Reset, GPIO 13 для USB LED і GPIO 17 для живлення USB. У Factory калібрування лежить за `0x0` і `0x8000`, MAC LAN і WAN за `0xe000` і `0xe006`. У DTS WAN під'єднано до PHY4 через GMAC1. Потрібно звірити з single MAC mode та перевірити відповідність нумерації портів у Linux 4.4.198. [DTS OpenWrt v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_snr_snr-cpe-me1.dts)
- Донор Padavan виділяє 16 МіБ адресного простору у таблиці розділів, хоча його конфіг ядра має `CONFIG_RT2880_FLASH_32M=y`. OpenWrt описує SPI NOR GD25Q128 на 16 МіБ. За Padavan-розміткою Bootloader і Factory мають бути захищені, Firmware починається з `0x50000` і має межу `0xf70000`, останні `0x40000` залишаються під Storage. Потрібно звірити ємність, середовище U-Boot, точний формат штатного образу та допустимі межі запису. [Дані плати](https://deviwiki.com/wiki/NAG_SNR-CPE-ME1)

## Звірка з цільовим SDK

Чотири файли Padavan 3.4 збігаються за SHA-256 із маніфестом ревізії
`14e4fac1ca24ab15278378d3e994db82fc9bcdda`. На їх основі створено незалежні
`board.h` і `board.mk` із власним макросом `BOARD_SNRME1`. Розмір RAM
і параметри драйвера визначатимуться окремими перевірками SDK.

У базовому Padavan 4.4.198 `c25283e915a2a00a763774dd255b14aff997285e`
окремого `mt7610_ap` module не було. `tools/prepare-snr-me1-radio.py` тепер
стадіює pinned MT7610E donor module, а `tools/prepare-mt7610-wnm.py` додає
окремий BTM код та hooks. Run #51446795653 підтвердив target compile/link і
image gates у всіх профілях; поведінка на роутері не тестувалася.
[Джерела драйвера Nilabsent](https://github.com/nilabsent/padavan-ng/tree/d2c5846299949c57a4e867284069900b561dd2a4/trunk/proprietary/rt_wifi/rtpci/3.0.X.X)

Донор із вимкненим GMAC2 задає WAN 4 і LAN1–4 як 3, 2, 1, 0. Це
збігається з фізичною нумерацією портів у DTS OpenWrt. Режим Padavan
через один GMAC і розведення OpenWrt з окремим GMAC для WAN потребують
окремої звірки в коді raeth/MT7530 перед вибором DTS і конфігу.

## Перевірка опису плати

Окремий `snr-me1.dts` використовує MT7621-опис цільового SDK і один
GMAC у режимі RGMII 1 Гбіт/с, як у Padavan 3.4. `cpp` і `dtc`
скомпілювали його з заголовками SDK. Через `fdtget` звірено назву моделі,
всі п'ять діапазонів SPI NOR і прапорці read-only для Bootloader та
Factory. У DTB присутня конфігурація GMAC1 і немає властивості GMAC2.
Швидкість SPI на цьому етапі 10 МГц, як у перевіреному рецепті ASUS.
Фактична робота Ethernet, USB, радіо та завантаження ще не перевірена.

## Компіляція ядра і радіо

[CI 50694868073](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50694868073)
зібрав DTB та модулі MIPS `mt76x3_ap.ko` і `mt7610_ap.ko` з ревізії
`becf55adf009c223527d7b5aa55decfd0f045cbe`. Кеш дав 1680 влучань із
1822 викликів, придатних для кешування (92,21%). Перевірка підтверджує
компіляцію й лінкування. Калібрування і підключення клієнтів потребують
окремої перевірки. Новий конфіг `.internal/firmware/boards/profiles/snr-me1.config` використовує
набір служб ASUS як базу. На цій історичній ревізії Band Steering було
вимкнено до перевірки ABI MT7610E; пізніший run #51446795653 пройшов
MT7610E Band Steering та 802.11v image gates для всіх профілів.

## Реалізація та перевірки

- Окремий SNR-ME1 board/DTS/config і staged MT7610E module збережено в
  `tools/prepare-snr-me1-radio.py` та SNR workflow.
- Оригінальний BTM frame parser/builder і driver hooks містяться в
  `tools/mt7610-wnm/` та `tools/prepare-mt7610-wnm.py`. Host test перевіряє
  межі кадрів і поля протоколу; image gate перевіряє компіляцію та symbols.
- Run #51446795653 пройшов Standard, SQM factory OFF та IoT і створив ZIP
  пакувальником із SHA256SUMS та звітами. Firmware Release не створювався.
- Кадри Beacon/Probe/Association і BTM exchange на реальному роутері не
  перевірені. Firmware loader, RF калібрування, association, roam і client
  behavior лишаються окремими runtime/physical checks.

## First verified Standard image

[CI 50695898178](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50695898178)
built Classic Standard at `fe57da4fbda2d32ec12f4e364d7919e293508fbd`.
The downloaded TRX was 12,230,239 bytes against a 16,187,392-byte
firmware partition and independently matched SHA-256
`88473d74b9b16e6bbbd2aa848f9729702141685144ff779da311a1c33fd1c5d7`.
The uImage header and payload CRCs passed and the image filesystem matched
1,640 staged ROMFS entries. The recipe also checked that both radio modules
were built for MIPS and referenced by rc. Bootloader acceptance and hardware
operation remain unverified.

[CI 50698401486](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50698401486)
is the first three-profile run. Before catalog admission, inspect all
three checksum manifests, the factory-OFF SQM report, the IoT driver and
WebUI reports, and compare the extracted service inventory with WR1200JS.

## Band Steering ABI

The pinned MT7610E donor implements the Band Steering ioctl handler and
uses OID 0x0950. Its message declaration differs from the MT76X2 format
used by the WR1200JS daemon. For example, the donor places OnOff directly
after Action, whereas the current MT76X2 encoder puts the enable value at
byte 3. This also prevents using the Mi Mini MT76X2 protocol unchanged. The
SNR workflow contains the explicit `WR_MT7610` daemon protocol and target
checks for the MT7610E handler. Run #51446795653 completed all three profile
gates. Band Steering and 802.11v are separately gated; neither image report
proves physical client behavior.
[Donor declaration](https://github.com/nilabsent/padavan-ng/blob/d2c5846299949c57a4e867284069900b561dd2a4/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610/include/band_steering_def.h)
· [Current encoder](../tools/band-steering/protocol.c)

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

- **Standard:** main and guest Wi-Fi.
- **SQM:** CAKE is off by default. Configure bandwidth and explicitly enable SQM in the Classic traffic settings.
- **IoT:** open **Wireless → IoT (2.4 GHz)**. Set the desired state, SSID or password, choose **Apply**, and wait for the result. Choose **Commit** to persist the profile. Reconnect clients after a credential change. After saving IoT changes, reboot before changing the main or guest network on the shared 2.4 GHz radio.

Verify the package against SHA256SUMS. Stock loader acceptance and installation remain unverified.

## Перевірка матриці Classic

[CI 50700360567](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50700360567)
на `0db998b6f5` завершив Standard і SQM успішно. IoT зупинився до
компіляції об’єднаного драйвера, через що пакування трьох образів пропущено.
Для SNR пошарова підготовка не додає Band Steering, тому
`hw_ctrl/cmm_asic_mt.c` відсутній у наборі спільних змін драйвера.
Ревізія `375d61758d` перевіряє очікуваний набір перекриттів для SNR окремо
і зберігає перевірку конфліктів RSSI та цілісності джерел.
[CI 50702409844](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50702409844)
перевіряє всі три профілі з цієї ревізії.


## Перенесення WAN на LAN

Рецепт у ревізії `33f5a94496` підключає драйвер, backend і сторінку Classic.
Локальна перевірка моделі розподілу портів пройшла. Підтвердження у готових
образах потребує [збірки трьох профілів](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51027537006).

У конфігурації SNR-ME1
фізичні PHY для WAN, LAN1, LAN2, LAN3 і LAN4 мають номери 4, 3, 2, 1 і 0.
Для WR1200JS та ASUS RT-AC1200GU відповідний порядок — 0, 1, 2, 3 і 4.
Джерела: [конфіг SNR-ME1](../.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/SNR-ME1/kernel-4.4.x.fragment)
і [конфіг ASUS](../.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/RT-AC1200GU/kernel-4.4.x.config).

Classic має зберігати логічний номер роз'єму в NVRAM. Backend повинен
перетворювати його на номер PHY за конфігурацією конкретної плати, а
читання поточного роз'єму має виконувати зворотне перетворення. Після
вибору LAN1 на SNR драйвер має призначити WAN роль PHY 3 та ізолювати
початковий PHY 4. Повернення до WAN має відновити початковий розподіл.
Зберегти відмову для LAN-порту, зайнятого тегованим VLAN, і перевірити
статус зв'язку за фактично застосованим призначенням.

Перед підтвердженням відповідності перевірити обидва напрями перетворення
для всіх п'яти роз'ємів, штатний і відхилений запит, а також наявність
драйверного ioctl, backend і сторінки Classic в кожному із трьох образів.
Роботу фізичних портів фіксувати окремо.
