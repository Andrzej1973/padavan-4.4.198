# Padavan 4.4.198

Padavan firmware for **YOUHUA WR1200JS**, based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e), with selected components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). Original project: [Padavan / rt-n56u](https://bitbucket.org/padavan/rt-n56u).

## Завантажити, встановити або зібрати

- **YOUHUA WR1200JS** — основна плата. Опублікована [робоча збірка №488](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-v4.4.198.9-build-474-working). Спільний ZIP трьох профілів на базі №1704 готується. [GitHub Releases](https://github.com/Andrzej1973/padavan-4.4.198/releases)
- **Xiaomi Mi Mini** — порт у розробці. Діагностичні збірки використовуються для перевірки плати. Стабільного релізу поки немає.
- **Xiaomi Mi 4** — є конфігурація пакетів. Стабільного релізу поки немає.
- **Інші плати** — [довідкові профілі upstream](reference/boards). Допуск до основної збірки визначає [boards.json](boards.json).

**Встановлення WR1200JS.** Виберіть TRX для своєї моделі. Для оновлення з Padavan використовуйте вкладку **Адміністрування → Оновлення мікропрограми**. Для першого встановлення або відновлення звірте процедуру зі своїм завантажувачем. [Посібник роутера й служб](docs/setup/WR1200JS.md) · [Матеріали завантажувачів](bootloaders)

**Самостійна збірка.** У GitHub Actions виберіть **Build selected router firmware** для окремого профілю або **WR1200JS three-image bundle** для повного пакета. [Система збірки та toolchain](docs/BUILD-SYSTEM.md) · [Конфігурації профілів](configs.build)

## Як вибрати профіль WR1200JS

- **Standard** — Classic, основна й гостьова Wi-Fi, без ізольованої IoT і CAKE/SQM.
- **SQM** — Classic з CAKE/SQM для керування чергами трафіку. Заводський стан OFF. Ізольована IoT відсутня.
- **IoT** — Classic з окремою мережею 2,4 ГГц для IoT-пристроїв (`ra2`), без CAKE/SQM. [Інструкція українською](docs/WR1200JS-RA2-USER-GUIDE-UK.md) · [English guide](docs/WR1200JS-RA2-USER-GUIDE-EN.md)

Новий пакет готується на базі №1704. Він міститиме три TRX з однієї ревізії, `SHA256SUMS`, посібник роутера й служб та обидві інструкції `ra2`. На №1704 зафіксовано підключення телефона з новим паролем після зміни `ra2`. [Результати №1704](docs/iot/WR1200JS-IOT-RESTART-GAPS.md) · [Релізна політика](docs/WR1200JS-RELEASE-BASELINE.md)

## Документація

- [Покажчик документації, звітів і матеріалів розробки](docs/README.md)
- [Журнал змін](CHANGELOG.md)
- [Правила внесення змін](CONTRIBUTING.md)

## Selected packages and features

The [WR1200JS configuration](configs.build/wr1200js.config) enables:

- **VPN and networking:** WireGuard, AmneziaWG, ZeroTier, strongSwan/IPsec, EoIP, Shadowsocks local/redir, Zapret2, TPROXY, IPSet, QoS, IMQ, IFB, SFE and FQ-CoDel.
- **DNS and TLS:** Stubby, DoH proxy, Privoxy, OpenSSL 3.5, curl, QUIC support, HTTPS administration and DDNS over TLS.
- **Administration and tools:** Dropbear SSH, WPA supplicant, iPerf3, tcpdump, socat, ndisc6/rdisc6, Lua, vlmcsd and QR encoding.
- **USB and storage:** USBIP, USB printer sharing, HID, NTFS-3G, filesystem tools and zram.
- **Wi-Fi and interface:** Band Steering integration (off by default), local Wi-Fi QR previews, vendor logo, Ukrainian and Russian translations.

## Sources and offline builds

Source revisions and archive hashes are recorded in [sources.lock.json](sources.lock.json). The offline seeder verified five direct and twelve nested source archives with a fresh cache. ZeroTier source preparation passed from its pinned Git archive in an isolated network namespace. A complete firmware build with networking disabled is still unverified.

See [project scope](docs/PROJECT-DELIVERY-SCOPE.md) for remaining work. Upstream licenses apply to their respective components.
