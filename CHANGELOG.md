# Журнал змін Padavan 4.4.198

## 2026-12-20 — Xiaomi Mi Router 4 (R4) і Xiaomi Mi WiFi Mini (R1CM)

- **Xiaomi R4, build #102 (historical).** Its prerelease page was removed. The current SSP-based three-profile package and Band Steering image checks are being rebuilt through the main router bundle. Not tested on hardware.
- [Mi Mini №92](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build92): автоматичний вибір діапазону репітера, Band Steering, USB/IP і WireGuard/AmneziaWG. На обладнанні не тестувався.

## 2026-12-19 — Xiaomi Mi Mini (R1CM), збірка №68: попередній реліз

**Не перевірено на фізичному роутері.** Образ пройшов лише збірку й автоматичні перевірки CI. Встановлення з Padavan 3.4 і відновлення не перевірені.
[Попередній реліз](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build68) · [Збірка №68](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50501070872)

- Classic, режими роутер, точка доступу й репітер 2,4 ↔ 5 ГГц, вибір WAN-порту, друк RAW і LPR.
- 802.11k/v/r лише на 5 ГГц, заводський стан — вимкнено. Драйвер 2,4 ГГц їх не підтримує.
- Band Steering немає: його підтримку обома чипами не доведено.

## 2026-12-19 — WR1200JS Classic, збірка №39: 802.11v на 5 ГГц

Опубліковано Standard, SQM та IoT з ревізії `1dad304e75` в одному ZIP. Структура пакета та сама, що в збірці №37.
[Реліз і завантаження](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39) · [Збірка №39](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50498842548)

- **802.11v (BTM) на 5 ГГц** у всіх трьох образах. Драйвер MT7612E тепер містить код 802.11v. Його вмикає наявний перемикач Classic «Увімкнути 802.11KV» на сторінці 5 ГГц, заводський стан — вимкнено. [PR #25](https://github.com/Andrzej1973/padavan-4.4.198/pull/25)
- **Перевірки.** Збірка й перевірки образу 5 ГГц пройшли для кожного профілю. Обмін кадрами BTM на роутері не перевірено.
- **Пакування.** ZIP релізу тепер збирає `tools/package-wr1200js-release.py` у workflow трьох образів. Опція `publish_release` публікує реліз із `main`.

## 2026-12-18 — WR1200JS Classic на базі №1704

Опубліковано Standard, SQM та IoT з ревізії `ff5ff54961` в одному ZIP. У папці кожного профілю поруч лежать TRX, конфігурація збірки та інструкція.
Реліз замінено [збіркою №39](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39) і видалено. · [Збірка №37](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50348976104)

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
