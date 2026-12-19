# Padavan 4.4.198

Padavan firmware for **YOUHUA WR1200JS**, based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e), with selected components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). Original project: [Padavan / rt-n56u](https://bitbucket.org/padavan/rt-n56u).

## Завантажити, встановити або зібрати

- **YOUHUA WR1200JS** — [завантажити ZIP із трьома профілями (збірка №39 на базі №1704)](https://github.com/Andrzej1973/padavan-4.4.198/releases/download/wr1200js-classic-build39/WR1200JS-Classic-4.4.198-build39.zip) · [Примітки до релізу](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39)
- **Xiaomi Mi Mini (R1CM)** — [попередній реліз, збірка №68](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build68). **Не перевірено на роутері.** Прошивайте лише за наявності способу відновлення.
- **Xiaomi Mi 4** — є конфігурація пакетів. Стабільного релізу поки немає.
- **Інші плати** — [довідкові профілі upstream](reference/boards). Допуск до основної збірки визначає [boards.json](boards.json).

[Встановити або оновити WR1200JS](docs/BUILD-SYSTEM.md#install-wr1200js) · [Зібрати у своєму форку](docs/BUILD-SYSTEM.md#build-in-a-fork) · [Налаштувати роутер і служби](docs/setup/WR1200JS.md)

## Як вибрати профіль WR1200JS

- **Standard** — Classic, основна й гостьова Wi-Fi, без ізольованої IoT і CAKE/SQM.
- **SQM** — Classic з CAKE/SQM для керування чергами трафіку. Заводський стан OFF. Ізольована IoT відсутня.
- **IoT** — Classic з окремою мережею 2,4 ГГц для IoT-пристроїв (`ra2`), без CAKE/SQM. [Інструкція українською](docs/WR1200JS-RA2-USER-GUIDE-UK.md) · [English guide](docs/WR1200JS-RA2-USER-GUIDE-EN.md)

## Основні можливості WR1200JS

- **Band Steering** — допомагає сумісним клієнтам вибирати між 2,4 і 5 ГГц. За замовчуванням вимкнено.
- **Вибір фізичного WAN-порту** — підключення провайдера можна перенести зі штатного WAN на будь-який LAN-порт.
- **VPN** — WireGuard і AmneziaWG, окремий сервер WG2, експорт клієнтських профілів у файл або QR-код. Також доступні ZeroTier та IPsec.
- **DNS і мережеві служби** — Stubby, DNS over HTTPS, Zapret2 та підтримка USB/IP.
- **Classic WebUI** — оновлена інструкція прошивання, QR-коди Wi-Fi та індикатор стану `ra2` в IoT-профілі.

[Налаштування роутера й служб](docs/setup/WR1200JS.md)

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
- **Interface languages:** Ukrainian and Russian translations.

## Sources and offline builds

Source revisions and archive hashes are recorded in [sources.lock.json](sources.lock.json). The offline seeder verified five direct and twelve nested source archives with a fresh cache. ZeroTier source preparation passed from its pinned Git archive in an isolated network namespace. A complete firmware build with networking disabled is still unverified.

See [project scope](docs/PROJECT-DELIVERY-SCOPE.md) for remaining work. Upstream licenses apply to their respective components.
