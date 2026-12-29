# Padavan 4.4.198 NG — стратегічний план модернізації

**Статус:** підготовлено за результатами read-only аудиту 2026-11-23. Цей
документ є єдиним стратегічним планом розвитку архітектури. Він не змінює
чинний firmware scope і сам по собі не дозволяє зміни коду, конфігурацій,
пристрою, видалення файлів, commit або push.

**Актуалізація 2026-12-29:** це історичний архітектурний знімок стану на
2026-11-23, а не поточний реєстр плат або звіт приймання. Його ранні твердження
про одну допущену плату, старий HEAD та очікування портів більше не визначають
поточний стан. На 2026-12-29 Builder має 16 build-enabled моделей; Xiaomi Mi
Router 4C має CI-перевірені Standard/SQM образи лише для штатного Xiaomi
bootloader. Фізичне приймання 4C та Breed-сумісний образ залишаються відкритими.
Поточний статус визначають [docs/PROJECT-STATUS.md](PROJECT-STATUS.md) і
[BUILDER-MIGRATION-STATUS.md](../.internal/engineering-docs/migrations/BUILDER-MIGRATION-STATUS.md).

**Принцип:** модернізувати архітектуру, не порушуючи роботу firmware.

## 1. Поточний стан і робоче середовище

- Єдиний робочий checkout: поточний репозиторій у WSL з дистрибутивом
  Ubuntu-22.04.
- Перевірений стан: `main`, HEAD і `origin/main` —
  `b185b1e317f70716ef401378d2b703c8596c4f89`.
- Перед аудитом у checkout уже було 227 modified/untracked шляхів. Вони
  збережені недоторканими; цей план доданий окремо й також є локальною
  незакоміченою зміною.
- Sol — єдиний writer. Важкі firmware/kernel/module builds виконуються в
  GitHub Actions; локально — лише легкі перевірки. Зміни роутера потребують
  окремого дозволу власника.
- Чинний [релізний baseline WR1200JS](WR1200JS-RELEASE-BASELINE.md)
  визначає один випуск Padavan Classic і один ZIP із трьома TRX з однієї
  ревізії. Standard містить Main і Guest, SQM додає CAKE/SQM із заводським
  станом OFF, а IoT додає ізольовану мережу 2,4 ГГц (ra2) без CAKE/SQM.
  До ZIP входять SHA256SUMS, посібник роутера й служб та інструкції ra2
  українською й англійською. Для приймання ra2 зараховано перевірки №1704.
  Публікація відбувається після аудиту всіх трьох образів. Спільну збірку виконує
  [WR1200JS three-image bundle](../.github/workflows/build-wr1200js-three-images.yml).
  Базова ревізія релізу — `58c7f2185fd4fbff048bb9b2c6f82ca35510a88f` зі [збірки №1704](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50119886596). Усі три профілі збираються з однієї спільної релізної ревізії, підготовленої на цій базі.
  Hybrid Modern залишається в історії розробки.

## 2. Поточна архітектура

Це версіонований firmware assembly layer, а не повна копія kernel tree.
Поточна збірка бере pinned Padavan base
`vipshmily/padavan-4.4@c25283e915a2a00a763774dd255b14aff997285e`, застосовує
власний overlay і послідовні source transformations, обирає плату та
перевіряє target build, ROMFS і TRX.

| Межа | Канонічне джерело | Призначення та поточний стан |
|---|---|---|
| Build admission | `.internal/firmware/boards/boards.json` | Дозволяє image job лише для явно прийнятої плати; зараз увімкнено WR1200JS. |
| Запитана конфігурація | `.internal/firmware/boards/profiles/` | Визначає пакети та налаштування; сама по собі не доводить підтримку плати. |
| Board hardware | `.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/` | Board ID, GPIO, kernel config та специфічні апаратні параметри. |
| Kernel/SoC integration | `.internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/` | Локальні DTS/layout та вибрані source replacements навколо pinned base. |
| Firmware та служби | `.internal/firmware/overlay/padavan-4.4/trunk/`, `.internal/firmware/overlay/padavan-4.4/ports/` | Явно підключені shared services і самостійні package ports. |
| Ізольовані експерименти | `.internal/firmware/overlay/padavan-4.4/candidates/`, `tools/iot/` | Кандидати не стають частиною звичайного образу автоматично. |
| Source/toolchain provenance | `.internal/firmware/dependencies/sources.lock.json`, `.internal/firmware/dependencies/sources/`, `.internal/firmware/toolchains/` | Фіксує версії, архіви, хеші та рецепти. Повна самодостатність збірки не підтверджена. |
| Перевірки й генератори | `tools/` | Компонентні source transforms, validators, host/target fixtures і stable CI entry points. |
| Докази та правила | `docs/`, `docs/evidence/`, `AGENTS.md` | Відокремлюють рішення, стан, evidence та історію. |

