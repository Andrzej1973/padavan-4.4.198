# Журнал змін Padavan WR1200JS

## 2026-12-18 — WR1200JS Classic на базі №1704

Опубліковано Standard, SQM та IoT з ревізії `ff5ff54961` в одному ZIP. У папці кожного профілю поруч лежать TRX, конфігурація збірки та інструкція.
[Реліз і завантаження](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-1704-bundle) · [Збірка №37](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50348976104)

### Прошивка та інтерфейс

- Classic Standard з основною й гостьовою Wi-Fi, без CAKE/SQM та ізольованої IoT.
- Окремий Classic із CAKE/SQM, заводський стан OFF.
- Окремий Classic з ізольованою IoT 2,4 ГГц (ra2), без CAKE/SQM.
- Оновлено інструкцію прошивання й футер у Classic. Підсвітка IoT у верхній панелі відображає робочий стан мережі в IoT-образі.

### Збірка й документація

- Workflow збирає три образи з одного коміту і пакує їх в один ZIP із SHA-256. Окремий запуск одного профілю доступний вручну. [PR #18](https://github.com/Andrzej1973/padavan-4.4.198/pull/18)
- [Посібник WR1200JS і служб](docs/setup/WR1200JS.md) · [Інструкція ra2 українською](docs/WR1200JS-RA2-USER-GUIDE-UK.md) · [English ra2 guide](docs/WR1200JS-RA2-USER-GUIDE-EN.md)

### Перевірки IoT

На №1704 підтверджено зміну пароля IoT і підключення телефона з новим
паролем без перезапуску основного радіо. Для опублікованого пакета
перевірено три образи й контрольні суми. Фізичне приймання IoT зараховано
за звітом №1704. [Звіт Дарії](docs/iot/WR1200JS-IOT-RESTART-GAPS.md) ·
[Релізна політика](docs/WR1200JS-RELEASE-BASELINE.md)
