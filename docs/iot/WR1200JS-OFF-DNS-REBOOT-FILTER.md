# WR1200JS #1686: OFF на dnsmasq, безмежне відкладення перезавантаження і відмова редагування IoT — 2026-12-13

## Що показав #1686 (`2a96330e`)

Журнал власника, прошивка `4.4.198.9-1686_2a96330e`:

- 18:07:54 — редагування профілю відхилено: `IoT active readback refused:
  active isolation filter`, далі `current activation readback refused (code=3)`.
- 18:09:02–03 — OFF: `CLOSE progress ioctl=-1 errno=150`, потім `ioctl=0`,
  `release ioctl=0`, driver CLOSE phase 6. Checked CLOSE ra2 уперше
  завершився; `CR_DISABLE` у журналі немає (виправлення PR #11 працює).
- 18:09:04 — новий dnsmasq (лише br0, `DHCP, sockets bound exclusively to
  interface br0`); 18:09:05 — його зупинено; `DNS/DHCP recovery incomplete;
  snapshots and service lock retained`; 18:09:24 dnsmasq перезапустив
  watchdog; 18:11:14 `IoT OFF step refused: CLOSED readback not current`.
- Процесор завантажений приблизно на третину. Штатне перезавантаження з Web UI не
  відбулося; спрацював лише `echo b > /proc/sysrq-trigger`. Після нього
  ra2 знову піднялася.

Після перезавантаження read-only helper зняв два знімки фільтра: о 19:12 і
о 19:22. Друга спроба зміни пароля о 19:22:05 знову відхилена з
`active isolation filter`, хоча обидва знімки побайтово однакові.

## 1. Редагування: гонка з обробником SIGCHLD у PID 1

`wr_iot_filter_live` (`quarantine-live.h`) запускає `iptables-save` /
`ip6tables-save` дочірнім процесом і чекає його через `waitpid(child)`.
rc — це PID 1, і Padavan `init.c` встановлює для SIGCHLD обробник
`catch_sig_reap`: `while (waitpid(-1, NULL, WNOHANG) > 0)`. Якщо обробник
встигає першим, наш `waitpid` отримує `ECHILD`, і код свідомо повертає
відмову, бо код виходу невідомий. Тоді спрацьовує `active isolation
filter`, а з ним і `current activation readback refused`.

Активація проходить, бо її крок повторюється кожні 100 мс, і рано чи пізно
одна спроба виграє гонку. Редагування читає стан один раз, тому
відмовляло на #1679, #1682 і двічі на #1686.

Виправлення: на час `fork` … `waitpid` блокувати SIGCHLD. У дочірньому
процесі маска відновлюється перед `execve`. Після збору дочірнього процесу
стара маска повертається, і відкладений SIGCHLD обробляє штатний обробник.
Порівняння правил не змінено.

Фікстура `check-filter-live-reaper.c` ставить такий самий обробник, як
`init.c`, і робить 40 одноразових перевірок. На `2a96330e` проходить 0 з
40, з виправленням — 40 з 40. Маску не лишено заблокованою, інші дочірні
процеси обробник збирає, а невідповідний набір правил і далі відхиляється.

## 2. OFF: перевірка DHCP через loopback при одному інтерфейсі

`wr_iot_restart_service_wait` (`restart-controller.inc`) вимагає відповіді
на DHCPINFORM, надісланий з `127.0.0.1` на `127.0.0.1:67`. Коли в
конфігурації рівно одне `interface=`, dnsmasq (`whichdevice()` /
`bind_dhcp_devices()`) прив'язує DHCPv4-сокет до цього інтерфейсу
(`SO_BINDTODEVICE`). Пакет, що прийшов через `lo`, до сокета не доходить,
тож очікування (20 × 50 мс) завершується невдачею. Стандартний Padavan
пише лише `interface=br0`, а IoT додає `interface=br-iot`. Тому з IoT
перевірка проходить, а після OFF — ні.

Виправлення (варіант A, погоджений власником):
`wr_iot_dns_config_dhcp_single_interface()` у `dns-config.h` рахує імена
`interface=` так само, як `whichdevice()`: без `lo`, без повторів, а
шаблон або ім'я, яке не вміщується в буфер, означає «не прив'язано». Коли
прив'язка до одного інтерфейсу є, DHCP-частину перевірки виконує
`WR_IOT_SOCKET_READY`: dnsmasq має тримати UDP-порт 67. Перевірка DNS
лишається. Поки br-iot є в конфігурації, перевірка DHCP через loopback,
як і раніше, обов'язкова. Нерозпізнаний рядок `interface=` не валить
читання для інших читачів.

Чому повернення старого dnsmasq о 18:09:05 теж не вдалося, журнал не
показує. Цей пакет цього не змінює.

## 3. Перезавантаження: відкладення з межею 60 с

`wr_iot_rc_shutdown_note` відкладає SIGTERM/SIGQUIT, поки триває
транзакція IoT (`pending`) або поки маршрут штатного завершення чекає OFF
(`normal_route_requested`). Межі в часі не було. Крім того, крок
`wr_iot_rc_normal_shutdown_step` стоїть у ланцюжку `else if` після
`wr_iot_rc_continue()`, тому поки OFF висить, до нього черга не доходить.

Виправлення: `wr_iot_rc_normal_shutdown_deadline_step()` стоїть першим у
блоці прогресу rc. Після 60 с безперервного відкладення вона пише
`MT7603 RC shutdown: IoT did not finish within 60 s (...)` і передає
початковий сигнал на штатний шлях. Порядок той самий, що в
`rc-physical-stop.c`: `replay_signal`, `replay_ready`, `raise`.
Перезавантаження все одно скидає радіо. Окремого випадку «у
`recovery_required` не чекати» немає, межа 60 с покриває і його.

Фікстура `check-rc-shutdown-deadline.c` перевіряє:
- передачу рівно на 60-й секунді для маршруту і для активної транзакції;
- що вже опублікований штатний replay не чіпається;
- що знятий запит перезапускає відлік;
- що без годинника передачі немає.

Фізичний OFF у фікстурі замінено заглушками.

Цей пакет не виправляє навантаження на процесор від повтору
застряглого кроку кожні 100 мс. Пункт 2 прибирає причину застрягання на
#1686, а пункт 3 гарантує вихід через перезавантаження.

## Read-only helper

Новий режим `iot-filter-snapshot` показує:
- правила IPv4/IPv6 INPUT/FORWARD;
- стан IPv6 на br-iot, власника мосту і його учасників;
- адреси IPv4, маршрути таблиці main;
- `wan0_ifname_t` і тимчасові поля адреси та прапорців IoT.

SSID і паролів він не читає.

## Перевірки (локально, Docker gcc:13, ASan/UBSan)

- Нові фікстури `check-filter-live-reaper`, `check-dns-single-interface`,
  `check-rc-shutdown-deadline` проходять з прапорцями CI і додані до
  списку C-фікстур у `ci-compile-merged-candidate.sh`.
- Python-перевірки, що компілюють `rc-runtime.c`, `rc-normal-shutdown.c`,
  `restart-controller.inc`, `dns-config.h`, проходять (заглушку нової
  функції додано в `check-rc-runtime.c`). Виняток — чотири перевірки,
  описані нижче.
- `check-initial-auto-cancel`, `check-initial-postrelease-normal-shutdown`,
  `check-physical-scheduler-normal-shutdown`, `check-physical-stop-suite`
  падають на `2a96330e` і з пакетом однаково
  (`fixture_old_idle: Assertion depth&&nonce&&nonce[0]==1`). Цей збій уже
  був у базі, пакет його не спричинив.

## Межі доказів

Усе вище — це джерела, хост і журнал #1686. На пристрої ще треба
підтвердити три речі:
- що редагування проходить;
- що OFF завершується;
- що штатне перезавантаження спрацьовує, коли OFF застряг.