WR1200JS має board files, Linux 4.4 kernel config, MT7603E/MT7612E, DTS та
SPI16M image gates. `tools/wifi-capabilities/boards/wr1200js.json` є єдиним
наявним per-board Wi-Fi capability manifest. Mi Mini і Mi-4 залишаються
вимкненими в build admission до завершення окремого port та image acceptance.

### Збірка та джерела

`.github/workflows/build-multiple-boards.yml` перевіряє admission та вибирає
плати; `.github/workflows/build-padavan-4.4-wr1200js.yml` виконує pinned-source
збірку WR1200JS. Workflow містить довгий впорядкований ланцюг transformations
і перевірок. Read-only підрахунок для поточного workflow SHA-256
`c27f0763ad414ce012563d4b4f7fa259869f14264827613f4b036e8bf80d326a` знайшов
139 іменованих кроків, 221 пряму команду зі шляхом скрипту та 209 різних
шляхів. Це статичний перелік, не повний execution graph: умови, `cwd`, inline
код, змінні та subprocess потребують окремої трасировки.

#### Історичні виміри build-call inventory

Ранні підготовчі проходи давали різні статичні зрізи: перший тимчасовий звіт
зафіксував 272 текстові виклики, 259 різних шляхів і 4 inline Python blocks;
пізніший локальний inventory — 243 виклики, 232 шляхи, порядок кроків,
хеші/стан файлів і 4 inline invocations. Пізній знімок збережено в
`docs/evidence/REPOSITORY-PHASE1A-BUILD-CALLS-2026-11-08.json` (локальний
untracked evidence). Він також позначив 30 статичних шляхів, які не
розв'язувалися від кореня; це не доводить помилки workflow, бо частина шляхів
відносна до `cwd` або зібраного checkout. Точні умови, `cwd`, змінні,
генеровані inputs і subprocess треба трасувати в повному execution graph.
Ці старі лічильники не можна змішувати з поточним статичним зрізом вище.

`.internal/firmware/dependencies/sources.lock.json` зараз прямо фіксує `self_contained_build_verified=false`
та `nested-recipes-pending`. Отже, provenance частини залежностей і
самодостатня/offline збірка лишаються окремими задачами; одне лише додавання
нових каталогів цього не вирішить.

### Historical IoT development evidence

For the archived IoT candidate, preserve vendor SDK MediaTek mt76x3
контракти, Main/Guest, MCU ACK protection, TX state machines, radio timing,
DMA ownership, `ra2` late-TxS recovery та обмежені тайм-аути. Ізольовані
candidate builds і host fixtures не є доказом production integration або
роботи на пристрої.

За status/evidence на HEAD `b185b1e` optional #1508/#1509 generic TEST TRX
містять stock MT7603; окремі ізольовані IoT TRX цих самих запусків містять
кандидатний payload. Це доводить ізольоване пакування конкретних кандидатів,
але не production promotion, збереження IoT-конфігурації після Apply чи
фізичне runtime-приймання. Подальші exact-HEAD Standard #1517, ABI #993 та
optional peer82 #1518/#1519 успішні за GitHub job status; optional compile та
upload кроки пройшли. CAKE-check artifact лише в #1519 і його відсутність у
#1518 разом з умовами workflow підтримує mapping #1518=SQM excluded,
#1519=SQM profile. Dispatch inputs і звіти напряму не читалися; ZIP-кандидати
не unpacked, TRX hashes не перевірені. Див. верхній запис `PROJECT_STATUS.md` та
`docs/iot/WR1200JS-ACCEPTANCE.md`.

