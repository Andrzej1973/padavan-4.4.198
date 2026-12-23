# SNR-CPE-ME1 — аудит порту Linux 4.4.198

**Стан** — Standard і SQM пройшли CI, IoT перевіряється. **NOT TESTED ON HARDWARE**.
Робоча гілка `codex/snr-me1-port` від `c81a09c720`. Порт розпочато
після публікації трьох профілів ASUS RT-AC1200GU.

## Shared update parity audit — 2026-12-23

The current profile and build recipe stage the SSP toolchain, OpenSSL 3.5.10,
curl 8.24.0 with QUIC, HTTP/3 libraries, PCRE2 10.50, Inadyn 2.13.0,
Dropbear 2026.95, tcpdump 4.99.7 and the reviewed Zapret2 snapshot. A final-ROMFS
service-version report now verifies package versions in each profile.

802.11v remains open. SNR uses MT7610E on 5 GHz. The pinned donor's MT7610E AP
Makefile does not include WNM objects or WNM compile flags, and its driver tree
does not contain a WNM implementation. The WR1200JS 802.11v port targets
MT7612E and cannot be inserted into MT7610E by changing its profile selector.
The feature must be adapted to MT7610E, linked into the module and verified in
all three final images before SNR can claim complete WR1200JS feature parity.
The common packager now requires a successful SNR 5 GHz WNM image report, so it
will reject a package without that evidence.

## Повторна перевірка Nilabsent та джерела WNM — 2026-12-23

