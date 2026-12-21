# Стан проєкту

## Прошивки та перевірки

- **Поточний випуск WR1200JS.** За чинним рішенням власника готуємо Classic
  Standard з основною та гостьовою Wi-Fi без CAKE/SQM і окремий Classic SQM
  із заводським OFF. Для поточної перевірки використовуємо Standard lane.
  Профіль ra2, його WebUI, вихідний код і докази попередніх збірок
  зберігаються як історія розробки. Наведені нижче результати релізу №39
  описують уже опубліковані образи.


- **YOUHUA WR1200JS.** Реліз [Classic №39](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39) містить Standard, SQM та IoT. Фізичне приймання IoT зараховано за [№1704](iot/WR1200JS-IOT-RESTART-GAPS.md). Точні межі перевірок і дії після змін ra2 описано в [релізній політиці](WR1200JS-RELEASE-BASELINE.md) та [посібнику користувача](WR1200JS-RA2-USER-GUIDE-UK.md). [PR №42](https://github.com/Andrzej1973/padavan-4.4.198/pull/42) закріпив IoT як стабільний профіль збірки.
- **Xiaomi Mi WiFi Mini (R1CM).** [Попередній реліз №92](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build92) пройшов перевірки CI. На обладнанні його не перевіряли. [Стан порту](mi-mini-port-status.md).
- **Xiaomi Mi Router 4 (R4).** [Попередній реліз](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/xiaomi-r4-classic-82a0455b) містить Standard, SQM та IoT однієї ревізії. Усі три пройшли CI, фізичного тестування не було. Інтеграцію каталогу [злито в main](https://github.com/Andrzej1973/padavan-4.4.198/pull/44). [Перший спільний запуск із R4](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50625249946) розпочато.

- **ASUS RT-AC1200GU.** [Попередній реліз](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/rt-ac1200gu-classic-aeac05c1) містить Standard, SQM та IoT. Усі три пройшли [спільну збірку](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50685273616). На обладнанні не перевіряли. Наступна модель — SNR-CPE-ME1. [Стан порту](RT-AC1200GU-PORT.md).

## Наступні плати

[Аудит документації та черга дев’яти моделей](POTENTIAL-FIRMWARE-RECIPIENTS.md).

## Збірка й робочі копії

- [Система збірки](BUILD-SYSTEM.md) описує каталог плат, рецепти, нумерацію та артефакти. [Спільна збірка після PR №43](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50619520376) завершилася успішно для WR1200JS і Mi Mini.
- Над репозиторієм працюють власник і Дарія. Дарія користується власним комп’ютером. Спільні зміни передаються через GitHub. Перед редагуванням звірити гілку, HEAD, стан робочої копії та PR. Після завершення зафіксувати результат, перевірки, відкриті питання й наступний крок. [Правила репозиторію](../AGENTS.md) · [Внесення змін](../CONTRIBUTING.md).

## Історичні записи

Попередні журнали збережено в Git разом із датованими спостереженнями й результатами перевірок. Для поточного стану використовуйте цей документ і відповідні звіти.

- [Журнал стану](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/PROJECT_STATUS.md)
- [Журнал передачі роботи](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/CODEX_HANDOFF.md)
- [Попередні правила координації](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/AGENT-HANDOFF-RULES-SOL-DEEPSEEK.md)
- [Історія координації](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/EXECUTION-ROLE.md)
- [Попередня стартова інструкція](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/docs/AGENT-BOOTSTRAP.md)
