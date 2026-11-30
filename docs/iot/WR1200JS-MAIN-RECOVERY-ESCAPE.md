# WR1200JS: вихід із «защіпки» відновлення ra0 (варіант B)

Дата: 2026-11-30. Гілка: `fix/iot-main-recovery-escape` (від
`codex/wr1200js-release-audit`, `ceef423a`). Зміни не закомічені й не
опубліковані. IoT залишається призупиненим рішенням від 2026-11-24; цей
пакет лише виправляє причину відмови, задокументовану у
[звіті про призупинення](../runtime/WR1200JS-IOT-SUSPENSION-2026-11-24.md).

## Причина відмови на роутері (#1526)

Рядок журналу `phase=3 source=1 attempts=3` означає `WR_MAIN_OWNER_RETAINED`
і `WR_MAIN_RECOVERY_CLOSE_INCOMPLETE`.

1. У скомпонованому `rt_main_dev.c` `MainVirtualIF_close` **завжди**
   передає останнє закриття ra0 (`WR_RADIO_CLOSE`) фоновому worker.
2. Worker бере RTNL лише через `rtnl_trylock()`, і кожен промах витрачав
   одну з 3 спроб (`main-open-recovery-owner.h`, коментар стверджував
   протилежне). Reaper повторював через `HZ/10+1`, тобто весь бюджет ≈ 0,3 с.
3. Поки власник не IDLE, `wr_iot_main_recovery_allows_reopen` відмовляє
   `ifconfig ra0 up`. Після вичерпання спроб скидання немає, тож ra0 і ra2
   лишаються вимкненими до перезавантаження.

Host-модель на коді #1526 відтворює той самий стан: після відмовленого
`ndo_open` власник має `phase=3 src=1 attempts=1`.

## Зміни

| Пункт | Де | Що |
|---|---|---|
| 1. Промах RTNL ≠ спроба | `tools/iot/main-open-recovery-owner.h` | `rtnl_unavailable` рахує `rtnl_misses`, не `attempts`. Окремий бюджет `WR_IOT_MAIN_RECOVERY_MAX_RTNL_MISSES=20`, затримка 100 мс з подвоєнням до 2 с (≈ 35 с). `allows_reopen` перевіряє й `rtnl_misses`. |
| 1. Reaper | `tools/iot/main-recovery-reaper-budget.inc` | Замінює переглянутий reaper у фінальному кандидаті; повтор і самоперепланування обмежені бюджетом RTNL. |
| 2. Вихід із защіпки | `tools/iot/main-recovery-open-takeover.inc` | `ndo_open` (під RTNL) приєднує обидва callback, переводить скасований worker у RETAINED і виконує точний збережений `CLOSE_INCOMPLETE` inline, **ніколи не відпускаючи RTNL**; потім звичайна перевірка допуску. Невдача лишає fail-closed стан; наступний `ndo_open` пробує знову. Uncertain stage-1, acquired-open і `stop_requested` (PCI removal) не захоплюються. |
| 3. Першопричина | `prepare-main-recovery-escape.py` → `wr_iot_main_close_continue_checked` | Лог при зупинці на стадії 2: код `virtual_down`, `shutdown_stage`, `mt_radio_off_stage`, `virtual_down_stage`, `physical_receipt`. |
| 4. Кожна спроба | той самий шар → worker | Лог промаху RTNL (`rtnl_misses`) і результату кожної виконаної спроби. Відмова `NONE` уже логувалась. |
| 5. CI-бар'єр | `tools/iot/production-manifest-gate.py`, `ci-stage-candidate-romfs.sh` | Перед збиранням TRX сканує всі JSON у results; якщо будь-який `production_installed` не `true` або прапорця немає — TRX не збирається (exit 3 → крок завершується успішно з `WITHHELD`). ROMFS і всі перевірки виконуються як раніше. На реальних результатах #1526: 20 маніфестів, усі блокують. |

Новий шар `prepare-main-recovery-escape.py` застосовується останнім до
`rt_main_dev.c` (після `prepare-driver-api.py`) у
`ci-compile-merged-candidate.sh`. Ранні етапи й `main-recovery-reaper.inc`
не змінено, тож закріплені хеші попередників (`reviewed-recovery-predecessor.py`)
лишаються чинними. У фінальному дереві змінюються рівно 3 файли:
`os/linux/rt_main_dev.c`, `include/main-open-recovery-owner.h`,
`include/wr-iot-main-reopen-admission.h`.

## Тести

| Тест | Рівень | До виправлення | Після |
|---|---|---|---|
| `check-main-recovery-rtnl-budget.c` (новий) | контракт стану | FAIL, 5 збоїв | PASS, 20/20 |
| `check-main-recovery-escape.py` + `main-recovery-escape-fixture.c.in` (новий) | справжні скомпоновані функції open/close/executor/worker/reaper | FAIL, 16 із 22 (S1: `ifconfig up` → −1; S2/S3: reaper зупинився після 3 промахів) | PASS, 22/22 |
| `check-production-manifest-gate.py` (новий) | CI-бар'єр | FAIL, 3 збої | PASS, 9/9 |
| `check-main-recovery-reaper.c`, `check-main-open-recovery-owner.c`, `main-recovery-rtnl-fixture.c.in` | наявні | PASS (фіксували стару поведінку «промах = спроба») | оновлено під новий контракт, PASS |
| Інші наявні: close-recovery-queue, verify-recovery, pci-recovery-drain, reopen-admission, physical-stop suite (254), reviewed-predecessor | наявні | PASS | PASS |
| Увесь ланцюг peer82 (`ci-compile-merged-candidate.sh` до збирання ядра) | композиція | PASS | PASS, включно з новим шаром і `check-main-recovery-escape.py` |