Запуск [Nilabsent upstream updates №51361469736](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51361469736)
завершився успішно на SHA `d828f9ba23ef205d46ad9ad17b540b6a041b3d7e`;
відкритих сповіщень Nilabsent не знайдено. Поточний upstream `master` має
ревізію `a1004d9be44d1b663ba3116f5ca52120b2f40300`. У ній `mt7610_ap/Makefile`
і дерево `mt7610` досі не містять WNM-модуля чи прапорців 802.11v. Це
підтверджує, що відсутність реалізації збереглася після pinned ревізії
`d2c5846`. Джерела: поточний [MT7610E AP Makefile](https://github.com/nilabsent/padavan-ng/blob/a1004d9be44d1b663ba3116f5ca52120b2f40300/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610_ap/Makefile) і [дерево MT7610](https://github.com/nilabsent/padavan-ng/tree/a1004d9be44d1b663ba3116f5ca52120b2f40300/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610).

У MT76x2 є реалізація [WNM](https://github.com/nilabsent/padavan-ng/blob/a1004d9be44d1b663ba3116f5ca52120b2f40300/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt76x2/common/wnm.c), але її [файли](https://github.com/nilabsent/padavan-ng/blob/a1004d9be44d1b663ba3116f5ca52120b2f40300/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt76x2/include/wnm_cmm.h) містять повідомлення Ralink про
конфіденційний код і заборону змін без попередньої письмової згоди. Тому
MT7612E WNM-код не переносився в MT7610E. Для продовження потрібне
підтвердження права змінювати ці файли або інша ліцензована реалізація,
яку можна інтегрувати з MT7610E без копіювання обмеженого коду. Band Steering
MT7610E — окрема функція і не підтверджує наявність 802.11v.

## Рішення власника — 2026-12-23

Порт 802.11v/WNM для SNR відкладено. Поки немає ліцензованого шляху
реалізації та успішного звіту з готового образу, SNR не допускається до
спільного релізу. Пакувальник має залишатися fail-closed. Оновлення інших
плат можна продовжувати окремо від SNR.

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
роутері не перевірялася.

Окрема розбіжність: рядок 802.11r (`wl_HT_80211R`) на сторінці 5 ГГц SNR
видимий, хоча MT7610E не має FT (`DOT11R_FT_SUPPORT` відсутній). Цю зміну
не вносили, вона лишається відкритою.

## Плата та джерела

- Nilabsent Padavan 3.4 має профіль `SNR/SNR-ME1` з MT7621, MT7603E на 2,4 ГГц і MT7610E на 5 ГГц. Донор вимагає single MAC mode, один USB і прапорець `BOARD_SNRME1`. Профіль містить власні board.h, board.mk, kernel config і таблицю розділів. [Маніфест донора](../reference/boards/nilabsent-padavan-ng/SOURCE.json)
- OpenWrt v24.10.5 підтверджує MT7603EN на PCIe0 та MT7610EN на PCIe1, GPIO 14 для Reset, GPIO 13 для USB LED і GPIO 17 для живлення USB. У Factory калібрування лежить за `0x0` і `0x8000`, MAC LAN і WAN за `0xe000` і `0xe006`. У DTS WAN під'єднано до PHY4 через GMAC1. Потрібно звірити з single MAC mode та перевірити відповідність нумерації портів у Linux 4.4.198. [DTS OpenWrt v24.10.5](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_snr_snr-cpe-me1.dts)
- Донор Padavan виділяє 16 МіБ адресного простору у таблиці розділів, хоча його конфіг ядра має `CONFIG_RT2880_FLASH_32M=y`. OpenWrt описує SPI NOR GD25Q128 на 16 МіБ. За Padavan-розміткою Bootloader і Factory мають бути захищені, Firmware починається з `0x50000` і має межу `0xf70000`, останні `0x40000` залишаються під Storage. Потрібно звірити ємність, середовище U-Boot, точний формат штатного образу та допустимі межі запису. [Дані плати](https://deviwiki.com/wiki/NAG_SNR-CPE-ME1)

## Звірка з цільовим SDK

Чотири файли Padavan 3.4 збігаються за SHA-256 із маніфестом ревізії
`14e4fac1ca24ab15278378d3e994db82fc9bcdda`. На їх основі створено незалежні
`board.h` і `board.mk` із власним макросом `BOARD_SNRME1`. Розмір RAM
і параметри драйвера визначатимуться окремими перевірками SDK.

У Padavan 4.4.198 `c25283e915a2a00a763774dd255b14aff997285e` є старі
визначення MT7610E у спільному дереві `mt76x2`. Активний Kbuild
`mt76x2_ap` вибирає MT7620, MT7602E або MT7612E й не вмикає шлях MT7610E.
Окремого модуля `mt7610_ap` у цьому SDK немає. Рецепт ASUS із MT7612E
потребує окремої адаптації для 5 ГГц SNR. Кандидат для перевірки —
драйвер `mt7610_ap` та його джерела `mt7610` з Padavan 3.4.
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
окремої перевірки. Новий конфіг `configs.build/snr-me1.config` використовує
набір служб ASUS як базу. Band Steering вимкнено до перевірки ABI MT7610E.

## Реалізація та перевірки

1. Створити окремі board.h, board.mk, DTS, Kconfig і конфіг збірки. Звірити джерела MAC і калібрування, обидва радіодрайвери, режим комутатора та USB.
2. Зібрати Classic Standard, SQM із заводським OFF та ізольований IoT, якщо це підтверджують можливості драйвера MT7603E. Перевірити паритет служб WR1200JS. Підтвердити Band Steering на обох драйверах, включно з MT7610E, перш ніж додати його до образу.
3. Підключити незалежний рецепт із `workflow_call` та окремим `ccache` для кожного профілю. Перевірити ідентичність моделі, розмітку, CRC, ROMFS, контрольні суми, спільну ревізію та ZIP у Router firmware bundle. [Правила для портів](PORT-BUILD-REGRESSION-RULES.md)
4. Після програмної перевірки підготувати окремий pre-release із SHA-256 та позначкою **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**. Опублікувати його разом з іншими платами випуску, коли всі їхні пакети пройдуть перевірку на main. Приймання штатним завантажувачем і робота пристрою залишаються неперевіреними.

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
byte 3. This also prevents using the Mi Mini MT76X2 protocol unchanged.
Band Steering is a release requirement for all three SNR Classic profiles.
The current development images keep it disabled until the target MT7610E
message layout, action codes, and daemon integration pass target checks.

Implement an explicit MT7610E protocol in the daemon and verify message sizes,
field offsets, request and event action codes, and the 5 GHz driver build.
Use the WR1200JS implementation for MT7603E and verify the complete dual-radio
service on this board. For IoT, revalidate the merge against the steering-enabled
MT7603E sources. For each profile, verify both MIPS modules, the daemon, Classic
controls, factory OFF, and start/stop integration before release.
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
Джерела: [конфіг SNR-ME1](../overlay/padavan-4.4/trunk/configs/boards/SNR-ME1/kernel-4.4.x.fragment)
і [конфіг ASUS](../overlay/padavan-4.4/trunk/configs/boards/RT-AC1200GU/kernel-4.4.x.config).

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