### Перевірена межа між IoT-кандидатом і production image — 2026-11-23

На HEAD `b185b1e317f70716ef401378d2b703c8596c4f89` workflow запускає
`tools/iot/ci-compile-merged-candidate.sh` лише за `run_candidate_checks` та
`candidate_scope=iot|all` (`.github/workflows/build-padavan-4.4-wr1200js.yml`).
`tools/iot/ci-stage-candidate-romfs.sh` створює окремий тимчасовий ROMFS/TRX,
перевіряє його, а сформований звіт навмисно фіксує
`production_promoted=false` і `physical_runtime_verified=false`. Перевірка
#1508/#1509 підтверджує, що їхні generic TEST TRX лишилися зі stock MT7603,
тоді як ізольовані candidate TRX містять окрему IoT-пару. Успішний optional
image gate не закриває IoT у звичайному релізному образі.

Наступний firmware-крок — спроєктувати й перевірити точку інтеграції
production ROMFS/build для обох Classic профілів: узгодити exact source та
kernel config, RC/httpd/iappd/module payload, CAKE defaults/control, image
contents і звичайні release gates. Лише після такого source/target/image
ланцюга можна розглядати production promotion. Фізичне приймання залишається
окремим і не виконується без прямого дозволу власника.

Для кожної функції й плати розділяти докази:

1. source/contract review;
2. host tests або native fixtures;
3. target compilation;
4. перевірка точного image/ROMFS/TRX та SHA;
5. фізичне runtime-приймання з окремим дозволом.

Нижчий рівень не замінює вищий.

## 3. Порівняння з nilabsent/padavan-ng

Поточний upstream `master` перевірено read-only 2026-11-23; `git ls-remote`
повернув `c29b12da69b1593a6e8cf65cd43767fc99bb6386`. Upstream містить повний
Padavan Linux 3.4 tree, vendor board profiles, crosstool-NG toolchain source,
root `Dockerfile` і `docker-compose.yml`. Його Dockerfile створює середовище
Ubuntu 24.04, клонує `nilabsent/padavan-ng` у контейнер та завантажує окремий
готовий toolchain. Цей workflow збирає інший source tree, не наш pinned
4.4.198 checkout.

| Область | Підхід upstream | Що застосувати в Padavan 4.4.198 NG |
|---|---|---|
| Корінь і source tree | Повні `trunk/`, `toolchain/` та bootloader source. | Зберегти assembly-layer і власну історію; не копіювати повний trunk або uboot. |
| Плати | Великий набір `trunk/configs/boards/` і templates. | Розвивати чинний `.internal/firmware/boards/boards.json` + `.internal/firmware/boards/profiles/` та per-board hardware/capability evidence; не заводити другий каталог admission. |
| Kernel і Wi-Fi | Linux 3.4 та vendor drivers. | Не переносити kernel configs, driver assumptions або flash constants між 3.4/4.4 і різними платами. |
| Toolchain | crosstool-NG source у upstream repository. | Утримувати існуючі pinned 4.4-compatible toolchain profiles; закрити їхню provenance й відтворюваність окремими доказами. |
| Packages/services | Компонентні джерела, recipes і web controls. | Переносити лише конкретну потрібну реалізацію з pinned provenance, залежностями, capability gates, service lifecycle та image checks. |
| CI/container | Dockerfile і Compose створюють інтерактивне Ubuntu-середовище та окремо клонують upstream; на перевіреній ревізії `.github/workflows` не знайдено. | Зберегти власний GitHub Actions assembly workflow і exact-SHA gates; контейнеризувати лише за окремим доведеним build-contract. |
| Архітектурні межі | Багато vendor/board директорій через повне дерево. | Використовувати межі `board`, `SoC`, `component`, `service`, але створювати нову межу лише з реальним кодом, callers і перевірками. |

Спільна користь — чітке володіння платами, компонентами й залежностями та
перевірювана збірка. Відмінність базового kernel tree принципова: upstream
є джерелом архітектурних ідей, а не донором для механічного merge.

