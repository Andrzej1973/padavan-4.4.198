# Аудит залежностей прошивки — 26 грудня 2026 року

Версії нижче належать до спільної збірки [№51794147813](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51794147813) на ревізії `c57390cd7ebfd5ed16f1b757cb25526b19d084d2`. Склад нового образу слід підтверджувати його власним звітом. [Звіт спільної збірки](BUNDLE-2026-12-25.md)

| Компонент | Версія | Результат звірки |
|---|---|---|
| OpenSSL | 3.5.10 | CVE-2026-95690 і CVE-2026-120664 охоплюють цю версію. Досяжність у прошивці потребує перевірки DTLS і політики перевірки сертифікатів у кожного застосовного споживача. Виправлення заплановані в 3.5.11 на 26 січня 2027 року. [Бюлетень OpenSSL](https://openssl-library.org/news/secadv/20261222.txt) |
| curl | 8.24.0 | У таблиці upstream немає опублікованих вразливостей для цієї версії. Залежності libcurl оцінюються окремо. [Таблиця curl](https://curl.se/docs/vuln-8.24.0.html) |
| Dropbear | 2026.95 | Upstream позначає її як останню версію. Потрібна окрема звірка бюлетенів для Dropbear і вбудованих бібліотек. [Сторінка версій](https://matt.ucc.asn.au/dropbear/README.html) |
| MiniUPnPd | 2.3.14 | Гілка 2.3.x підтримується upstream. На сторінці безпеки проєкту немає опублікованих бюлетенів. Потрібна додаткова звірка з незалежними базами CVE і локальними патчами. [Політика MiniUPnP](https://github.com/miniupnp/miniupnp/security) |

Повторна перевірка 28 грудня виявила окремий advisory CVE-2026-159627
для Dropbear 2026.90–2026.95. Умови застосовності та межі локальної
перевірки описані в [окремому звіті](DROPBEAR-CVE-2026-159627-2026-12-28.md).

Локально SHA-256 усіх чотирьох архівів збігаються з [реєстром джерел](../../.internal/firmware/dependencies/sources.lock.json). Усі шість перелічених ліцензійних файлів присутні й непорожні в архівах, зокрема окремі файли LibTomCrypt і LibTomMath у Dropbear. Для повного аудиту ще потрібно звірити ліцензії всіх компонентів і їхні відповідники в ZIP кожної плати, включно з умовами поширення, повідомленнями про авторство та наданням вихідного коду.

Для OpenSSL наступний крок — перевірити конфігурацію цільової бібліотеки й фактичних споживачів. Кандидат оновлення має зберегти ABI, HTTPS WebUI, Stubby, DoH і HTTP/3 у застосовних профілях. Перевірку джерел, цільову збірку та фізичні тести фіксувати окремо. Для решти компонентів обсяг аудиту визначають ефективні конфігурації, звіти образів і вихідний код залежностей.

## Follow-up on DNS and USB storage dependencies

All 32 recipient profile reports from run 51794147813 passed. They reported
PCRE2 10.50 and c-ares 1.34.9 in every profile. NTFS-3G 2026.11.30 passed
in 26 profiles. The three Xiaomi Mi Router 4 and three Xiaomi Mi Router
3G v2 reports record NTFS-3G disabled, consistent with these boards
having no USB port. The three WR1200JS profiles in the same run also passed for all three
components. The inspected WR1200JS build 55 ZIP matched SHA-256
`2b96da3bfd54458214ea344bea23ed58374e3572543837b04f1bbdce65ea9f42`.
This accounts for 35 firmware profiles, with PCRE2 and c-ares enabled in
35 and NTFS-3G enabled in 29. The reports identify checked ROMFS files.
The corresponding source archives match their SHA-256 entries in
[.internal/firmware/dependencies/sources.lock.json](../../.internal/firmware/dependencies/sources.lock.json).
[Run and artifacts](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51794147813)

| Dependency | Advisory review |
| --- | --- |
| PCRE2 10.50 | Upstream identifies 10.50 as the fixed release for the advisories listed in its December release notes. The image verifier checks the 8-bit shared library when DNSMasq regex is enabled. Preserved 10.49 archives cannot be used as proof for this release. [Upstream release](https://github.com/PCRE2Project/pcre2/releases/tag/pcre2-10.50) |
| c-ares 1.34.9 | CVE-2026-33630 was fixed in 1.34.7. The pinned 1.34.9 release also includes the advisories listed in the October changelog. The image verifier checks the c-ares library when DoH is enabled. [Upstream advisory](https://github.com/c-ares/c-ares/security/advisories/GHSA-6wfj-rwm7-3542) · [Upstream changelog](https://c-ares.org/changelog.html) |
| NTFS-3G 2026.11.30 | The reported upstream affected range for CVE-2026-138546 ends before 2026.11.23. The pinned release is newer. The image verifier checks NTFS-3G when USB, FUSE and the NTFS-3G package are enabled. [Debian security tracker](https://security-tracker.debian.org/tracker/CVE-2026-138546) |

This review covers the cited upstream fixes and reported runtime versions.
Physical USB mounting, other bundled versions and the remaining CVE and
license inventory still require separate evidence.
