# Стан проєкту

**Обов’язково для наступної прошивки WR1200JS.** Додати до налаштувань
сервера WG2 перемикач доступу до DNS роутера. Вимога й критерії приймання
описані в [чеклісті VPN](VPN-PROFILES-ACCEPTANCE.md#dns-у-повному-тунелі-wg2).

## Прошивки та перевірки

- **Загальне правило toolchain.** Усі firmware workflow та пакувальники тепер вимагають архів із [toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1), SHA-256 `96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f`. Старі Release сторінки toolchain видалені. Їхні Git-теги та датовані докази залишені в історії.
- **YOUHUA WR1200JS.** Реліз [Classic №39](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39) містить Standard, SQM та IoT, але він передує поточному toolchain і є попередньою збіркою. Потрібна заміна з новим compiler pin. Фізичне приймання IoT зараховано за [№1704](iot/WR1200JS-IOT-RESTART-GAPS.md). Межі перевірок і дії після змін ra2 описані в [релізній політиці](WR1200JS-RELEASE-BASELINE.md) та [посібнику користувача](WR1200JS-RA2-USER-GUIDE-UK.md). У main bundle run [№51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536) Standard та IoT пройшли, SQM упав на завантаженні SSP toolchain; спільний ZIP не сформований.
- **Xiaomi Mi WiFi Mini (R1CM).** [Попередній prerelease №92](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build92) передує поточному toolchain і є історичним артефактом. У run #43 діагностична ROMFS-збірка впала, бо Classic IPSet сторінку не було включено перед перевіркою меню. Інтеграцію і фінальний image gate виправлено в очікуваних змінах. На обладнанні його не перевіряли. [Стан порту](mi-mini-port-status.md).
- **Сім плат MT7621 за рецептом WR1200JS.** Xiaomi Mi Router 4, ASUS RT-AC1200GU, Xiaomi Mi Router 3G v2, Xiaomi Mi Router 3G, Newifi D1, Newifi D2 і TOTOLINK A3004NS: run [№51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) на `75f7797bdd5788fdb9ebd6462bd744e554b1233c` зібрав Standard, SQM та IoT, усі 21 збірка успішна. На обладнанні жодну з цих плат не тестовано. [Розміри, SHA-256 і межі перевірок](evidence/MT7621-RECIPIENTS-2026-12-24.md).
- **SNR-CPE-ME1.** Усі три профілі пройшли MT7610E WNM image gate в run №51446795653. На обладнанні порт не тестувався. Плату ще не переведено на спільний рецепт MT7621, тому її склад служб може відставати від WR1200JS. [Стан порту](SNR-ME1-PORT.md).

**Ручне пакування без firmware Releases.** `router-firmware-bundle.yml` запускається лише вручну з `main`; `rebuild_all` за замовчуванням перебудовує всі десять плат. Пакувальники створюють board ZIP-и, агрегатор додає manifest і контрольні суми, а Actions artifact зберігається три дні. GitHub Release, release tags і Packages не створюються. SNR входить до ZIP після успішних MT7610E WNM image gates.

**Перевірка ручного bundle #43.** Run [№51606102163](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163) на `main` SHA `e069f02921055d43da53232da66d9a07439858d1` завершився помилкою загального агрегатора. Збої MI Mini, MI-4, SNR і WR1200JS описані вище. ASUS RT-AC1200GU та Xiaomi Mi Router 3G v2 зібрали й запакували всі три профілі. Спільний `router-firmware-bundle` Artifact не створився, бо дочірні jobs інших плат завершилися помилкою. Зміни виправлень очікують злиття в `main`, після цього потрібен новий ручний bundle.

**Nilabsent upstream updates.** Останній watcher [№51624885285](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51624885285) завершився успішно 24 грудня 2026 року на `main` SHA `67181172972c8f12c5e8e1ab298f2a9bb3cce9ef`. Відкритих сповіщень немає. [Звірка змін Nilabsent з WR1200JS](evidence/MT7621-RECIPIENTS-2026-12-24.md#звірка-wr1200js-з-nilabsent).

**Звірка WR1200JS і реципієнтів.** Локальні workflow-перевірки відстежують версії служб у final ROMFS, HTTP/3/PCRE2 за активною конфігурацією та 802.11v для відповідних радіодрайверів. Усі три SNR профілі пройшли WNM image gate в run №51446795653; runtime/roaming на фізичному роутері не підтверджено. Останні зміни інших плат ще потребують нового спільного пакувального запуску з точним SHA. [Детальний аудит](WR1200JS-RECIPIENT-UPDATE-AUDIT-2026-12-23.md).

**Перевірка run #51350452872.** WR1200JS SQM зупинився у передкомпіляційній перевірці через тимчасово активний SQM selector у робочій копії профілю. Тест aggregate-release намагався валідовувати робочий конфіг як Standard. Він тепер читає каталог плат без повторної перевірки профілю. Пакування R4 не знаходило TRX через вкладений каталог `firmware-image`; пакувальник тепер читає payload з цього каталогу. Локальні перевірки для обох виправлень пройшли.

## Наступні плати

[Аудит документації та черга дев’яти моделей](POTENTIAL-FIRMWARE-RECIPIENTS.md).

## Збірка й робочі копії

- [Система збірки](BUILD-SYSTEM.md) описує каталог плат, рецепти, нумерацію та артефакти. [Спільна збірка після PR №43](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50619520376) завершилася успішно для WR1200JS і Mi Mini.
- Над репозиторієм працюють власник і Дарія. Дарія користується власним комп’ютером. Спільні зміни передаються через GitHub. Перед редагуванням звірити гілку, HEAD, стан робочої копії та PR. Після завершення зафіксувати результат, перевірки, відкриті питання й наступний крок. [Правила репозиторію](../AGENTS.md) · [Внесення змін](../CONTRIBUTING.md).

## Історичні записи

Застарілі діагностичні звіти за жовтень і листопад 2026 року доступні в [архівному зрізі Git](https://github.com/Andrzej1973/padavan-4.4.198/tree/25dc4257eb2cbab9171d34a12ca9ebe6d0d45331/docs/evidence).

Попередні журнали збережено в Git разом із датованими спостереженнями й результатами перевірок. Для поточного стану використовуйте цей документ і відповідні звіти.

- [Журнал стану](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/PROJECT_STATUS.md)
- [Журнал передачі роботи](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/CODEX_HANDOFF.md)
- [Попередні правила координації](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/AGENT-HANDOFF-RULES-SOL-DEEPSEEK.md)
- [Історія координації](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/EXECUTION-ROLE.md)
- [Попередня стартова інструкція](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/AGENT-BOOTSTRAP.md)