`.internal/firmware/dependencies/sources.lock.json` розрізняє pinned nilabsent package/MT7620-radio donor
`d2c5846299949c57a4e867284069900b561dd2a4` (повна копія донора не підтверджена)
і пізніший read-only upstream comparison
`c29b12da69b1593a6e8cf65cd43767fc99bb6386`. Активний Linux 4.4 base окремо
pinned на `vipshmily/padavan-4.4@c25283e...`; жоден із цих порівняльних SHA
автоматично не змінює build input.

## 4. Цільова архітектура

Зберігати явні межі між такими областями, використовуючи наявні шляхи як
початкові canonical locations:

| Область | Цільова відповідальність | Правило інтеграції |
|---|---|---|
| Core System | Pinned Padavan 4.4 base і мінімальні локальні adaptations. | Не створювати паралельну копію core; зміни vendor source мають бути відтворювані та version-sensitive. |
| Hardware Support | Board identity, DTS, flash/Factory, GPIO, radio та capability. | Кожна плата має власні перевірені hardware inputs; спільний SoC не доводить сумісність плати. |
| Network Stack | Спільний kernel/userspace network path та board/service integration. | Пакет має описувати залежності, firewall, routing, rollback та IPv4/IPv6 поведінку. |
| Wireless Stack | Vendor radio drivers, Main/Guest/IoT, radio lifecycle. | Зберігати ACK, DMA, TxS та ownership інваріанти; окремо доводити build, image і RF behavior. |
| Configuration Management | Board config, NVRAM schema/defaults, validation і persistence. | Один явний власник кожного ключа; заводський default не перезаписує вибір користувача. |
| Service Management | RC hooks, start/stop/apply, firewall та observed state. | Безпечні транзакції, обмежені очікування, точне відновлення й різниця між requested та observed state. |
| WebUI та API | Чинний Classic UI і authenticated backend contracts. | Показувати лише можливості з підтриманим kernel/driver/backend/config/image шляхом. Modern assets залишаються довідковими, не firmware delivery scope. |
| Build System | Pinned source, ordered transformations, toolchain та board-specific images. | Машинно перевірювані inputs/outputs; не змінювати workflow без caller graph і regression evidence. |
| Testing & Diagnostics | Host, target, image, CI failure diagnostics і runtime evidence. | Результат має посилатися на exact source SHA, inputs, board/profile та рівень доказу. |
| Documentation | Один стратегічний план плюс точні портові контракти, status і evidence. | Детальні технічні контракти лишаються поруч із компонентами; не вести паралельні дорожні карти. |

## 5. Що модернізувати й що зберегти

### Модернізувати поступово

- Описати реальний transformation graph: input, anchor/precondition, output,
  caller, condition, working directory та inverse/verification gate.
- Після повного графа визначити повторювані utilities й package boundaries;
  переносити код лише за доведено еквівалентних inputs/outputs і наявних
  regression fixtures.
- Перевірити, чи варто розвивати єдиний component manifest для dependencies,
  selectors, staged files, runtime entrypoints і image gates. Спочатку
  зіставити наявні manifests; не вводити дубльовану schema.
- Закрити nested source/dependency inventory та ліцензійні/provenance gaps,
  перш ніж заявляти self-contained або offline build.
- Підтримувати capability manifest кожної плати на одному шляху з перевіркою
  відповідності build config, backend, ROMFS і WebUI.
- Скоротити повторні workflow details лише після збереження exact-SHA,
  conditional lane і failure-artifact semantics.

### Зберегти без регресій

- Linux 4.4.198 pinned vendor base, робочі board files, DTS, Factory/calibration
  та image-size gates WR1200JS.
- Preserve Main/Guest behavior, driver resource ownership, ACK protection and radio timing. Retain IoT source and evidence separately.
- Band Steering і Zapret2 залишаються обов'язковими в обох Classic профілях;
  перевіряти їхні selector, backend/service та фінальний ROMFS окремо для кожного
  профілю. Поточне Zapret2 source-to-image evidence — build #586; фізичний runtime
  лишається окремим gate.
- Classic-only firmware UI та двопрофільний CAKE/SQM scope власника.
- Збережені налаштування, доступ до роутера, package licenses, source history,
  test fixtures і evidence.
- Ізоляцію unaccepted candidates від звичайного production image та окреме
  фізичне приймання.

