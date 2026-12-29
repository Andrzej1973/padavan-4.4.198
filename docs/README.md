# Документація Padavan

## Поточний стан — 2026-12-29

У Builder зареєстровано 16 build-enabled моделей на Linux 4.4.302. Це означає доступність вибору профілю та програмної збірки, а не автоматичне приймання на фізичному пристрої. Поточні рішення й рівні доказів ведуться в [стані проєкту](PROJECT-STATUS.md), повний перелік — в [архітектурі профілів плат](BOARD-PROFILE-ARCHITECTURE.md). Для Xiaomi Mi Router 4C окремо перевіряйте [статус порту](MI-4C-PORT.md) і [обмеження Breed](MI-4C-BREED.md).

- [WebUI — збережений стан, макети й призупинення](webui/README.md)

## Користування роутером

- [Налаштування WR1200JS і служб](setup/WR1200JS.md)
- [IoT ra2 українською](WR1200JS-RA2-USER-GUIDE-UK.md) · [IoT ra2 in English](WR1200JS-RA2-USER-GUIDE-EN.md)
- [Фізична перевірка IoT на #1696](runtime/WR1200JS-1696-RA2-ACCEPTANCE.md)

## Почати тут

- [Карта репозиторію](REPOSITORY-STRUCTURE.md)
- [Архітектура і межі компонентів](REPOSITORY-ARCHITECTURE.md)
- [Архітектура профілів плат](BOARD-PROFILE-ARCHITECTURE.md)
- [Стратегічний план модернізації (історичний baseline 2026-11-23)](PADAVAN-NG-TRANSFORMATION-PLAN.md)
- [Звіт про завершений repository audit](REPOSITORY-MIGRATION-REPORT.md)
- [Стан проєкту, рішення та історичні звіти](PROJECT-STATUS.md)
- [Звірка оновлень WR1200JS з портами реципієнтів](WR1200JS-RECIPIENT-UPDATE-AUDIT-2026-12-23.md)
- [Журнал змін Padavan Classic](history/CHANGELOG.md)
- [Історія CI #588–#595 і виправлення номерів](history/WR1200JS-CI-588-595-SESSION-2026-10-25.md)
- [Правила внесення змін](../.github/CONTRIBUTING.md)

## Довідники плат і збірки

- [Усі 16 плат у Builder: профілі, статус і межі апаратного приймання](BOARD-PROFILE-ARCHITECTURE.md)
- [Поточний каталог конфігурацій профілів](ROUTER-PROFILES.md)

## Збірка й доставка

- [Xiaomi Mi Router 4C — порт і рівень CI-перевірки](MI-4C-PORT.md) · [окремі нотатки Breed](MI-4C-BREED.md)
- [Система збірки та toolchain](BUILD-SYSTEM.md)
- [Розробка, портування та пакування firmware](FIRMWARE-DEVELOPMENT-AND-PORTING.md)
- [Черга майбутніх кандидатів і 41 donor-профіль для дослідження](POTENTIAL-FIRMWARE-RECIPIENTS.md)
- [Аудит джерел TOTOLINK A3004NS](A3004NS-PORT.md)
- [Порт Xiaomi Mi Mini](MI-MINI-PORT.md) і плати з тим самим чипом MT7620: [Lenovo Newifi Mini](NEWIFI-MINI-PORT.md), [Xiaomi Mi Router 3](MI-3-PORT.md), [Xiaomi Mi Router 3 з SPI-пам'яттю](MI-3-SPI-PORT.md)
- [Порт ASUS RT-N56U A1](RT-N56U-A1-PORT.md) на RT3883 та [оцінка перед портом](RT-N56U-A1-ASSESSMENT.md)
- [Погоджений обсяг і порядок робіт](PROJECT-DELIVERY-SCOPE.md)
- [Контракт завантаження образу](FINAL-DOWNLOAD-CONTRACT.md)
- [Зафіксовані джерела](../.internal/firmware/dependencies/sources.lock.json)
- [Аудит ліцензій залежностей](DEPENDENCY-LICENSE-AUDIT.md)

## Поточна розробка

- [IoT: реалізація, кандидати та межі перевірок](IOT-WIFI-IMPLEMENTATION-CONTRACT.md)
- [Dropbear CVE-2026-159627: permitlisten і Unix stream forwarding](evidence/DROPBEAR-CVE-2026-159627-2026-12-28.md)
- [План runtime-приймання](status/WR1200JS-RUNTIME-ACCEPTANCE-PLAN.md)
- [Докази перевірок](evidence/)
- [Компіляція ізольованого IoT-кандидата у #595](evidence/WR1200JS-IOT-V39-CI-595-TARGET-COMPILE-2026-10-25.md)
- [Історичні спостереження пристрою](runtime/)
- [Архів документації](archive/)

Найновіший датований checkpoint уточнює старі записи. Перед дією звіряйте
документи з Git і кодом. Не вважайте архівні звіти поточним станом роутера.
