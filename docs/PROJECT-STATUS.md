# Стан проєкту

## Прошивки та перевірки

- **Загальне правило toolchain.** Усі firmware workflow та пакувальники тепер вимагають архів із [toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1), SHA-256 `96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f`. Старі Release сторінки toolchain видалені. Їхні Git-теги та датовані докази залишені в історії.
- **YOUHUA WR1200JS.** Реліз [Classic №39](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39) містить Standard, SQM та IoT, але він передує поточному toolchain і є попередньою збіркою. Потрібна заміна з новим compiler pin. Фізичне приймання IoT зараховано за [№1704](iot/WR1200JS-IOT-RESTART-GAPS.md). Межі перевірок і дії після змін ra2 описані в [релізній політиці](WR1200JS-RELEASE-BASELINE.md) та [посібнику користувача](WR1200JS-RA2-USER-GUIDE-UK.md). У main bundle run [№51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536) Standard та IoT пройшли, SQM упав на завантаженні SSP toolchain; спільний ZIP не сформований.
- **Xiaomi Mi WiFi Mini (R1CM).** [Попередній prerelease №92](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build92) передує поточному toolchain і є історичним артефактом. Потрібна заміна з новим compiler pin. На обладнанні його не перевіряли. [Стан порту](mi-mini-port-status.md).
- **Xiaomi Mi Router 4 (R4).** Публічного release зараз немає. У main bundle run №51329192536 Standard і SQM завершилися, IoT упав під час повторного запуску одноразової підготовки драйвера. Локальний probe тепер перевіряє готовий receipt спільної підготовки замість повторного застосування перетворень.
- **ASUS RT-AC1200GU.** Публічного release немає. У main bundle run [№51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536) три профілі та пакувальник завершилися успішно з SSP toolchain. Публікація заблокована загальним збоєм інших плат. [Стан порту](RT-AC1200GU-PORT.md).
- **SNR-CPE-ME1 та Xiaomi Mi Router 3G v2.** У run №51329192536 пакувальники впали через відсутній імпорт `zipfile`, виправлення внесене раніше. Повторна перевірка upstream `master` Nilabsent на `a1004d9` підтвердила, що MT7610E досі не має WNM/802.11v. MT76x2 WNM файли мають обмеження Ralink щодо змін без попередньої письмової згоди; перенесення коду не робилося. Рішення власника: порт SNR WNM відкласти; SNR лишається поза спільним релізом, доки немає ліцензованої реалізації й успішної перевірки готового образу. 23 грудня на гілці `codex/mi4-band-steering-repair` додано оригінальну реалізацію MT7610E 802.11v BTM (GPL-2.0-only, без коду MT76x2) і SNR image gate. CI run [№51444397363](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51444397363) скомпілював і злінкував новий код у всіх трьох профілях. Образи зупинилися на Inadyn: `prepare-inadyn.py` із `d10ca484` не розпаковував 2.13.0, а це стосувалося всіх рецептів. Після виправлення run [№51446795653](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51446795653) на `92335f4a` зібрав і запакував Standard, SQM та IoT. Звіт 802.11v кожного профілю — PASS. Реліз не публікувався за вказівкою Дарії. Фізичне приймання — окремий етап. [Звіт](evidence/SNR-MT7610E-WNM-BTM-2026-12-23.md). Для Mi Router 3G v2 MT7612E WNM додано до локальних змін. Статуси: [SNR](SNR-ME1-PORT.md) · [Mi Router 3G v2](MI-R3GV2-PORT.md).

**Спільний релізний gate.** Автоматичне створення релізів перенесено в один job після успішного складання повного bundle. Для ручної публікації з `main` досить `publish_releases=true`, якщо успішний bundle вже має всі шість ZIP для точного SHA. `rebuild_all=true` потрібен, коли останній успішний bundle старіший або артефактів бракує. Локальні перевірки SSP manifest, ZIP-контрольних сум, пакувальників, workflow YAML, MI-4 source order та aggregate release validator пройшли. Змінений workflow ще не зібраний CI. Нові firmware Releases ще не створювалися.

**Nilabsent upstream updates.** Останній watcher [№51361469736](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51361469736) завершився успішно 23 грудня 2026 року на SHA `d828f9ba`. Нових відкритих issue-сповіщень із позначкою Nilabsent на час перевірки немає.

**Звірка WR1200JS і реципієнтів.** Додано локальний фінальний-ROMFS gate для OpenSSL, curl, Inadyn, Dropbear і tcpdump. Він також перевіряє HTTP/3, коли QUIC увімкнений, та PCRE2 10.50, коли ввімкнений DNSMasq regex. Для вимкнених функцій звіт перевіряє відповідний профільний стан. Mi Mini TRX з run №51329192536 містить curl 8.9.0, Inadyn 2.12.0 та OpenSSL 1.1.1w, тож старий артефакт не відповідає поточному набору. Усі шість профілів ASUS і SNR з того самого run пройшли локальну перевірку OpenSSL 3.5, curl 8.24, Dropbear 2026.95 і tcpdump 4.99.7, але мали старий Inadyn. Нові workflows тепер готують 2.13.0 і вимагають звіт з образу. ASUS та Xiaomi Mi Router 3G v2 мають MT7612E 802.11v із фінальним image-gate; R4 і Mi Mini тепер також зберігають окремий звіт 802.11v у перевірці образу/ZIP. SNR лишається відкритим, бо його pinned MT7610E driver не містить WNM реалізації. Повторної CI-збірки цих локальних змін ще немає. [Детальний звіт](WR1200JS-RECIPIENT-UPDATE-AUDIT-2026-12-23.md).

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
