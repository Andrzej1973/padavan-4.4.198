# Стан проєкту

## Перший пріоритет — Xiaomi Mi Router 4C (R4CM), окремий образ Breed

[Issue #178](https://github.com/Andrzej1973/padavan-classic-builder/issues/178)
веде окремий варіант Padavan Classic на Linux 4.4.302 для Breed. Чинний
`mi-4c` залишається профілем штатного завантажувача. Після встановлення
точної карти запису Breed потрібні окремий селектор Builder, однозначні
імена та manifest, перевірки формату і розміру, а також приймання на R4CM.
Поточні докази походження завантажувачів і межі перевірок описано в
[нотатках Breed для Mi 4C](MI-4C-BREED.md).

## Повна збірка 17 плат

[Запуск №54](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642)
виконано з `main` на одному SHA
`e36a656d34a761ccee587c2c5d20187de38d68c2` з `rebuild_all=true`.
Усі 17 плат пройшли збірку та пакування; фінальний ZIP і маніфест
успішні. Із 94 завдань 78 завершилися успішно, 16 штатно пропущено,
невдалих завдань немає. Маніфест містить записи для всіх 17 плат.
[Звіт запуску](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642)
містить артефакти `router-firmware-bundle` та
`router-firmware-bundle-manifest`.

| Профілі, що пройшли CI | Builder ID |
| --- | --- |
| Standard, SQM, IoT | `wr1200js`, `mi-4`, `rt-ac1200gu`, `snr-me1`, `mi-r3gv2`, `mi-r3g`, `newifi`, `newifi3`, `a3004ns`, `rt-n56ub1` |
| Standard, SQM | `mi-mini`, `newifi-mini`, `mi-3-spi`, `mi-3`, `mi-4c` |
| Standard | `rt-n56u` |
| Standard, Performance | `archer-c20-v4` |

- **Збірка в CI.** Усі 43 профілі в таблиці пройшли свої завдання збірки та перевірки образів. Обидва профілі Archer C20 v4 пройшли після [PR #238](https://github.com/Andrzej1973/padavan-classic-builder/pull/238). Попередній збій, пов'язаний із `CONFIG_MTD_SPLIT_TPLINK_FW`, більше не блокує цей запуск.
- **ZIP і маніфест.** Усі 17 завдань пакування плат і фінальне завдання `bundle` пройшли. Результати стосуються SHA запуску №54.
- **QEMU.** Для всього комплекту №54 запуск готових образів в емуляторі не підтверджено. Окремий [тест Archer C20 v4](ARCHER-C20-V4-PORT.md) перевіряв запуск `nfqws2` із пакованих образів у QEMU.
- **Фізичний роутер.** Для комплекту №54 фізичне приймання не зафіксовано. Окремі результати попередніх версій, зокрема WR1200JS №56, наведено нижче.


## Обсяг підтримки

Ціль Padavan Classic Builder — підтримувати **всі моделі та апаратні ревізії роутерів, для яких коли-небудь випускалася прошивка Padavan**. Проєкт не обмежує майбутню підтримку конкретним виробником, сімейством SoC, платформою або поточним переліком плат у Builder.

Це загальна межа охоплення проєкту, а не твердження, що кожна історична модель уже має готову прошивку. Для кожної моделі окремо перевіряються апаратна ревізія, джерела, завантажувач, пам'ять, драйвери та можливість безпечного портування. Модель, якої ще немає в реєстрі, залишається в цільовому охопленні, але не вважається готовою до збірки чи встановлення.

Фактична кількість плат, їхня доступність у Builder і машинозчитуваний статус підтримки визначаються **виключно** канонічним [реєстром boards.json](../.internal/firmware/boards/boards.json). Поле build_enabled визначає доступність у Builder; поле status описує поточний рівень доказів. Збірка в CI не дорівнює фізичному прийманню пристрою.

<!-- BEGIN GENERATED BOARD REGISTRY SUMMARY -->
**Registry snapshot:** 19 registered; 19 build-enabled; 0 not build-enabled; 0 in development.

Detailed models, profiles and exact status values are shown in the [Builder board table](../README.md). The machine-readable source is [boards.json](../.internal/firmware/boards/boards.json).
<!-- END GENERATED BOARD REGISTRY SUMMARY -->

## Прошивки та перевірки

### Попередні запуски та перевірка ручних конфігурацій

[Успішний пакет №52553998403](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52553998403)
зібрано на ревізії `1987503fef0f0f12f6f2f4e8d27a628b75b53b3c`.
У завантаженому маніфесті 16 плат. Archer C20 v4 у ньому відсутній,
тому цей пакет не підтверджує збірку чинного каталогу з 17 плат.

На ревізії `882f2a28e12d6002833a2e9b5dc2eab0c68d1722` запущено
[повну збірку всіх 17 допущених плат](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52818816247)
з `rebuild_all=true`. Попередня спільна збірка №52613102297 мала
невдалий етап планування Mi Router 4C. Опубліковані з того запуску
ZIP WR1200JS №59 та Mi Mini №104 є окремими пакетами цих плат.
Їхні SHA-256 у GitHub Releases збігаються зі значеннями нижче.

Після [PR #217](https://github.com/Andrzej1973/padavan-classic-builder/pull/217)
запущено окремі [WR1200JS](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52818931773),
[Mi Mini](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52818938336)
і [Mi Router 4C](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52818945248)
з профілем All та файлом `example-disable-iperf3.config`. Для приймання
перевірити кожен ZIP, контрольні суми, маніфест, відсутність iPerf3 і
відповідність звітів про ручну конфігурацію фактичним образам.
Mi Mini зупинився на етапі збирання й перевірки обох образів. Mi Router 4C зупинився на KeyError image_format у підготовці userspace для обох профілів. Для цих запусків немає готового ZIP Builder.
[PR #224](https://github.com/Andrzej1973/padavan-classic-builder/pull/224)
повертає явний формат TRX у запис Mi Router 4C.
[PR #225](https://github.com/Andrzej1973/padavan-classic-builder/pull/225)
передає перевірці iPerf3 запитаний конфіг профілю з ручними змінами.
Повторні запуски [Mi Router 4C](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52828763230)
і [Mi Mini](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52828767826)
використовують шлях від кореня репозиторію
`.internal/firmware/boards/custom/example-disable-iperf3.config`.

У повній збірці №52818816247 усі три завдання WR1200JS зупинилися на
передкомпіляційній перевірці: тестові файли пакувальника не містили
`firmware-requested.config` і супровідних звітів. [PR #221](https://github.com/Andrzej1973/padavan-classic-builder/pull/221)
додає ці файли до тестових наборів. Локальний тест обох пакувальників
пройшов. [Повторна збірка з ручним конфігом](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52819556811)
на SHA `46da02c4d887e553972051c5e529070015232d45` пройшла для Standard, SQM та IoT. У завантаженому ZIP перевірено три TRX, усі записи SHA256SUMS і вимкнений iPerf3 в усіх трьох ефективних конфігураціях. Тоді повний пакет 17 плат ще потребував нового запуску. Це було закрито успішним [запуском №54](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) з усіма 17 платами; деталі наведено на початку документа.
У запуску №52818816247 зупинилися 43 завдання профілів: три WR1200JS
на передкомпіляційній перевірці, два Mi Router 4C під час підготовки
та 38 інших профілів на етапі збирання й перевірки. В артефакті
A3004NS Standard підтверджено ту саму невідповідність контрольної
суми запитаного конфігу, яку виправляє PR #225.

Після усунення перезапису запитаного конфігу й узгодження селектора
дискових утиліт запущено [Mi Mini](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52834291660)
і [Mi Router 4C](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52834540972).

[Mi Router 4C №52839207409](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52839207409)
пройшов з ручним конфігом. У ZIP перевірено маніфест, контрольні суми
і по одному TRX для Standard та SQM. iPerf3 вимкнено в обох ефективних конфігах.
PR #224 злито. У Mi Mini №52837234548 обидва профілі пройшли перевірки образів,
але пакувальник зупинився через відсутнє поле image_format у рецепті.
Спільний адаптер у PR #225 тепер задає стандартний uImage, коли формат
не вказано. [Повторний запуск Mi Mini](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52888468433).
[PR #222](https://github.com/Andrzej1973/padavan-classic-builder/pull/222)
виносить маніфест, контрольні суми й звіти ручних збірок в окремий
артефакт. У ZIP залишаються прошивки, ефективні конфіги, інструкції та
обов'язкові ліцензійні повідомлення.


[WR1200JS №60](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52118250327) успішно
зібрано в профілях Standard, SQM та IoT. SHA-256 трьох TRX звірено з
маніфестом ZIP. Підтримку Quectel і автоматичний резерв WAN → USB → WAN
злито в `main` комітом `33c3c02b9c`. Пакет збережено локально.
[WR1200JS №61](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52122392613) пройшов
CI для тих самих трьох профілів. SHA-256 трьох TRX звірено із ZIP.
Автоматичне повернення на один дротовий PPPoE-канал увійшло в
`main` комітом `97c0d42d27`. Пакет збережено локально.
[USB-модеми та резервування](evidence/USB-CELLULAR-SUPPORT.md)

WR1200JS №56 частково перевірено на фізичному роутері. Підтверджено
запуск Linux 4.4.302, Classic WebUI та вихід в інтернет через повний
IPv4-тунель WG2 після налаштування. Повне приймання всіх профілів, USB
і MiniUPnPd ще відкрите.

**Чинне ядро Builder — Linux 4.4.302.** Усі записи з build_enabled: true у [канонічному реєстрі](../.internal/firmware/boards/boards.json) вибирають цю версію. Повний перелік плат і їхні статуси показано в [таблиці Builder](../README.md). Останні
два переходи — [Mi Router 3 SPI](MI-3-SPI-PORT.md) і
[Mi Router 3 NAND](MI-3-PORT.md). Для обох зібрано та перевірено
Standard і SQM у CI. Фізичне тестування цих портів залишається відкритим.
[Рецепт перенесення ядра](../.internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md)

- **Загальне правило toolchain.** Усі firmware workflow та пакувальники тепер вимагають архів із [toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v1), SHA-256 `96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f`. Старі Release сторінки toolchain видалені. Їхні Git-теги та датовані докази залишені в історії.
- **YOUHUA WR1200JS.** Опубліковано [реліз №56](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/wr1200js-classic-build56) з ядром Linux 4.4.302 з ревізії `59dd5c7e480e648f2fb9ca47ac09fb5f0aa5fcad`: Standard, SQM та IoT, збірка [№51812155108](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51812155108). [Докази й межі перевірок](evidence/LINUX-4.4.302-2026-12-25.md). [Реліз №55](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/wr1200js-classic-build55) з ядром 4.4.198 залишено для повернення; його тег стоїть на першій ревізії `8d87c421`, а ZIP зібрано з `c57390cd`. Порт USB, FAT, exFAT, ext4 і FUSE увімкнено. Повного приймання образів цього релізу ще немає. Окремий знеособлений [runtime-знімок від 2 січня 2027 року](evidence/WR1200JS-RUNTIME-2027-01-02.md) підтверджує запуск `4.4.46.9-56_59dd5c7e` і частину стану одного WR1200JS, але не приймає профілі Standard, SQM та IoT окремо. Реліз №39 без USB видалено 24 грудня 2026 року. Роботу USB на роутері ще треба підтвердити. Фізичне приймання IoT зараховано за [№1704](iot/WR1200JS-IOT-RESTART-GAPS.md). Межі перевірок і дії після змін ra2 описані в [релізній політиці](WR1200JS-RELEASE-BASELINE.md) та [посібнику користувача](WR1200JS-RA2-USER-GUIDE-UK.md).
- **Xiaomi Mi WiFi Mini (R1CM).** Опубліковано [реліз №101](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build101) з ядром Linux 4.4.302 з ревізії `59dd5c7e480e648f2fb9ca47ac09fb5f0aa5fcad`: Standard і SQM, збірка [№51812158370](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51812158370). [Докази й межі перевірок](evidence/LINUX-4.4.302-2026-12-25.md). [Реліз №100](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build100) з ядром 4.4.198 залишено для повернення; його тег стоїть на першій ревізії `9c2e5189`, а ZIP зібрано з `c57390cd`. Плату переведено на рецепт WR1200JS: працездатне NAT, кнопки, живлення USB, режими репітера й роутера. Образи цього релізу на роутері не перевірено. Попередні релізи №68 і №92 видалено 24 грудня 2026 року. [Стан порту](MI-MINI-PORT.md).
- **Newifi Mini, Xiaomi Mi Router 3 SPI та Mi Router 3 NAND.** Нові порти на MT7620A поверх порту Mi Mini: Standard і SQM зібрано й перевірено. Для Mi 3 NAND перенесено драйвер пам'яті з прошивки 3.4. На обладнанні не тестовано. [Newifi Mini](NEWIFI-MINI-PORT.md) · [Mi 3 SPI](MI-3-SPI-PORT.md) · [Mi 3 NAND](MI-3-PORT.md) · [Розміри й SHA-256](evidence/RECIPIENT-BOARDS-2026-12-25.md).
- **Шість плат MT7621 з USB.** Mi R3G, Newifi D1, Newifi D2, A3004NS, SNR-CPE-ME1 і RT-AC1200GU повторно зібрано зі спільним USB-ремонтом: усі 18 образів успішні. [Розміри й SHA-256](evidence/RECIPIENT-BOARDS-2026-12-25.md).
- **Сім плат MT7621 за рецептом WR1200JS.** Xiaomi Mi Router 4, ASUS RT-AC1200GU, Xiaomi Mi Router 3G v2, Xiaomi Mi Router 3G, Newifi D1, Newifi D2 і TOTOLINK A3004NS: run [№51631716220](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51631716220) на `75f7797bdd5788fdb9ebd6462bd744e554b1233c` зібрав Standard, SQM та IoT, усі 21 збірка успішна. На обладнанні жодну з цих плат не тестовано. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md).
- **SNR-CPE-ME1.** Переведено на рецепт WR1200JS. Run [№51646961856](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51646961856) на `974dcd91025948f2b765ee788a06351ded31595d` зібрав Standard, SQM та IoT. Виправлено MAC і ліміт клієнтів 5 ГГц та живлення USB. На обладнанні порт не тестувався. [Стан порту](SNR-ME1-PORT.md).

**Збірки та пакування.** [Padavan Classic Builder](../.github/workflows/padavan-classic-builder.yml) запускається вручну для вибраної моделі й профілю. [Router firmware bundle](../.github/workflows/router-firmware-bundle.yml) запускається вручну з `main`. Для повної перебудови всіх допущених плат виберіть `rebuild_all=true`. Готові пакети та маніфест доступні в GitHub Actions Artifacts відповідного запуску. Посилання на історичні релізи нижче залишено для відтворюваності й порівняння.

**Ручна конфігурація Builder.** До приймання реорганізації входить збірка з
ручними змінами конфігу вибраної плати. Перевірки мають спиратися на
ефективну конфігурацію обраного профілю. Поточна перевірка паритету
реципієнтів відхиляє частину таких змін. Вимоги й критерії приймання
зафіксовано в [контракті ручної збірки](BUILD-SYSTEM.md#manually-edited-board-configurations).

**Спільна збірка 25 грудня 2026 року.** Run [№51794147813](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51794147813) на `main` `c57390cd7ebfd5ed16f1b757cb25526b19d084d2` успішно зібрав і запакував усі тринадцять плат, зокрема SNR-CPE-ME1 №103. Actions artifact доступний до 28 грудня 2026 року. MiniUPnPd 2.3.14 є в усіх образах; проброс портів на роутері не перевірено. [Контрольні суми](evidence/BUNDLE-2026-12-25.md).

**Перевірка ручного bundle #43.** Run [№51606102163](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51606102163) на `main` SHA `e069f02921055d43da53232da66d9a07439858d1` завершився помилкою загального агрегатора. Збої MI Mini, MI-4, SNR і WR1200JS описані вище. ASUS RT-AC1200GU та Xiaomi Mi Router 3G v2 зібрали й запакували всі три профілі. Спільний `router-firmware-bundle` Artifact не створився, бо дочірні jobs інших плат завершилися помилкою. Зміни виправлень очікують злиття в `main`, після цього потрібен новий ручний bundle.

**Nilabsent upstream updates.** Останній [запуск №52238756970](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52238756970) завершився успішно. Нових відкритих сповіщень немає. Сповіщення [№80](https://github.com/Andrzej1973/padavan-classic-builder/issues/80) від 25 грудня 2026 року (`3e257a83`) додає `autoreconf` до збірки libnfnetlink. Для WR1200JS і реципієнтів зміна не потрібна: у нас цю бібліотеку компілює лише рецепт Zapret2, без `configure`. [Звірка змін Nilabsent з WR1200JS](evidence/MT7621-RECIPIENTS-2026-12-24.md#звірка-wr1200js-з-nilabsent).

**Звірка WR1200JS і реципієнтів.** Локальні workflow-перевірки відстежують версії служб у final ROMFS, HTTP/3/PCRE2 за активною конфігурацією та 802.11v для відповідних радіодрайверів. Усі три SNR профілі пройшли WNM image gate в run №51446795653; runtime/roaming на фізичному роутері не підтверджено. Результат наступного повного пакування наведено в розділі «Повна збірка 17 плат». [Детальний аудит](WR1200JS-RECIPIENT-UPDATE-AUDIT-2026-12-23.md).

**Перевірка run #51350452872.** WR1200JS SQM зупинився у передкомпіляційній перевірці через тимчасово активний SQM selector у робочій копії профілю. Тест aggregate-release намагався валідовувати робочий конфіг як Standard. Він тепер читає каталог плат без повторної перевірки профілю. Пакування R4 не знаходило TRX через вкладений каталог `firmware-image`; пакувальник тепер читає payload з цього каталогу. Локальні перевірки для обох виправлень пройшли.

**ASUS RT-N56U B1.** Ручний [запуск Builder №52220155482](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52220155482) на ревізії `d652db9d1d93b43d93b5b13a2938d898dbf00773` створив `RT-N56UB1-Classic-All-build5.zip` із Standard, SQM та IoT. Локально звірено всі 53 записи в `SHA256SUMS` і спільну ревізію в маніфесті. SHA-256 ZIP — `cc6a6040be834034dc1da72957c9db35003796aba96bc12d345c647a80745f85`. На обладнанні не тестовано.

## Приймання на обладнанні та наступні плати

- **Xiaomi Mi Router 4C (MT7628AN) — CI image-verified для Standard і SQM, stock Xiaomi bootloader only.** Плату включено до Builder після повної збірки та image/ZIP-перевірок у run [#52545444969](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545444969) на `5413eecab45525369f69fff84aa14cd730d1433c`. Розміри TRX: Standard — 11 227 162 байти; SQM — 11 262 104 байти; ліміт — 15 007 744. **На фізичному роутері не тестовано. Breed-сумісного образу немає**: збережений DTB-кандидат не є образом для прошивання, а наданий Breed-файл має зсуви Mi Router 4A. До окремої перевірки R4CM bootloader використовувати лише штатний Xiaomi bootloader; не записувати ці образи через Breed. [Порт і докази](MI-4C-PORT.md) · [Breed](MI-4C-BREED.md) · [Issue #178](https://github.com/Andrzej1973/padavan-classic-builder/issues/178).

- **TP-Link Archer C20 v4 (MT7628AN) — допущено до Builder, фізичне приймання очікується.** Builder ID `archer-c20-v4`, продукт `TL_C20-V4`, recipe `recipient`, профілі Standard (`-Os`) і Performance (`-O2`). Обидва образи та пакет повторно пройшли перевірки у повній [збірці №54](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) на `e36a656d34a761ccee587c2c5d20187de38d68c2`. В артефакті плати перевірено `TL_C20-V4-Classic-build4-untested.zip` (27 955 431 байт, SHA-256 `3790d1f77f2e19ecaf2f382e0fac57ec6e9fca4b4aa839b7dbb8ff5dea69bccc`). Попередній детальний аудит розмірів і вмісту `tp_recovery.bin` зафіксовано в [run №52599537655](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52599537655). Служби в обох профілях однакові, Band Steering включено й типово вимкнено. **На фізичному роутері не тестовано**; образи призначені лише для заводського завантажувача TP-Link v4, образу для Breed немає. [Порт і докази](ARCHER-C20-V4-PORT.md) · [Issue #185](https://github.com/Andrzej1973/padavan-classic-builder/issues/185).

- **ASUS RT-N14U (MT7620N, лише 2,4 ГГц) — порт підготовлено, на роутері не тестовано.** Builder ID `rt-n14u`, профілі Standard і SQM. [Порт і докази](RT-N14U-PORT.md).

- **MAC-адреси портів перевірено для всіх плат.** У Newifi D1 LAN і WAN мали однакову адресу з Factory `0xE006`; LAN тепер читається з `0xE000`. Підготовка кожної плати перевіряє ці адреси (`tools/recipient/check-mac.py`).

- **Phicomm K2P A1/A2 (MT7621, MT7615D) — порт підготовлено, на роутері не тестовано.** Builder ID `k2p`, профілі Standard і SQM, лише для карти flash заводського завантажувача (прошивка з `0xA0000`). Порядок гнізд LAN і встановлення через заводський завантажувач не підтверджені. [Порт і докази](K2P-PORT.md).

- **TP-Link TL-WR840N v4 — дослідження, без збірки в Builder.** Перевірено офіційний GPL-архів TP-Link (226 711 205 байтів, SHA-256 `b2542a0e1ac4c10357e924b5b8029d1c38ea3fafb728b747b45f03998cdcf8ba`): у ньому є OEM `rt2860v2` для Linux 2.6.36 і vendor U-Boot із `WR840NV4_config`. Відповідність Wi-Fi дерева модулю `mt_wifi.ko` не встановлена; джерело містить notice про попередню письмову згоду на зміни. Конфіг U-Boot не задає розмір 8 MiB та захищені ділянки Config/Factory; аналіз `erase linux` показує можливе стирання до кінця SPI, якщо використати його як є. Тому рецепт U-Boot не доданий, образу й CI-збірки немає. [Технічний стан порту](TL-WR840N-V4-PORT.md) · [U-Boot Builder](BUILD-U-BOOT.md).

**Zapret2 не запускався (виправлено 29 грудня 2026 року).** `nfqws2` в образах зібрано з Lua 5.1, а `zapret-lib.lua` закріпленої версії використовує `goto`, якого в Lua 5.1 немає, тому програма завершувалась одразу після старту. Помилку підтверджено на образах TP-Link Archer C20 v4, WR1200JS №56 і Xiaomi Mi Mini №101; той самий файл мають усі плати каталогу, тому для робочого Zapret2 їх треба перезібрати. Джерело виправлено, зміну записано в маніфесті. На роутері не тестовано. [Опис і докази](ZAPRET2-SOURCE-BASE.md).

**Релізи 29 грудня 2026 року.** За прямою вказівкою Дарії опубліковано [WR1200JS №59](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/wr1200js-classic-build59) і [Xiaomi Mi Mini №104](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build104) з ревізії `c3764a41e0fd1bdab30f5d6b3cc196445836604c`, [збірка №52613102297](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52613102297). Головна зміна — виправлений Zapret2: `nfqws2` з усіх п'яти образів стартує в QEMU з кожною вбудованою стратегією, у №56 і №101 не стартував із жодною. SHA-256 ZIP: WR1200JS `768cf0b4b7c71fbb8f02e70a938708af5ca7b443b8ed31c23e08c512df599548`, Mi Mini `cdb28d1b99b48c02f05765a9bf57803e1c688289de97e9a5065014e21de4b354`. **На роутерах не тестовано.** Релізи №56 і №101 залишено. У тому самому запуску зібрано ще 13 плат; Xiaomi 4C зупинив випадковий збій тесту, а не помилка прошивки.

[Аудит документації та черга дев’яти моделей](POTENTIAL-FIRMWARE-RECIPIENTS.md).

- **ASUS RT-N56U A1.** Порт на Linux 4.4.302 зібрано й перевірено в CI, на обладнанні не тестовано. Run [№52164896204](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52164896204) на `35a6c8d33052b716442e19edc63734965ad864d2`: один профіль Standard, 7 219 093 байти за межі 7 929 856. Склад скорочено за рішенням Дарії (варіант B): Classic, Band Steering, Privoxy, USB-модеми, WireGuard та AmneziaWG, без OpenSSL і служб, які від неї залежать. Відкрито: приймання на роутері та перегляд сторінок у широкому й вузькому вікні. [Порт](RT-N56U-A1-PORT.md) · [Оцінка](RT-N56U-A1-ASSESSMENT.md) · [Issue #113](https://github.com/Andrzej1973/padavan-classic-builder/issues/113).

## Збірка й робочі копії

- [Система збірки](BUILD-SYSTEM.md) описує каталог плат, рецепти, нумерацію та артефакти. [Спільна збірка після PR №43](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/50619520376) завершилася успішно для WR1200JS і Mi Mini.
- Над репозиторієм працюють власник і Дарія. Дарія користується власним комп’ютером. Спільні зміни передаються через GitHub. Перед редагуванням звірити гілку, HEAD, стан робочої копії та PR. Після завершення зафіксувати результат, перевірки, відкриті питання й наступний крок. [Правила репозиторію](../AGENTS.md) · [Внесення змін](../.github/CONTRIBUTING.md).

## Історичні записи

Застарілі діагностичні звіти за жовтень і листопад 2026 року доступні в [архівному зрізі Git](https://github.com/Andrzej1973/padavan-classic-builder/tree/25dc4257eb2cbab9171d34a12ca9ebe6d0d45331/docs/evidence).

Попередні журнали збережено в Git разом із датованими спостереженнями й результатами перевірок. Для поточного стану використовуйте цей документ і відповідні звіти.

- [Журнал стану](https://github.com/Andrzej1973/padavan-classic-builder/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/PROJECT_STATUS.md)
- [Журнал передачі роботи](https://github.com/Andrzej1973/padavan-classic-builder/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/CODEX_HANDOFF.md)
- [Попередні правила координації](https://github.com/Andrzej1973/padavan-classic-builder/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/AGENT-HANDOFF-RULES-SOL-DEEPSEEK.md)
- [Історія координації](https://github.com/Andrzej1973/padavan-classic-builder/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/EXECUTION-ROLE.md)
- [Попередня стартова інструкція](https://github.com/Andrzej1973/padavan-classic-builder/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/AGENT-BOOTSTRAP.md)
