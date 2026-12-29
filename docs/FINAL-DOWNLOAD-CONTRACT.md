# Завантаження прошивок WR1200JS

## Єдиний пакет релізу

Опубліковано [реліз №56](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build56) з ревізії `59dd5c7e48`. Файл `WR1200JS-Classic-4.4.302-build56.zip`,
SHA-256 `ded44e0f67eea03ac49f829cdd835933302ed7b24f86e700aa8e1de2029df68b`. На роутері ці образи не перевірено.
Образи створює ручний `Router firmware package bundle`. Склад ZIP:

- `Standard/` — Classic без ізольованої IoT і CAKE/SQM.
- `SQM/` — Classic із CAKE/SQM, заводський стан OFF.
- `IoT/` — Classic з ізольованою IoT ra2 без CAKE/SQM.

Кожна папка містить TRX із назвою профілю, конфігурацію збірки та інструкцію. Папка IoT також містить посібники ra2 українською й англійською. У корені ZIP є `SHA256SUMS`. Звіти збірки зберігаються в Actions. Публікуємо спільний ZIP після аудиту трьох образів. Фізичне приймання ra2 зараховано на базі №1704 згідно з [релізною політикою](WR1200JS-RELEASE-BASELINE.md). [Журнал змін і статус перевірки](../docs/history/CHANGELOG.md)

## Де збирається пакет

[Workflow трьох образів](../.github/workflows/build-wr1200js-three-images.yml) створює `WR1200JS-three-images.zip` після успіху всіх трьох завдань. Той самий запуск збирає ZIP релізу. Це робить [пакувальник релізу](../tools/package-wr1200js-release.py), і результат іде в артефакт `WR1200JS-release`. Пакувальник:
- перевіряє кожен TRX за звітом CI і ревізією;
- складає теки Standard, SQM та IoT із TRX, `.config` та `Інструкція.md` за назвами профілів, посібники ra2 і `SHA256SUMS`;
- готує текст релізу;
- фіксує час записів у ZIP, тож повторне пакування дає той самий SHA-256.

Реліз `wr1200js-classic-build<N>` публікують вручну: workflow цього не робить. [Пакувальник](../tools/package-wr1200js-three-images.py) звіряє розмір і SHA-256 кожного TRX зі звітом його завдання та перевіряє спільну повну Git-ревізію. Для Standard і SQM він також звіряє профіль CAKE/SQM зі звітом про параметри збірки. GitHub Actions також зберігає проміжні артефакти для перевірок.

[Ручний workflow](../.github/workflows/build-multiple-boards.yml) зберігає власний шлях завантаження окремого профілю.

## Історичний контракт від 4 жовтня 2026 року

Нижче збережено вимоги та спостереження для тодішнього ZIP одного профілю.


User-confirmed 2026-10-04: at project delivery, a successful firmware build exposes exactly one user-download ZIP artifact. For WR1200JS it contains exactly the firmware TRX and matching central requested build config, with no logs, reports, toolchain data or duplicate download bundles. Build reports and checksums can be displayed in the job summary/logs.

For future multi-router runs, preserve the already requested multi-board build capability: the single outer ZIP contains a clearly named per-board directory with that board's TRX and config, and no diagnostic files. Unverified reference profiles remain excluded from automatic builds.

Current development builds retain evidence artifacts while integration is incomplete. At final delivery, collect necessary diagnostics in job logs/summary, remove duplicate uploads and temporary candidate artifacts from the normal delivery workflow, and verify the Actions artifact list contains only the intended archive. Do not erase historical evidence to implement this requirement. A failed selected build must not be advertised as complete firmware delivery.

Current evidence: run37205898200 final artifact11305311394 (WR1200JS_4.4.198.9-100) independently downloaded and inspected: exactly WR1200JS_4.4.198.9-100.trx and wr1200js.config. See FINAL-ZIP-37205898200.json. This confirms the separate minimal artifact exists; it does NOT satisfy the single-artifact requirement, because the development run also uploaded diagnostics and a common bundle. No runtime verification is inferred.

Implementation location: .github/workflows/build-multiple-boards.yml firmware-zip job currently uses tools/stage-firmware-download.py and already stages only TRX/config. Its downloads job creates the extra common diagnostic bundle; build-padavan-4.4-wr1200js.yml also uploads source/build evidence. Consolidate these for final normal delivery after feature acceptance. Preserve source/config matching, successful-build gates and archive-content checks.
