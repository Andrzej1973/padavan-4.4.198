# MT7603: після ACK radio-off підтвердження дає WPDMA, а не WF_ARB — 2026-12-05

## Проблема

Після виправлення `RX_START` (#1604/#1605, злито в
`codex/wr1200js-iot-wg2-test`) checked CLOSE мав доходити до стадії 3. Там,
уже після ACK команди MCU `WIFI_RADIO_OFF`, діяли ще дві умови, яких немає
ні у vendor, ні в mainline:

1. `AsicSetMacTxRx(ASIC_MAC_TXRX, FALSE)`, потім `ARB_SCR` має повернути
   `TXDIS|RXDIS`;
2. `ARB_TQCR0` має читатися як `0`.

Будь-яка з них, що не виконується, відхиляє закриття на стадії 3, і радіо
не відновлюється. Стадія 3 повторюється без нової команди MCU, тож закриття
просто не може завершитися.

## Чому ці зчитування не є доказом зупинки

| Джерело | Що робить після ACK radio-off |
|---|---|
| Vendor `MTPciMlmeRadioOff` (`hw_ctrl/cmm_asic_mt.c`, c25283e) | лише `AsicSetWPDMA(PDMA_TX_RX, 0)`, прапорець `RADIO_OFF`, вимкнення IRQ. До WF_ARB не звертається. |
| Mainline `mt7603_mac_stop` | пише `ARB_SCR`, `TX_START_0 = 0`, очищає `RX_START`; назад не читає нічого з WF_ARB. Команди radio-off до MCU не надсилає. |

- Після ACK блоком WF MAC керує прошивка. Вона може вимкнути його тактування
  або живлення. Тоді записи в `ARB_SCR` губляться, а зчитування повертають
  те, що віддає вимкнений блок. Хост цього не контролює.
- `ARB_TQCR0` — це регістр запуску TX-черг (у mainline `MT_WF_ARB_TX_START_0`,
  поруч окремі `TX_STOP_0` і `TX_FLUSH_0`). Це той самий клас, що й
  `RQCR.RX_START`, який на #1601 «залипав» після запису 0. Значення при
  зчитуванні не підтверджує зупинку.
- Обидві умови були нашими власними неперевіреними припущеннями
  (`docs/evidence/WR1200JS-IOT-MT7603-MAC-STOP-READBACK-2026-10-27.md`).
  `WR1200JS-RX-START-STOP-RECEIPT.md` вже позначав `TQCR0` як наступний
  ризик того самого типу.
- Останні діагностичні коміти Sol (`50cdd93b`, `9876f7e5`, `00cf772c`)
  записують у журнал саме SCR, WPDMA, PCI clock і HCR навколо ACK та
  зупинки MAC. Журналу з роутера в цьому пакеті немає.

## Виправлення

`prepare-aux-family-retry-scheduler.py` (джерело воріт у ланцюгу), стадія 3:

- запит на зупинку MAC `AsicSetMacTxRx(ASIC_MAC_TXRX, FALSE)` лишається;
  відмова лише тоді, коли сама функція повертає `FALSE`;
- `ARB_SCR`, `ARB_TQCR0` і `ARB_RQCR` читаються як запис. Якщо `TXDIS|RXDIS`
  не видно або `TQCR0 != 0`, у журнал іде рядок
  `MT7603 checked CLOSE post-ACK: WF_ARB SCR … TQCR0 … RQCR … recorded;
  continuing on WPDMA idle`, а закриття продовжується;
- підтвердженням зупинки, як у vendor, є HIF: WPDMA вимкнений і не
  зайнятий (обмежене очікування ≤ 1000 × 1 мкс). Зчитування `0xffffffff`
  з `WPDMA_GLO_CFG` і далі відхиляє закриття, тож втрачену шину видно;
- стадії 0–2 не змінено: `RXDIS` до команди MCU і перевірений простій
  TX/RX DMA (> 5000 idle-зчитувань) лишаються обов'язковими.

