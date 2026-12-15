# Padavan 4.4.198

Padavan firmware for **YOUHUA WR1200JS**, based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e), with selected components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). Original project: [Padavan / rt-n56u](https://bitbucket.org/padavan/rt-n56u).

## Образи WR1200JS

- **Standard:** Classic, основна й гостьова Wi-Fi, без ізольованої IoT та CAKE/SQM.
- **SQM:** Classic з CAKE/SQM, заводський стан OFF, без ізольованої IoT.
- **IoT:** Classic з ізольованою мережею 2,4 ГГц (ra2), без CAKE/SQM. Профіль проходить фізичне приймання.

## Що змінилося

[Журнал змін](CHANGELOG.md) містить зміни поточного пакета та статус перевірок.

- У Classic оновлено інструкцію прошивання й футер. Для IoT-профілю верхня панель показує стан ra2 за даними роутера.
- Сторінка IoT керує станом мережі, SSID, паролем і параметрами окремої підмережі. На #1696 підтверджено збереження ON та OFF після перезавантаження. Після редагування SSID і пароля відтворено збій відновлення радіо 2,4 ГГц. [Технічний звіт](docs/runtime/WR1200JS-1696-RA2-ACCEPTANCE.md)
- [Посібник роутера й служб](docs/setup/WR1200JS.md) · [Інструкція ra2 українською](docs/WR1200JS-RA2-USER-GUIDE-UK.md) · [English ra2 guide](docs/WR1200JS-RA2-USER-GUIDE-EN.md)

## Working on this repository

Start with [docs/AGENT-BOOTSTRAP.md](docs/AGENT-BOOTSTRAP.md). It records the
approved goal, the agent roles, the current verified and unverified state, the
environment quirks of the development machine and the first checks to run.

## Навігація проєктом

- [Індекс документації](docs/README.md)
- [Карта репозиторію](docs/REPOSITORY-STRUCTURE.md)
- [Правила внесення змін](CONTRIBUTING.md)
- [Поточний статус](PROJECT_STATUS.md) і [передача роботи](CODEX_HANDOFF.md)

## Selected packages and features

The [WR1200JS configuration](configs.build/wr1200js.config) enables:

- **VPN and networking:** WireGuard, AmneziaWG, ZeroTier, strongSwan/IPsec, EoIP, Shadowsocks local/redir, Zapret2, TPROXY, IPSet, QoS, IMQ, IFB, SFE and FQ-CoDel.
- **DNS and TLS:** Stubby, DoH proxy, Privoxy, OpenSSL 3.5, curl, QUIC support, HTTPS administration and DDNS over TLS.
- **Administration and tools:** Dropbear SSH, WPA supplicant, iPerf3, tcpdump, socat, ndisc6/rdisc6, Lua, vlmcsd and QR encoding.
- **USB and storage:** USBIP, USB printer sharing, HID, NTFS-3G, filesystem tools and zram.
- **Wi-Fi and interface:** Band Steering integration (off by default), local Wi-Fi QR previews, vendor logo, Ukrainian and Russian translations.

Commented options are excluded. The standard WR1200JS profile excludes CAKE/SQM and isolated IoT. A separate opt-in SQM candidate is available with factory runtime OFF. TOR and legacy ZAPRET remain excluded. Package selection and successful compilation do not prove device operation; see the [release baseline](docs/WR1200JS-RELEASE-BASELINE.md) for acceptance status.

## Build and download

**Actions → WR1200JS three-image bundle** збирає три образи з одного коміту й пакує їх в один ZIP із контрольними сумами. [Перевірений запуск CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49517310030)

**Build selected router firmware** доступний для ручної збірки окремого профілю. Спільний реліз публікується після фізичного приймання IoT.

WR1200JS is the active target. Mi Mini and Mi 4 profiles are pending; other boards are available as [upstream references](reference/boards).

## Sources and offline builds

Source revisions are recorded in [sources.lock.json](sources.lock.json). Complete offline source preservation and a verified WSL 2 build command are final project deliverables; the offline instructions will be added here after verification.

See [project scope](docs/PROJECT-DELIVERY-SCOPE.md) for remaining work. Upstream licenses apply to their respective components.
