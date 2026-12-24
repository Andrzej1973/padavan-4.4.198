# Стан проєкту

## Прошивки та перевірки

- **Загальне правило toolchain.** Усі firmware workflow та пакувальники тепер вимагають архів із [toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1), SHA-256 `96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f`. Старі Release сторінки toolchain видалені. Їхні Git-теги та датовані докази залишені в історії.
- **YOUHUA WR1200JS.** Реліз [Classic №39](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39) містить Standard, SQM та IoT, але він передує поточному toolchain і є попередньою збіркою. Потрібна заміна з новим compiler pin. Фізичне приймання IoT зараховано за [№1704](iot/WR1200JS-IOT-RESTART-GAPS.md). Межі перевірок і дії після змін ra2 описані в [релізній політиці](WR1200JS-RELEASE-BASELINE.md) та [посібнику користувача](WR1200JS-RA2-USER-GUIDE-UK.md). У main bundle run [№51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536) Standard та IoT пройшли, SQM упав на завантаженні SSP toolchain; спільний ZIP не сформований.
- **Xiaomi Mi WiFi Mini (R1CM).** [Попередній prerelease №92](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build92) передує поточному toolchain і є історичним артефактом. Потрібна заміна з новим compiler pin. На обладнанні його не перевіряли. [Стан порту](mi-mini-port-status.md).
- **Xiaomi Mi Router 4 (R4).** Публічного release зараз немає. У main bundle run №51329192536 Standard і SQM завершилися, IoT упав під час повторного запуску одноразової підготовки драйвера. Локальний probe тепер перевіряє готовий receipt спільної підготовки замість повторного застосування перетворень.
- **ASUS RT-AC1200GU.** Публічного release немає. У main bundle run [№51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536) три профілі та пакувальник завершилися успішно з SSP toolchain. Публікація заблокована загальним збоєм інших плат. [Стан порту](RT-AC1200GU-PORT.md).
- **SNR-CPE-ME1 та Xiaomi Mi Router 3G v2.** У run №51329192536 пакувальники впали через відсутній імпорт `zipfile`; виправлення вже внесене. SNR повернуто в активну чергу з оригінальною MT7610E BTM реалізацією та image gate. Run [№51446795653](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51446795653) зібрав і запакував Standard, SQM та IoT; звіти 802.11v кожного профілю — PASS. На роутері не тестувалося. Спільний firmware Release не створюється; ZIP SNR входить до ручного bundle, коли image gates проходять. Для Mi Router 3G v2 MT7612E WNM та final image report є в пакувальнику. Статуси: [SNR](SNR-ME1-PORT.md) · [Mi Router 3G v2](MI-R3GV2-PORT.md).

**Ручне пакування без firmware Releases.** `router-firmware-bundle.yml` запускається лише вручну з `main`; `rebuild_all` за замовчуванням перебудовує всі шість плат. Пакувальники створюють board ZIP-и, агрегатор додає manifest і контрольні суми, а Actions artifact зберігається три дні. GitHub Release, release tags і Packages не створюються. SNR входить до ZIP після успішних MT7610E WNM image gates.

**Nilabsent upstream updates.** Останній watcher [№51549078950](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51549078950) завершився успішно 24 грудня 2026 року на `main` SHA `d828f9ba23ef205d46ad9ad17b540b6a041b3d7e`. Пошук відкритих issues за `Nilabsent` не повернув сповіщень. CI-check пройшов; звітного артефакту run не створив.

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