Еталонне тіло `CHECKED_OFF` у `prepare-mt7603-checked-off-candidate.py`
приведено до того самого вигляду.

Діагностика (`prepare-close-refusal-diagnostics.py`): відмови `post-ACK:
ARB_SCR TX/RX readback` і `post-ACK: ARB_TQCR0 readback` зникли разом з
воротами. Замість них на кожному проходженні стадії 3 записуються дві
вибірки RQCR/SCR/TQCR0/WPDMA, друга через 50 мкс. Рядок, який шукає CI
(`checked CLOSE post-ACK: ARB_RQCR RX readback … after 50us: RQCR`),
збережено. Трасування Sol навколо MCU-команди та зупинки MAC не змінено.

## Перевірки (локально, `gcc:13`, моковий MMIO)

- `check-mt7603-checked-off.py`: **PASS**. Нова модель: прошивка після ACK
  вимикає WF (зчитування `0` або `0xffffffff`, записи губляться) — закриття
  доходить до стадії 4 з одним записом у журнал. Також: зайнятий WPDMA при
  вимкненому WF зупиняється на стадії 3 без `RADIO_OFF`, повтор не надсилає
  команду MCU вдруге; втрачене читання WPDMA відхиляє; відмова самого
  `AsicSetMacTxRx` відхиляє. Колишні випадки відмов на SCR/TQCR0/RQCR після
  ACK тепер мають доходити до стадії 4.
- Та сама фікстура на генераторі з `HEAD` до правки: **FAIL**
  (`WF MAC gated after ACK blocked WPDMA stop`).
- `check-staged-radio-off.py` на `prepared-source/hw_ctrl/cmm_asic_mt.c` з
  артефакту #1613 (`iot-merged-driver-probe` 15923221695): **FAIL** без
  правки; **PASS** після заміни блоку стадії 3 точним текстом
  `POST_ACK_WF_RECORD`, узятим зі scheduler.
- `prepare-close-refusal-diagnostics.py` на тому самому файлі: exit 0. Обидва
  регулярні вирази CI (стадія 0 і post-ACK) знаходять рядки. Файли, яких
  немає в `prepared-source` (`rtmp_init_inf.c`,
  `wr-iot-peer-close-executor.inc`), замінено заглушками лише з якорями.
- Діагностовані тіла скомпільовано з ASan/UBSan і перевіркою форматів
  `printf` та прогнано на тій самій фікстурі: **PASS**.

## CI

Optional reports-only (`peer82`, `iot`, без CAKE/SQM) на гілці виправлення:
[#1614 / 47499292243](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/47499292243)
на `045c00cd` — success, `verified_revision` збігається. У згенерованому
`prepared-source/hw_ctrl/cmm_asic_mt.c` (артефакт `iot-merged-driver-probe`
15924388726) стадія 3 має запис WF_ARB і жодних воріт SCR/TQCR0; ланцюг
разом із `check-staged-radio-off.py` пройшов. MIPS-модуль злінковано
(SHA-256 `b07eb4dbf4873c371a5e13102cfcddc044412459b284eca8c574cf6438ae1242`).
Збірка йде з `LOAD_FW_ONE_TIME`, тож checked-шлях у модулі вирізаний;
діагностичний модуль і TRX збирає лише `codex/wr1200js-iot-wg2-test`.

## Межі

Це перевірка вихідного коду й host-рівня. Те, що прошивка вимикає WF після
ACK, — найімовірніше пояснення, а не доведений факт; журнал з роутера це
покаже (рядок `WF_ARB … recorded`). MIPS-модуль, образ і поведінку на
роутері ще не перевірено. Наступний ризик того самого типу —
`ARB_BCNQCR0` у `mbss_cr_disable` (закриття ra1/ra2), не змінено.
IoT лишається призупиненим (рішення 2026-11-24). Прошивання — лише з
окремого дозволу власника.