## 6. Єдина послідовна дорожня карта

1. **Зафіксувати достовірний baseline.** Звірити current main, правила,
   поточний IoT acceptance ledger, release profiles і всі локальні зміни;
   класифікувати документи без видалення портових матеріалів.
2. **Qualify WR1200JS firmware.** Verify Standard without CAKE/SQM first, then the separate CAKE/SQM profile. Verify image contents and ordinary Classic settings and services. Physical acceptance requires separate owner authorization.
3. **Спроєктувати й зафіксувати component contracts.** Визначити власника
   board, service, wireless, configuration та API меж на основі реальних
   callers і capability evidence.
4. **Модернізувати build graph.** Пройти ordered transformations і залежності;
   лише потім вибрати невеликі безпечні extraction-и з regression coverage.
5. **Уніфікувати configuration/service lifecycle.** Перевірити NVRAM schema,
   defaults, Apply/save, firewall, observed state і failure recovery на
   підтриманих компонентах.
6. **Уточнити Classic UI та API за capabilities.** Прибирати лише підтверджені
   dead controls/assets після перевірки backend, config і image; не відновлювати
   Hybrid Modern як поточну firmware вимогу.
7. **Розширювати hardware support окремими портами.** Після WR1200JS acceptance
   провести власний hardware, driver, image і runtime цикл для Mi Mini; не
   успадковувати WR1200JS layout. Майбутні CI matrix jobs мають явно задавати
   board, config, source revision, port entry point і image verifier; ізолювати
   source/ROMFS per job; збирати effective configs, checksums, product ID, CRC та
   partition bounds; збій однієї плати не повинен скасовувати інші. Linux 3.4
   fallback, якщо колись потрібен, позначається окремо і не є Linux 4.4 port.
8. **Стабілізувати та оцінювати довгу модернізацію.** Відтворювані exact-SHA
   builds, ліцензії/provenance, розмір образу, regression gates і потім — лише
   окремо погоджене рішення щодо kernel upgrade чи offline build.

Це один послідовний план. Нові окремі фази/roadmaps не створюються; дочірні
технічні документи залишаються специфікаціями та evidence, не конкурентними
планами.

## 7. Критерії готовності

- Record exact Git SHA, effective config, TRX size and SHA-256, and verified ROMFS for each Classic profile. Standard and SQM exclude isolated IoT. The dedicated IoT profile includes ra2 and its profile lifecycle. Device evidence for ra2 comes from build #1704 under the current release baseline.
- Жоден WebUI control не пропонує непідтриману функцію; capability manifest
  узгоджений з конфігурацією та образом.
- Source/toolchain/nested dependencies мають перевірене походження й хеші;
  self-contained/offline status заявляється лише після реальної відтворюваної
  збірки з owned inputs.
- Зміни архітектури мають конкретну користь, описаний caller graph, regression
  coverage та exact-SHA CI. Немає втрат board data, config, licenses чи evidence.
- Mi Mini не переходить у build admission до власного image та runtime
  acceptance. Жодних непогоджених змін реального пристрою.

## 8. Джерела істини

- `AGENTS.md` — обов'язкові правила та чинний scope.
- [Стан проєкту](PROJECT-STATUS.md) — поточна робота, докази й наступний крок.
- `docs/BUILD-SYSTEM.md`, `docs/REPOSITORY-ARCHITECTURE.md`,
  `docs/REPOSITORY-STRUCTURE.md` — активний build/architecture map.
- `docs/BOARD-PROFILE-ARCHITECTURE.md`, `.internal/firmware/boards/boards.json`,
  `tools/wifi-capabilities/boards/` — board admission і capability.
- `docs/REPOSITORY-MIGRATION-REPORT.md` — завершений попередній migration audit;
  `docs/donor-audits/README.md` — збережені findings за окремими донорами.
- `docs/PROJECT-DELIVERY-SCOPE.md` — чинні портові вимоги з датованими
  історичними рішеннями; не видаляти без розбору.
- `docs/iot/WR1200JS-ACCEPTANCE.md` та `docs/IOT-WIFI-IMPLEMENTATION-CONTRACT.md`
  — IoT acceptance та resource contracts.
