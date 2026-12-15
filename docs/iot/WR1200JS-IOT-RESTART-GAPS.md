# WR1200JS #1694: перезапуск 2,4 ГГц, невдале ввімкнення IoT і межа 60 с

Claude Code, 2026-12-14. Пристрій на #1694 (`a405ef40`). Дані зібрано
read-only помічником (`iot-runtime-state`, `syslog-tail`, `rc-pid1-state`).
Дії на сторінках виконувала власниця.

## Що спостерігалося

### Нові назва чи пароль IoT і ввімкнення (19:48 і 20:28)

1. Запис у RAM пройшов.
2. OFF `7a88f67d` пройшов фази 0→11.
3. ON `46d9b3d4` налаштував мережу (`network=7`, READY), але OPEN ra2 у
   драйвері відмовив: `rollback requested (runner=3 network=7 open=4
   commit=0)`, результат 5 (recovery). Те саме повторилося в ON `ed244373`.

Причина: `precreated-loaded-config.h`. Драйвер відкриває третю BSS, лише
коли SSID і PMK, завантажені в неї під час старту радіо, збігаються із
запитом. Нові назва чи пароль у RAM без перезапуску радіо цю перевірку не
проходять.

### Невдале ON висить до перезавантаження (вада 3)

Рядок межі на #1694, 20:32:30:

```
holder: continuation=1 op=7 terminal=0 outcome=5 id=ed244373 fence=0;
physical: none; route armed=1 requested=0 ...
```

Продовження `CONFIG_EDIT_RUNTIME` лишається в стані recovery й тримає
допуск завершення роботи. Наслідки:
- перезавантаження чекає 60 с;
- `restart_wifi_rt` відмовляє: о 20:29:52 `2.4 GHz request path=on on=1
  reload=1 result=refused`, тож зміни основної чи гостьової мережі
  2,4 ГГц не застосовуються.

Сторінка показує «Status CGI повернув невідомий статус». Причина:
`wr_iot_control_result_current` вимагає `observed` не старше 30 с, а в
стані recovery rc оновлює його рідше.

### Перезапуск 2,4 ГГц при вимкненій вручну IoT (вада 1)

Що зроблено:
1. OFF `53e1bb18`;
2. новий пароль у RAM `9ea38999` (результат 6);
3. зміна назви гостьової мережі.

О 20:37:50 rc записав `2.4 GHz request path=restart on=1 reload=1
result=accepted`. Далі:
- checked CLOSE, checked radio-off, `MT7603 main recovery attempt 1:
  result=0 phase=2`;
- потім нічого: ra0 вимкнений, band steering вийшов (`Owned daemon exited
  ... requested setting retained`);
- rc у `do_sys_poll` з `SigBlk ...14004`.

Рядок межі о 20:41:16:

```
holder: continuation=0 ... fence=1; physical: routed=0 initial=0 quiesce=1
quiesced=1 auth=1 aux=6 session=6 busy=0 finishing=1 result=0 guard=1
restart=1 q_active=0 q_complete=1 ...
```

Фізична зупинка завершена (`finishing=1`, `result=0`). Далі
`restart-scheduler.c` → `wr_iot_restart_resume_begin` →
`wr_iot_restart_restore_begin` → `wr_iot_restart_generation_begin`. Останній
відмовляє, бо `origin_valid()` для `WR_PHYSICAL_ORIGIN_CLOSE` вимагає
`resume_needed=1` і `desired.enabled=1`. Для вимкненої IoT quiesce дає
`resume_needed=0`. Відновлення стає RETAINED, а `rc-physical-stop.c` прямо
каже: «No timer releases it». Радіо 2,4 ГГц лишається вимкненим до
перезавантаження.

Для `WR_PHYSICAL_ORIGIN_INITIAL` (IoT ще не відкривалася після
завантаження) вимкнений випадок вже має окремий шлях: `generation_disabled`,
`WR_RESTORE_PREPARED`, `WR_RESUME_FINISH`. Для `ORIGIN_CLOSE` його немає.
Крім того, після перезапуску драйвер має нову ідентичність, а свідок
закриття IoT (`rebind`, `prior_closed`) посилається на стару. Наступне ON
теж треба перевести на свіжу ідентичність.

Окремо: `restart_config_take` відмовляє, якщо IoT увімкнена, а профіль у
RAM відрізняється від робочого. Тож перезапуск при ввімкненій IoT з новими
даними в RAM теж не пройде.

