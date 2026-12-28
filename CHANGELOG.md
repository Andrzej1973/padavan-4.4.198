# Журнал змін Padavan Classic

## 2026-12-27 — ASUS RT-N56U A1, новий порт

- **Перша збірка для ревізії A1 на RT3883 з ядром Linux 4.4.302.** Один профіль Standard: Classic, Band Steering, Privoxy, USB-модеми, WireGuard та AmneziaWG. Через флеш 8 МіБ немає OpenSSL, а з нею HTTPS у WebUI, Stubby й DoH. Також немає CAKE/SQM, Shadowsocks, ZeroTier і Zapret2. На роутері не перевірено. [Склад, межі й контрольні суми](docs/RT-N56U-A1-PORT.md).

## 2026-12-25 — Linux 4.4.302: YOUHUA WR1200JS №56 і Xiaomi Mi WiFi Mini №101

- **[WR1200JS №56](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build56) і [Mi Mini №101](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build101).** Ядро оновлено з 4.4.198 до 4.4.302, останнього випуску гілки 4.4. Драйвери Wi-Fi й Ethernet та служби ті самі, що в №55 і №100. WR1200JS №56 частково перевірено на роутері: запуск, Classic WebUI і повний IPv4-тунель WG2. Mi Mini №101 на обладнанні не перевірено. [Докази](docs/evidence/LINUX-4.4.302-2026-12-25.md).

## 2026-12-25 — Xiaomi Mi WiFi Mini (R1CM), збірка №100, і нові плати MT7620A

- **[Реліз Mi Mini №100](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build100).** Плата збирається за рецептом WR1200JS і має його служби. Виправлено ядро: NAT, кнопки, індикатори, живлення USB, стан портів. Репітер працює через 2,4 або 5 ГГц із ручним чи автоматичним вибором діапазону; після вибору кабелю це звичайний роутер. Немає профілю IoT, 802.11k/v/r на 2,4 ГГц, апаратного NAT і порту IPTV. На роутері не перевірено.
- **Нові порти:** Newifi Mini, Xiaomi Mi Router 3 з SPI і з NAND, профілі Standard і SQM. На роутерах не перевірено.
- **Драйвер NAND для Mi Router 3** перенесено з ядра 3.4. Стара версія губила позначку пошкодженого блока; це виправлено.

## 2026-12-24 — YOUHUA WR1200JS, реліз №55

[Реліз №55](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build55), збірка [№51670041093](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51670041093), ревізія `8d87c42170962baee714d78762f1cccde6b5f53f`. **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

- Увімкнено порт USB (xHCI), а в ядро додано FAT, exFAT, ext4 і FUSE.
- Оновлено OpenSSL 3.5.10, curl 8.24.0 з QUIC, PCRE2 10.50, Inadyn 2.13.0, Dropbear 2026.95, tcpdump 4.99.7, c-ares 1.34.9, NTFS-3G 2026.11.30 і Zapret2.
- Усі три профілі зібрано компілятором із захистом стека.

| Профіль | Розмір, байт | SHA-256 |
| --- | ---: | --- |
| Standard | 13 591 508 | `2b0d326a0c64ec874490e98e1cf6abc2b655d33e5f4f0ffcfb5906448c5c8e02` |
| SQM | 13 623 662 | `ce73196786fb1ceea3cc07201654d5eda74cfdd442a5c1dc33ad6000f953abd7` |
| IoT | 15 063 654 | `5dc577f940222991201fbac520d2c04f3b0415692f32ced11dffe80c1cc63be4` |

## 2026-12-24 — USB на WR1200JS і видалення старих релізів

- **WR1200JS: порт USB.** Рецепт вимикав драйвер xHCI, а це єдиний USB-контролер MT7621, тому порт не працював у жодному образі на ядрі 4.4. Тепер драйвер, PHY і вузли device tree увімкнено, а перевірка образу вимагає модулі `xhci-hcd.ko` і `xhci-mtk.ko`. На роутері не перевірено.
- **Флешки на платах з USB.** Профіль вмикав ext4, exFAT, FUSE і NTFS-3G, але ядро не мало жодної з цих файлових систем і FAT, тому накопичувач визначався і не монтувався. Тепер вони є в ядрі, а образ це перевіряє.
- **Видалено релізи** WR1200JS №39 та Mi Mini №68 і №92: у першому не працював USB, у двох інших не було NAT і живлення USB. Теги залишено для порівняння версій.