- `.internal/firmware/dependencies/sources.lock.json` — source provenance і поточний статус самодостатності.
- nilabsent donor (перевірена ревізія `c29b12da69b1593a6e8cf65cd43767fc99bb6386`):
  [repository tree](https://github.com/nilabsent/padavan-ng/tree/c29b12da69b1593a6e8cf65cd43767fc99bb6386),
  [Dockerfile](https://github.com/nilabsent/padavan-ng/blob/c29b12da69b1593a6e8cf65cd43767fc99bb6386/Dockerfile),
  [README](https://github.com/nilabsent/padavan-ng/blob/c29b12da69b1593a6e8cf65cd43767fc99bb6386/README.md).

## 9. Консолідація попередніх планів — виконано 2026-11-23

Власник погодив вилучення цих семи локальних планів після перенесення потрібного
змісту та оновлення посилань. Нижче зафіксовано їхню ідентичність і місце
збереження висновків; видалення не охоплювало source, конфігурації, патчі,
портові acceptance-документи або evidence.

| Вилучений файл | Початковий розмір / SHA-256 | Збережений зміст |
|---|---:|---|
| `docs/REPOSITORY-MIGRATION-PLAN.md` | 8126 B / `5363389749bbe2d664e079acfb6a15df882e3853044ebd4396b6b93778929b92` | Завершені зміни, CI та image evidence — у `docs/REPOSITORY-MIGRATION-REPORT.md`; поточна архітектура й послідовність — у цьому плані. |
| `docs/REPOSITORY-PHASE1A-START-2026-11-08.md` | 2270 B / `c30302ba90a2301aee66c928e9037acc87114a23a24e577dc8910bf3ffd3ecf2` | Статичні лічильники й обмеження execution graph — у розділі 2; детальний локальний inventory JSON та генератор збережені. |
| `docs/NILABSENT-ARCHITECTURE-ANALYSIS.md` | 3149 B / `4e8a5bbbe856e5e7454a896c049067f45a54d9bca5c6e8fbbb441cc17ebd83c7` | Порівняння за перевіреною ревізією, межа 3.4/4.4 та рішення про Docker, toolchain і board ownership — у розділі 3; pinned donor залишається в `.internal/firmware/dependencies/sources.lock.json`. |
| `docs/ZAPRET2-WR1200JS-INTEGRATION-PLAN.md` | 4816 B / `daabadbb5e9aa37aa7a24612ef39c5fed0c5be26c15aa477d6314cd8cc59ac03` | Старий план замінено фактичним source-to-image evidence у `docs/evidence/WR1200JS-BUILD586-ZAPRET2-2026-10-25.md` та source/license inventory у `docs/ZAPRET2-SOURCE-BASE.md`; device runtime не підтверджено. |
| `docs/optional-adb-plan.md` | 1413 B / `04d2cdcd8259a5258ba80dfba323ee49997ebc98c5ac7fec20d989b16555a5db` | Це був невиконаний необов'язковий порт; код, конфігурацію та selector не змінювали, поточний ADB delivery не заявляється. |
| `docs/MULTI-BOARD-BUILD-PLAN.md` | 2269 B / `d5e19be3b6fbcf61578849f97c612e1e74f44659bd72add8ade1d1dab4e9e62c` | Admission, явні matrix inputs і per-board image gates збережені в `docs/BOARD-PROFILE-ARCHITECTURE.md` та розділах 4/6 цього плану. |
| `docs/DONOR-ADOPTION-PLAN.md` | 8480 B / `196884d128a2f90317edb412f61b5c920b80654bbaa056bb494a7f6cd70082cf` | Індивідуальні висновки й source provenance лишаються в `docs/donor-audits/`; загальна черга імпорту скасована, автоматичне перенесення не дозволене. |

`docs/REPOSITORY-MIGRATION-REPORT.md`, `docs/BOARD-PROFILE-ARCHITECTURE.md`,
per-donor audit records, `docs/ZAPRET2-SOURCE-BASE.md`, #586 evidence, усі
untracked evidence JSON, IoT/driver documents, source archives і робочі зміни
збережені. Це локальне видалення документаційних планів; commit і push не
виконувалися.
