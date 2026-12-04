# MT7603: RX_START не є підтвердженням зупинки прийому — 2026-12-04

## Проблема

На діагностичному образі #1601 checked CLOSE для ra0 зупинявся на стадії 0
(`wr_iot_mt_prepare_close_rx`). Після `AsicSetMacTxRx(pAd, ASIC_MAC_RX,
FALSE)` регістр `ARB_RQCR` (0x21470) тричі повернув `0x191` і лишався таким
через 50 мкс. Через це всі три спроби закриття були відхилені, а радіо не
відновилося.

`0x191` = `RX_START | RXV_START | RXV_R_EN | RXV_T_EN`
(`include/mac/mac_mt/wf_arb.h`, vendor `c25283e`). Vendor-код очищає лише
`RX_START`, тобто записує `0x190`.

У тому самому виклику `ARB_SCR` (0x21480) уже повернув встановлений
`RXDIS`: перевірка RXDIS стоїть перед перевіркою RQCR і пройшла. Отже, запис
у блок WF_ARB дійшов, PCI-тактування було ввімкнене, і причина не в
загубленому записі. `RX_START` просто не повертається читанням як нуль.

## Що вважають доказом зупинки MediaTek і mainline

| Джерело | Зупинка RX | Читання RQCR назад |
|---|---|---|
| Vendor `MTPciMlmeRadioOff` (`hw_ctrl/cmm_asic_mt.c`, c25283e) | `AsicSetMacTxRx(RX, FALSE)`, далі `MTPciPollTxRxEmpty` (WPDMA TX/RX busy) | немає |
| Vendor `RTMPDisableRxTx` | DMA off, `AsicSetMacTxRx(TXRX[_RXV], FALSE)` | немає |
| Mainline `mt76/mt7603` `mt7603_mac_stop` | `ARB_SCR` TX/RX disable, `TX_START_0 = 0`, clear `RQCR_RX_START` | немає; далі лише очікування WPDMA busy |

Жодне з цих джерел не вимагає, щоб `RX_START` читався як нуль. Ця умова
була нашим власним неперевіреним припущенням про залізо.

## Виправлення

Контракт у `prepare-aux-family-retry-scheduler.py` (і в еталонному
`CHECKED_OFF`) приведено до vendor/mainline:

- **Стадія 0:** обов'язкове читання `ARB_SCR` зі встановленим `RXDIS`
  лишається. `ARB_RQCR` відхиляє закриття лише тоді, коли читання шини
  загублене (`0xffffffff`).
- **Стадія 1:** без змін. Перевірений поллінг вимагає понад 5000 послідовних
  idle-зчитувань WPDMA RX/TX. Якщо DMA зайнятий, стадія не просувається і MCU
  не отримує команду.
- **Стадія 3 (після ACK):** без змін лишаються `TXDIS|RXDIS`,
  `TQCR0 == 0`, вимкнений і не зайнятий WPDMA. `RQCR` відхиляє закриття
  лише через `0xffffffff`.

Володіння DMA-кільцями доводиться через RXDIS, простій DMA та вимкнений
WPDMA, а не через `RX_START`.

Діагностика (`prepare-close-refusal-diagnostics.py`) зберігає дві вибірки
RQCR/SCR/DMA. Тепер це запис `… RX_START kept, continuing on RXDIS and DMA
idle`, а не відмова. Втрачене читання записується окремо: `… RX readback
lost`. Рядки, які шукає CI (`checked CLOSE[ post-ACK]: ARB_RQCR RX readback
… after 50us: RQCR`), збережено.

## Перевірки (локально, `gcc:13`, моковий MMIO)

- `check-mt7603-checked-off.py`: PASS. Нові випадки: «липкий» RX_START
  проходить до стадії 4; «липкий» RX_START із зайнятим RX DMA зупиняється на
  стадії 1 без MCU; без RXDIS відмова на стадії 0; втрачене читання RQCR
  після ACK — відмова.
- `check-staged-radio-off.py` на `prepared-source/hw_ctrl/cmm_asic_mt.c` з
  артефакту #1603 (15859436311): **FAIL** на старих воротах
  (`sticky RX_START blocked close…`), **PASS** після заміни воріт так, як
  це робить виправлений ланцюг.
- `prepare-close-refusal-diagnostics.py` на тому самому файлі: exit 0.
  Діагностовані тіла скомпільовано з ASan/UBSan і прогнано: трасування на
  стадіях 0 і після ACK, відмова через `ffffffff`, чистий шлях без журналу.

## Межі

Це перевірка вихідного коду й host-рівня. MIPS-модуль, образ і поведінку на
роутері ще не перевірено. Якщо на пристрої RX DMA не стане idle,
закриття безпечно зупиниться на стадії 1. IoT лишається призупиненим
(рішення 2026-11-24). Прошивання — лише з окремого дозволу власника.