## 2026-12-20 — Xiaomi Mi Router 4 (R4) і Xiaomi Mi WiFi Mini (R1CM)

- **Xiaomi R4, build #102 (historical).** Its prerelease page was removed. The current SSP-based three-profile package and Band Steering image checks are being rebuilt through the main router bundle. Not tested on hardware.
- Mi Mini №92 (реліз видалено 24 грудня 2026 року): автоматичний вибір діапазону репітера, Band Steering, USB/IP і WireGuard/AmneziaWG. На обладнанні не тестувався.

## 2026-12-19 — Xiaomi Mi Mini (R1CM), збірка №68: попередній реліз

**Не перевірено на фізичному роутері.** Образ пройшов лише збірку й автоматичні перевірки CI. Встановлення з Padavan 3.4 і відновлення не перевірені.
Реліз видалено 24 грудня 2026 року. · [Збірка №68](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50501070872)

- Classic, режими роутер, точка доступу й репітер 2,4 ↔ 5 ГГц, вибір WAN-порту, друк RAW і LPR.
- 802.11k/v/r лише на 5 ГГц, заводський стан — вимкнено. Драйвер 2,4 ГГц їх не підтримує.
- Band Steering немає: його підтримку обома чипами не доведено.

## 2026-12-19 — WR1200JS Classic, збірка №39: 802.11v на 5 ГГц

Опубліковано Standard, SQM та IoT з ревізії `1dad304e75` в одному ZIP. Структура пакета та сама, що в збірці №37.
Реліз видалено 24 грудня 2026 року: у ньому не працював USB. · [Збірка №39](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50498842548)

- **802.11v (BTM) на 5 ГГц** у всіх трьох образах. Драйвер MT7612E тепер містить код 802.11v. Його вмикає наявний перемикач Classic «Увімкнути 802.11KV» на сторінці 5 ГГц, заводський стан — вимкнено. [PR #25](https://github.com/Andrzej1973/padavan-4.4.198/pull/25)
- **Перевірки.** Збірка й перевірки образу 5 ГГц пройшли для кожного профілю. Обмін кадрами BTM на роутері не перевірено.
- **Пакування.** ZIP релізу тепер збирає `tools/package-wr1200js-release.py` у workflow трьох образів. Опція `publish_release` публікує реліз із `main`.

## 2026-12-18 — WR1200JS Classic на базі №1704

Опубліковано Standard, SQM та IoT з ревізії `ff5ff54961` в одному ZIP. У папці кожного профілю поруч лежать TRX, конфігурація збірки та інструкція.
Реліз замінено збіркою №39 і видалено. · [Збірка №37](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50348976104)

### Прошивка та інтерфейс

- Classic Standard з основною й гостьовою Wi-Fi, без CAKE/SQM та ізольованої IoT.
- Окремий Classic із CAKE/SQM, заводський стан OFF.
- Окремий Classic з ізольованою IoT 2,4 ГГц (ra2), без CAKE/SQM.
- Оновлено інструкцію прошивання й футер у Classic. Підсвітка IoT у верхній панелі відображає робочий стан мережі в IoT-образі.

### Збірка й документація

- Workflow збирає три образи з одного коміту і пакує їх в один ZIP із SHA-256. Окремий запуск одного профілю доступний вручну. [PR #18](https://github.com/Andrzej1973/padavan-4.4.198/pull/18)
- [Посібник WR1200JS і служб](docs/setup/WR1200JS.md) · [Інструкція ra2 українською](docs/WR1200JS-RA2-USER-GUIDE-UK.md) · [English ra2 guide](docs/WR1200JS-RA2-USER-GUIDE-EN.md)

### Перевірки IoT

На №1704 підтверджено зміну пароля IoT і підключення телефона з новим
паролем без перезапуску основного радіо. Для опублікованого пакета
перевірено три образи й контрольні суми. Фізичне приймання IoT зараховано
за звітом №1704. [Звіт Дарії](docs/iot/WR1200JS-IOT-RESTART-GAPS.md) ·
[Релізна політика](docs/WR1200JS-RELEASE-BASELINE.md)