### Межа 60 с не спрацьовує під відкритим fence (вада 2)

О 20:41:16 межа спрацювала (`fence=1`), але роутер не перезавантажився.
`/proc/1/status` показав `SigPnd 4000` і `SigBlk 14004`: SIGTERM висить
заблокований. Межа робила `raise(SIGTERM)`, а `fence_begin` тримає SIGTERM
у масці процесу, тож сигнал лише ставав у чергу. Допоміг тільки
`sync && echo b > /proc/sysrq-trigger`.

## Виправлено

- **Вада 2.** `rc-normal-shutdown.c`: після публікації `replay_ready` межа
  розблоковує саме сигнал, що повторюється. Сигнал із черги проходить
  відкритим replay gate у стандартне вимкнення. `check-rc-shutdown-deadline.c`
  має сценарій із заблокованим SIGTERM: зі старим кодом він падає
  (`stock==1 ... replay_delivered`), з новим проходить.

- **Вада 1 і небезпека з профілем у RAM (#1695 → наступний пакет).** Якщо
  IoT закрита (`wr_iot_rc_backend_closed`) або профіль у RAM відрізняється від
  робочого, `wr_iot_restart_entry` більше не йде у власний перезапуск із
  `ORIGIN_CLOSE`. Рішення приймає `wr_iot_rc_restart_compose_needed`
  (`rc-backend.c`) під service guard. `rc-runtime.c` складає перезапуск з
  наявних частин: власне OFF (без reload), квитанція OFF, потім
  `wr_iot_radio_on_entry` з профілем із RAM і reload виклику. Для вимкненої
  IoT шлях «радіо ON при вимкненій IoT» переводить бекенд у `INITIAL_OFF` на
  свіжій ідентичності драйвера. Для ввімкненої IoT ra2 відкривається з
  профілем із RAM, бо файл драйвера згенеровано саме з нього. Квиток band
  steering видає OFF-claim (`wr_iot_rc_physical_restart_ticket_assign`),
  звіт про завершення один: після retire ON, або «невдало», якщо ON
  відмовлено, ON скасовано чи OFF не вдався. Якщо IoT увімкнена і профілі
  збігаються, або стан невідомий, лишається старий шлях.
- **Варіант 2 сторінки.** Нові назва чи пароль: RAM, потім
  `wr_iot_radio_restart.cgi` (ті самі перевірки сесії, POST, типу форми й
  CSRF, що й у `wr_iot_view.cgi`; `notify_rc(restart_wifi_rt)` лише при
  ввімкненому радіо 2,4 ГГц). Сторінка чекає, поки ra0 зникне і повернеться
  (`wr_iot_radio_state.cgi`, лише читання), а для ввімкненої IoT ще й
  трафік ra2. Запит не повторюється; без падіння ra0 за 30 с чи без
  завершення за 150 с сторінка пише «перезапуск не підтверджено».

Тести на хості (gcc:13, ASan/UBSan; node:20): `check-rc-restart-compose.py`
(новий), `check-restart-entry.py`, `check-rc-quiesce.py` (рішення на
справжньому бекенді), `check-http-radio.py` (новий), `check-http-source.py`,
`check-classic-config.js`, модерн-тести сторінки. Шлях OFF → ON на роутері
ще не перевірявся.

## Ще не виправлено

- **Вада 3.** Невдале OPEN усе ще лишається в recovery. Сторінка більше не
  надсилає ON із назвою чи паролем, яких немає в завантаженому профілі,
  тож із неї цей стан не виникає.
- **Повернення до старого шляху.** Якщо rc не може прочитати профіль із RAM,
  перезапуск іде старим шляхом `ORIGIN_CLOSE` і має ваду 1.

## Перевірка на роутері (після прошивання з дозволу власниці)

1. IoT увімкнена: новий пароль на сторінці → «Застосувати». Очікується
   `MT7603 composed restart: OFF, then saved ON reload=1`, потім `saved ON
   accepted` і `completed`; клієнт IoT підключається з новим паролем.
2. IoT вимкнена: зміна назви гостьової мережі. ra0 і гостьова мережа
   повертаються, IoT лишається вимкненою, band steering працює.
3. Після п. 2 увімкнути IoT: мережа відкривається.
4. Перезавантаження з Web UI: без затримки 60 с.
