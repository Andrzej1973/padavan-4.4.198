# Xiaomi Mi Router 3G v2 — порт і перевірка пакета

База функцій і служб — чинний WR1200JS Classic. Пакет має містити три образи однієї ревізії за його схемою: Standard, SQM із CAKE (заводський OFF) та IoT з ізольованою ra2. Для IoT перевірити міст, DHCP, ізоляцію, застосування і збереження налаштувань у доступних програмних тестах.

Склад служб звірити з [конфігурацією WR1200JS](../.internal/firmware/boards/profiles/wr1200js.config) та ефективними конфігами й ROMFS пакета. Перенести всі служби, які підтримує плата. Зокрема перевірити WireGuard/WG2, AmneziaWG, ZeroTier, Shadowsocks, Stubby, DoH, Privoxy, Zapret2, SSH і HTTPS. Донорська конфігурація Xiaomi вказує нуль USB-портів, тому USB/IP, USB-друк та інші функції фізичного USB позначити як апаратно недоступні. Будь-яку іншу розбіжність перевірити й задокументувати перед ручним пакуванням.

Band Steering інтегровано за пріоритетним зразком WR1200JS з окремими перевірками для обох радіодрайверів, ABI, служби та Classic WebUI. Допускати його в образ лише після успішного фінального image gate.

Перед пакуванням звірити модель, розмітку флешу, збереження Factory, формат, розмір, CRC, склад ROMFS і SHA-256 кожного TRX. Якщо будь-який із трьох профілів або обов’язкова служба не пройшли перевірки, ZIP не створюється. Позначка для ZIP: **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**.

## Historical image evidence snapshot — 2026-12-24

Наведені нижче посилання на run #51631716220 та попередні запуски належать колишньому репозиторію `padavan-4.4.198`; їх збережено як provenance для точних SHA та артефактів. Поточний запис Builder вибирає Linux 4.4.302. Стан апаратного приймання залишається окремим від CI.

Run [№51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) успішно зібрав усі три профілі. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md).

Попередній стан:

У run [#51606102163](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163) Standard, SQM та IoT image jobs і пакувальник пройшли на `e069f02921055d43da53232da66d9a07439858d1`. ZIP `Xiaomi-Mi-Router-3G-v2-Classic-build2-untested.zip` має SHA-256 `793b6462a01c3e7cdf26325a3f0809549d8f6bbc97a6269c2cdc1744da289cfc`; незалежно перевірено всі 36 записів SHA256SUMS і три TRX. Пакувальник пройшов звіти Band Steering, WAN, shared-service versions, ROMFS та MT7612E 802.11v для кожного профілю. Усі профілі мають позначку **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**. Спільний агрегований Artifact run #43 не створився через помилки інших плат.

## Донорські розмітки SPI NOR

У збереженого донора Nilabsent обидва профілі MI-R3Gv2 мають однаковий
`board.h` і 16 МіБ флешу, але посилаються на різні таблиці розділів.
Для порту потрібно явно зафіксувати підтримуваний завантажувач і його
розмітку перед створенням DTS та пакуванням TRX.

- `XIAOMI/MI-R3Gv2` використовує `pt_ralink_16m.config`: Factory
  `0x40000` (64 КіБ), Firmware `0x50000` (розмір `0xf70000`).
- `XIAOMI-U-Boot/MI-R3Gv2` використовує `pt_xiaomi_16m_spi_orig.config`:
  Bdata `0x40000`, Factory `0x50000` (64 КіБ), Firmware
  `0x180000` (розмір `0xe80000`).

Зсув `0x50000` відповідає початку Firmware в першій розмітці та
початку Factory у другій. Для кожної підтримуваної розмітки перевірити
межі TRX, окремо звірити фактичні розділи та джерела калібрування і MAC.
Це зіставлення файлів донора. Доказ сумісності завантажувача ще потрібен.

Історичне рішення першого рецепта (Linux 4.4.198): було вибрано розмітку Xiaomi U-Boot. Поточний Builder рецепт використовує Linux 4.4.302; це не скасовує необхідності окремо перевірити сумісність завантажувача.
Незалежний опис плати в OpenWrt збігається з донором за адресою Factory,
початком і розміром Firmware та нумерацією трьох Ethernet-портів
(LAN2 = 2, LAN1 = 3, WAN = 4). Для перевірки рецепта використовувати
MT7612E на PCIe0 та MT7603E на PCIe1 з EEPROM на відносних адресах
Factory `0x8000` та `0x0000`. MAC LAN і WAN читаються за `0xe000`
та `0xe006` від початку Factory. Перевірка розмітки за джерелами
не підтверджує приймання TRX завантажувачем.
[Зафіксований DTS OpenWrt](https://git.openwrt.org/openwrt/staging/hauke/tree/target/linux/ramips/dts/mt7621_xiaomi_mir3g-v2.dts?h=84cb0f7ace73fad15e29e1d74c469b37f90b334d)

Для локальних `board.h` і `board.mk` звірено SHA-256 п'яти
донорських файлів із реєстром. Профіль Padavan 3.4 задає 128 МіБ RAM,
нуль USB-портів, GMAC2 через внутрішній порт P5, WAN на PHY4 та LAN
на PHY3/PHY2. Його абсолютні зміщення RF `0x40000` і `0x48000`
не можна переносити до конфігурації 4.4.198, де профіль WR1200JS
задає зміщення відносно Factory. Для Xiaomi ці відносні значення
підтверджені описом OpenWrt. Ефективний конфіг і драйвери ще треба
перевірити під час інтеграції в SDK.

## Перевірка ядра та радіомодулів

На ревізії `19d9c9d1c2b0f19762a0f876d267980bea31632e` CI зібрав ядро
MIPS і модулі MT7603E та MT7612E. Зібраний разом із ядром DTB пройшов
звірку моделі, розмітки Xiaomi U-Boot та захисту розділів від запису.
[Запуск CI та контрольні суми](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51076271758)

У [спільній збірці №54](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642)
на `e36a656d34a761ccee587c2c5d20187de38d68c2` пройшли Standard, SQM та IoT
після [PR #235](https://github.com/Andrzej1973/padavan-classic-builder/pull/235).
Ефективні конфігурації ядра в ZIP не вмикають USB, USB Mass Storage
чи MediaTek xHCI. Фізичне обладнання не тестували.

| Профіль | Розмір TRX, байти |
| --- | ---: |
| Standard | 12 007 700 |
| SQM | 12 048 250 |
| IoT | 12 400 970 |

У всіх трьох образів розмір у межах `0xe80000`. Для
`MI-R3Gv2-Classic-build4-untested.zip` звірено всі 68 записів
`SHA256SUMS`. SHA-256 ZIP
`eca74d03412fb37cda097dcab4ff15de6cc8bfc227356f5799330c5daad6759a`
збігається із записом `mi-r3gv2` у маніфесті спільного пакета.


## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target Xiaomi Mi Router 3G v2 with the Xiaomi U-Boot SPI layout
and firmware partition at `0x180000`. Confirm the board and layout and ensure
you have a working recovery path before installing any image.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- IoT adds the isolated 2.4 GHz network. Apply changes and save the profile to
  storage. Reboot after IoT profile changes before changing the main or guest
  settings on the same radio.

[IoT instructions in English](WR1200JS-RA2-USER-GUIDE-EN.md) ·
[IoT instructions in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md).
