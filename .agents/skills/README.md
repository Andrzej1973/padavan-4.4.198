# Централізовані Agent Skills

Локальні копії Skills винесені до окремого репозиторію. Єдине канонічне джерело:

- Repository: [Andrzej1973/padavan-cc-switch-skills](https://github.com/Andrzej1973/padavan-cc-switch-skills)
- Каталог: [`skills/`](https://github.com/Andrzej1973/padavan-cc-switch-skills/tree/63fda5628b4f68dde2bb3a6ed21f311697d2cf89/skills)
- Закріплений commit: [`63fda5628b4f68dde2bb3a6ed21f311697d2cf89`](https://github.com/Andrzej1973/padavan-cc-switch-skills/commit/63fda5628b4f68dde2bb3a6ed21f311697d2cf89)
- Реєстр: [`manifest.json`](https://github.com/Andrzej1973/padavan-cc-switch-skills/blob/63fda5628b4f68dde2bb3a6ed21f311697d2cf89/manifest.json)
- Версія реєстру: `1.1.0`; у закріпленому стані доступно 17 Skills.

## Перенесені з цього репозиторію

- [`padavan-major-project-audit`](https://github.com/Andrzej1973/padavan-cc-switch-skills/blob/63fda5628b4f68dde2bb3a6ed21f311697d2cf89/skills/padavan-major-project-audit/SKILL.md)
- [`padavan-webui-integration`](https://github.com/Andrzej1973/padavan-cc-switch-skills/blob/63fda5628b4f68dde2bb3a6ed21f311697d2cf89/skills/padavan-webui-integration/SKILL.md)

Їхні файли перенесені без зміни вмісту: Git blob SHA збережені.

## Правило використання

Перед роботою переглядай маніфест і описи всіх Skills. Застосовуй усі доречні до завдання Skills з центрального репозиторію; за потреби комбінуй їх. Рекомендуй інші Skills із цього каталогу, коли вони допомагають виконати задачу краще. Не запускай нерелевантні процедури лише формально.

У CC Switch додай репозиторій із такими параметрами:

| Setting | Value |
|---|---|
| Owner | `Andrzej1973` |
| Repository | `padavan-cc-switch-skills` |
| Branch | `main` |
| Subdirectory | `skills` |

Оновлення зовнішніх Skills не підтягуються непомітно: перед використанням новішої версії перевір зміни, онови закріплений commit тут і в `AGENTS.md`, а також повторно перевір сумісність.

## Історична примітка

`docs/webui/checkpoint.json` зберігає незмінний список файлів старого знімка WebUI. Згадка попереднього шляху `.agents/skills/padavan-webui-integration/SKILL.md` у цьому файлі є історичним записом стану на дату знімка, а не активною залежністю.