Відтворення: ланцюг запускався локально в `gcc:13` (Docker) на
артефакті `iot-merged-driver-probe` #1526 (premerge-дерево) і закріпленому
драйвері `vipshmily/padavan-4.4@c25283e` (515 файлів, перевірено git blob ID).
Незмінений ланцюг відтворив `prepared-source` #1526 байт-у-байт.

Нові окремі тести додано до `.github/workflows/band-steering-abi.yml`;
`check-main-recovery-escape.py` виконується в ланцюгу peer82.

## CI

- ABI [46446624733](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46446624733)
  для `04c94161`: success. Нові кроки виконано, усі тести відновлення та
  бар'єра PASS.
- Optional WR1200JS iot/peer82 [#1569 / 46451954619](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46451954619)
  для `04c94161`: failure у кроці `Compile isolated merged IoT MT7603 candidate`.
  До помилки `make vmlinux modules` для MIPS з цим шаром пройшов, як і
  `check-capacity` та перевірки ELF/символів модуля. Помилка виникла пізніше,
  в ra2-експерименті: `physical-stop-main-binding.py` шукає
  `static int wr_iot_main_recovery_execute(` і продовження всередині нього,
  а шар перейменував тіло на `_execute_mode` і лишив обгортку
  (`changed/already-bound Main continuation`).
- Виправлення: тіло виконавця зберігає ім'я й отримує третій параметр
  `keep_rtnl`; обгортки немає. Регресійна перевірка в
  `check-main-recovery-escape.py` запускає `physical-stop-main-binding.compose()`
  на скомпонованому джерелі: на дереві `04c94161` вона дає FAIL з тією самою
  помилкою, на виправленому — ok. Локальний ланцюг розширено Python-етапами
  ra2-експерименту після збирання ядра: на `04c94161` він відтворює помилку CI
  (`exit=2`), з виправленням проходить повністю.
- Optional [#1570 / 46459545287](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46459545287)
  для `270acaa8`: етапи ra2-експерименту, MIPS-збирання ra2-модуля та
  RC/HTTP-лінкування пройшли. Помилка далі: `package-candidate-pair.py`
  вимагає в модулі байт-у-байт старий рядок reaper
  (`...failed_submissions=%u\n`), а шар його розширив.
- Виправлення: список `RESTART_DIAGNOSTICS['driver:mt76x3_ap']` містить
  новий рядок reaper і нові діагностики (takeover, промах RTNL, спроба,
  обидві зупинки закриття). `check-main-recovery-escape.py` звіряє цей список
  зі скомпонованим C-джерелом ще до збирання під MIPS: на дереві #1526 —
  FAIL (рядків немає), на виправленому — ok.
- Optional [#1571 / 46468761618](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46468761618)
  для `77d0d877`: **success**, усі jobs зелені. Перевірено в журналі та
  артефакті `iot-merged-driver-probe` (15403347754):
  1. MIPS: `LD [M] .../mt76x3_ap/mt76x3_ap.ko` після шару
     «Staged main recovery…»; модуль `ELF32`, `Machine: MIPS R3000`,
     SHA-256 `56ab459b5a475219c357940ad190ad389035aea8b597bf3d14cfe53adf7646d2`,
     містить нові діагностики; пакування їх вимагає й прийняло.
  2. `main-recovery-escape.txt`: 24 рядки `ok`, 0 `FAIL`, фінальний `PASS`
     (обидві перевірки передумов і сценарії S1–S5).
  3. Бар'єр: `WITHHELD isolated candidate TRX`; `isolated-image-gate.json`
     — `trx_allowed: false`, блокують 19 із 19 маніфестів; в артефакті немає
     `*.trx` і теки `isolated-image/`. Артефакт `..._TEST` — стандартний
     образ без IoT, як у кожному запуску Standard lane.
- Фізичне приймання на роутері не виконувалось.

## Межі доказів

- Лише host/source: однопотокова модель RTNL і workqueue, без RF, DMA, IRQ
  і прошивки MCU. MIPS-компіляція модуля і ядра — тільки в CI (тут немає
  toolchain і повного дерева padavan).
- Inline-продовження в `ndo_open` виконується під RTNL, як у vendor
  `ndo_stop`. Драйвер ніде не бере RTNL, крім worker (`rtnl_trylock`);
  транзитивне доведення для command worker, як і раніше, не зроблено.
- Чому радіо не підтвердило вимкнення на #1526, досі невідомо. Пункт 3 лише
  додає діагностику для наступного запуску.
- `production_installed` усіх шарів лишається `false`, тож бар'єр не
  випустить IoT TRX, доки шари не будуть прийняті. Фізичне приймання
  потребує окремого дозволу власника.
