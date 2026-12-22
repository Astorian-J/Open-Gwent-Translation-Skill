# Gwent Translation Skill

**[English](README.md)** | [中文](README.zh-CN.md) | [Polski](README.pl.md) | **[Русский](README.ru.md)**

> **Внимание:** это русскоязычный перевод документации, созданный машинным переводом и **требующий вычитки носителем русского языка**. Сам инструмент переводит только **английский ↔ китайский** (EN↔CN) — он не поддерживает русский ни как исходный, ни как целевой язык. Самая актуальная версия: [английская](README.md).

> Точный двунаправленный перевод контента по *Gwent: The Witcher Card Game* между английским и китайским — официальная карточная терминология, названия колод сообщества, сленг и естественный тон игроков Bilibili. Работает с любым AI-агентом или переводчиком-человеком.
>
> **Неофициальный фанатский проект — не связан с CD PROJEKT RED и не одобрен им.** Тексты карт загружаются при сборке из публичного api.gwent.one и не коммитятся в этот репозиторий; полные сведения об авторских правах/лицензии — в [NOTICE](NOTICE).

Машинный перевод контента по Гвинту ломается предсказуемым образом: официальные названия карт переводятся дословно, прозвища колод сообщества превращаются в бессмыслицу, английский сленг вроде "on steroids" или "sweet spot" становится абракадаброй, а весь текст звучит деревянно. Этот набор инструментов исправляет это трёхслойным конвейером: блокирует данные карт, направляет риторику и ловит остатки.

## Возможности

- **Двунаправленный и направленно-осознанный** — EN→CN с тоном сообщества игроков Bilibili (короткие рубленые фразы, активный залог); CN→EN в естественный английский, сохраняющий термины сообщества и не помечающий английские названия карт в собственном выводе как непереведённые остатки. Направление — обязательный аргумент каждой команды конвейера (`--direction encn` / `cnen`); от него зависят пакет перевода, блокировка терминов и шлюз. Скрипты не выводят направление из текста.
- **1381 карта, заблокированная дословно** — Официальное EN/CN-название каждой карты, категория, атрибуты (редкость / фракция) и текст способности загружаются из официальных данных CDPR и исполняются дословно. Данные карт никогда не переводятся заново. Данные карт загружаются при установке (запустите `install.sh` или `scripts/build_effect_reference.py --fetch`); они не коммитятся в репозиторий — см. NOTICE.
- **56 названий колод сообщества + 197 соревновательных терминов** — Прозвища, которые реально используют китайские игроки (大金北, 孽鬼跳松, 赤诚骑士北, 状态帝国...), а не дословные переводы.
- **Непереведённый вывод блокируется** — `finish` отклоняет вывод, который не стал переводом: китайский текст, оставшийся в переводе CN→EN, результат EN→CN, который в основном остаётся английским (оценивается по доле; известные пробелы см. в [AGENTS.md](AGENTS.md)), или дословную копию исходника. Проверяется и полным шлюзом, и шлюзом lite.
- **Инъекция сленга и жаргона** — Английский сленг (op, brick, tutor, mulligan, on steroids, sweet spot...) обнаруживается в исходнике и предварительно наполняется целевым переводом, чтобы перестать быть абракадаброй.
- **Сохранение риторики и тона** — Метафоры, гипербола и сарказм переводятся по *намерению*, а не слово в слово. "Loud design" не станет "слишком громким". Пакет также велит переводчику прочесть весь текст до того, как писать, разобраться, к чему относится каждая ссылка, и писать для читателя на целевом языке.
- **Трёхслойная защита** — Жёсткий слой исполняет данные карт дословно; мягкий слой направляет риторику и стиль; слой обнаружения ловит остатки и пропущенные термины в конце.
- **Независим от агента** — У каждого скрипта, кроме трёх скриптов сборки данных карт, есть флаг `--json` с унифицированным конвертом `{success, exit_code, data, errors}` (у `translate.py run` его нет, а `auto_pipeline.py pre` печатает только конверт). Работает с Claude Code, OpenClaw, Hermes или любым агентом. Только стандартная библиотека Python 3.10+, ноль зависимостей.

## До / После

| Исходный текст | Обычный машинный перевод | Этот инструмент |
|---|---|---|
| This build's sweet spot is at 8 provisions — loud design, on steroids. | 这个构建在8人口有甜点位置——大声的设计，在类固醇上。 | 这套的**甜点位**就在 8 人口——**存在感太强**，简直**打了鸡血**。 |
| Devotion Knights is the meta pick, but it bricks without a tutor. | 奉献骑士是元选择，但没有家庭教师它会变砖。 | **赤诚骑士北**是版本答案,没**检索**就会**卡手**。 |

(Примеры показывают EN→CN, поскольку инструмент работает с английским ↔ китайским.)

## Как это работает

Детерминированный двухэтапный конвейер — `translate.py` — оборачивает каждый автоматический шаг вокруг единственного шага перевода LLM, поэтому предобработку и финальный шлюз нельзя пропустить:

| Шаг | Что происходит | Кто запускает |
|---|---|---|
| 1. Prepare | Загружает ссылки, блокирует термины карт, вводит официальные эффекты + подсказки сленга, извлекает скелет формата → создаёт пакет перевода и печатает его | `translate.py prepare` (детерминированный) |
| 2. Перевод | Вы или ваш агент переводите, ведомые таблицей терминов из пакета | Единственный шаг LLM |
| 3. Finish | Жёсткий шлюз: остатки / непереведённый вывод / терминологический авторитет / Phase C / полнота перепроверяются; BLOCKED = не финализировать | `translate.py finish` (детерминированный) |

`auto_pipeline.py`, `phase_c_check.py`, `term_enforcer.py` и `completeness_guard.py` теперь **внутренние шаги** `translate.py` — не запускайте их вручную.

**Направление задаётся явно, а не угадывается.** Каждая команда конвейера принимает `--direction`: `encn` для EN→CN, `cnen` для CN→EN. Без него команда завершается с кодом 2 (ошибка аргументов, JSON-конверт не выводится). `finish` также отклоняет пакет, подготовленный для другого направления, — передавайте одно и то же значение обеим командам.

Данные карт **блокируются, а не предлагаются**: если название карты или официальный эффект встречается в источнике, перевод должен использовать официальную китайскую форму. Новые термины сообщества проходят через буфер проверки (`pending_terms.md`) перед окончательным принятием. Буфер — локальные данные пользователя: установка или обновление skill никогда его не сбрасывает.

## Три уровня: Pro / Lite / Flash

Навык поставляется в трёх уровнях, все устанавливаются вместе через `install.sh`.

Для **короткого чата** — сообщения в группах, комментарии в Discord / QQ / Kook, отдельные предложения — полный конвейер избыточен. Облегчённый навык **lite** (`gwent-translation-lite`) запускает тот же конвейер в чатовой форме: **две команды вокруг одного прохода перевода**.

1. **`prepare --lite`** — сохраняет исходник и строит чатовый пакет (блокировки терминов и подсказки по неоднозначностям и сленгу; статейные разделы удалены). `prepare` печатает пакет (вместе с таблицей блокировок) прямо в результат команды.
2. **Перевод** — тот же тон игроков Bilibili / нейтральный английский, официальные названия карт и терминов. Сначала прочтите сообщение целиком, пишите для читателя на целевом языке.
3. **`finish --lite`** — сохраняет перевод и запускает шлюз: только термины / остатки / непереведённый вывод / авторитет терминов. Нарушения по терминам содержат официальную формулировку; нарушение `untranslated` означает: переведите заново.

Исходник без подозрительных имён собственных ("gg wp") может пропустить prepare и сразу перейти к `finish --lite`. Обе команды, как и полный конвейер, требуют `--direction`. Lite переиспользует `scripts/` и `references/` основного навыка (ноль дублирования данных), поэтому работает с Claude Code, opencode и другими агентами.

| Контент | Навык |
|---------|-------|
| Длинные статьи (мета-отчёты, BC-предложения, разбор карт) | `gwent-translation-pro` (полный конвейер) |
| Сообщения чата, комментарии, отдельные предложения | `gwent-translation-lite` (чатовый шлюз) |
| Живой чат на полной скорости — один проход, самопроверка в том же ходу, без машинного шлюза | `gwent-translation-flash` (направление — из вашей просьбы или из языка фраз; ответ только на целевом языке; сначала таблица; жёсткие триггеры обязывают lookup полного корпуса) |

**flash** не имеет собственного шлюза: модель применяет правила и в том же ходе проверяет свой черновик. Направление берётся из вашей просьбы («翻成英文») или, если вы его не указали, из языка, на котором написаны фразы, — но не из названий карт; ответ пишется только на целевом языке, даже если вы обращались по-китайски. Названия карт, колод, термины и сленг, которых нет в таблице, перед использованием ищутся по полному корпусу (`lookup.py`): в CN→EN (имена, которые в исходнике уже написаны по-английски, копируются как есть), в EN→CN — при срабатывании жёсткого триггера. Эта самопроверка — дисциплина модели, а не машинный шлюз: когда перевод важен, используйте lite или pro.

Все три уровня устанавливаются вместе через `install.sh`. Интерфейс lite для агентов: [`lite/AGENTS.md`](lite/AGENTS.md).

## О потреблении токенов

Инструмент вводит заблокированную таблицу терминов, официальные эффекты карт и подсказки сленга для обеспечения точности. Полный прогон (prepare → перевод → finish) обрабатывает примерно **30–60K токенов** в зависимости от длины статьи — примерно **в 3 раза больше обычного перевода** (измерено ~31K на средней BC-статье; сама таблица терминов ~6K, основная масса — статья + справочные документы). Поскольку большая часть конвейера механическая (блокировка терминов, обнаружение остатков, проверка формата), он хорошо работает на **более дешёвых или бесплатных моделях** (Claude Haiku/Sonnet, GPT-4o-mini, DeepSeek и т.д.) или любом агенте с бесплатной квотой — вам не нужна самая дорогая модель.

*Количество токенов на основе измерения инъекции на этапе pre на реальной BC-статье; фактическое использование зависит от длины статьи.*

## Быстрая установка

```bash
curl -fsSL https://raw.githubusercontent.com/Astorian-J/Open-Gwent-Translation-Skill/main/install.sh | bash
```

Или клонируйте вручную — после этого ОБЯЗАТЕЛЬНО запустите `install.sh`. База данных карт (`card_names_4lang.json`, `effect_text.json`) — это данные CDPR под авторским правом и **не входят в репозиторий**; `install.sh` собирает её локально. Без этого skill не может блокировать названия карт:

```bash
git clone --depth 1 https://github.com/Astorian-J/Open-Gwent-Translation-Skill.git
cd Open-Gwent-Translation-Skill
bash install.sh
```

Требуется Python 3.10+. Нет сторонних зависимостей.

## Обновление

Одного `git pull` недостаточно: он обновляет только **pro**. Lite и flash — обычные копии `lite/*.md` и `flash/*.md`, а правила flash зависят от текущего `lookup.py`, поэтому pro нужно обновлять первым.

Самый простой способ — повторно запустить `install.sh` (та же команда, что выше): он делает fast-forward существующего клона pro, пересобирает данные карт и обновляет копии lite / flash. Ваш буфер проверки `pending_terms.md` сохраняется. Перед повторным запуском прочтите примечание о резервных копиях ниже.

Вручную:

```bash
cd ~/.claude/skills/gwent-translation-pro     # или использованный вами INSTALL_DIR
git pull --ff-only                            # 1. сначала pro: скрипты, документация, lookup.py
mkdir -p ../gwent-translation-lite ../gwent-translation-flash
cp lite/*.md ../gwent-translation-lite/       # 2. lite
cp flash/*.md ../gwent-translation-flash/     # 3. flash
```

Эти шаги не пересобирают данные карт. После патча игры с новыми картами повторно запустите `install.sh` либо выполните `python3 scripts/build_card_names_reference.py` и `python3 scripts/build_effect_reference.py` (они читают локальную базу карт; добавьте `--fetch`, чтобы скачать данные с api.gwent.one).

Если fast-forward не удаётся (или каталог не является git-клоном), `install.sh` удаляет каталог pro и клонирует заново с GitHub. Переносятся только `pending_terms.md` и `pending_terms.auto.md` — другие локальные изменения заранее сохраните в резервную копию. Держите её вне каталога skills или хотя бы не под именем, начинающимся с `gwent-translation-`: при каждом запуске `install.sh` удаляются соседние каталоги с таким префиксом, не относящиеся к трём уровням.

## Что нового

Текущая версия: **v1.0.0** (2026-12-22). Главное:

- `prepare` сразу печатает пакет перевода; в пакете новая секция «Context & Expression»: сначала прочитайте весь текст и используйте одни и те же названия.
- Исправлена группа ложных блокировок шлюза в обоих направлениях (множественное число имён карт, `no-unit`, выражения-названия колод, аббревиатуры фракций в названиях колод, китайские прозвища колод при переводе на английский).
- Новые блокировки: непереведённое `GN` в переводе и короткие прозвища колод, не совпадающие с таблицей терминов.
- Удалены параметры `--date` / `--type` и часть неиспользуемых скриптов — старые команды с этими параметрами теперь завершаются ошибкой; все команды используют `python3`.

Заметки о каждой версии: [RELEASE_NOTES.md](RELEASE_NOTES.md) и страница [Releases](https://github.com/Astorian-J/Open-Gwent-Translation-Skill/releases). Подробности каждой правки — в [references/changelog.md](references/changelog.md) (на китайском).
Узнать установленную версию: `git -C ~/.claude/skills/gwent-translation-pro describe --tags`. Результат ровно `v1.0.0` означает эту версию; суффикс вида `-3-g1a2b3c4` означает, что в копии есть более поздние коммиты.

## Использование

```bash
# Направление обязательно: encn = EN→CN, cnen = CN→EN.
# 1. Prepare — создайте пакет перевода (заблокированные термины, официальные эффекты, правила стиля)
python3 scripts/translate.py prepare source.md --direction encn

# 2. Переведите, используя сгенерированный source.pack.md (единственный шаг LLM), сохраните в translated.txt

# 3. Finish — жёсткий шлюз; перевод не финальный, пока это не пройдёт (PASS)
python3 scripts/translate.py finish translated.txt --source source.md --direction encn

# Повторная проверка готового перевода: prepare + finish одной командой
python3 scripts/translate.py run source.md --translated translated.txt --direction encn
```

Для CN→EN передавайте `--direction cnen` обеим командам. Команда без `--direction` завершается с кодом 2 и не выводит JSON-конверт. Добавьте `--json` к `prepare` или `finish` для машиночитаемого вывода (у `run` нет `--json`). Полный интерфейс агента: [AGENTS.md](AGENTS.md).

## Структура файлов

```
gwent-translation-pro/
├── SKILL.md                 # Claude Code workflow + constraints
├── AGENTS.md                # Agent-agnostic interface (commands / JSON / exit codes)
├── install.sh               # One-line installer
├── RELEASE_NOTES.md         # Что изменилось в каждой версии (для пользователей)
├── references/              # 24 reference & data files
│   ├── card_overrides.md       # Hand-maintained card aliases / renamed (committed)
│   ├── card_names_4lang.json   # Card names EN<->CN (build-time, gitignored)
│   ├── card_meta.json          # Card type / leader metadata (committed)
│   ├── terminology_map.md       # EN->CN terminology
│   ├── reverse_terminology_map.md  # CN->EN terminology
│   ├── keywords_map.md          # Keyword translations
│   ├── category_map.md          # Card categories (relict, construct...)
│   ├── card_attributes_map.md   # Rarity + faction names / aliases
│   ├── competitive_terms.md     # 56 deck names + 197 competitive terms / slang
│   ├── slang_map.md             # Slang / jargon hints (op, brick, tutor...)
│   ├── effect_text.json         # official ability text (build-time, fetched; see NOTICE)
│   ├── cn_fuzzy_fixes.md        # Chinese typo / abbreviation fixes
│   ├── correction_guide.md      # Translation rules
│   ├── common_pitfalls.md       # Common mistakes
│   ├── style_reference.md       # Style + rhetoric guidelines
│   ├── style_fingerprint.md     # Author style markers
│   ├── ambiguous_names.md       # Disambiguation (63 groups, machine-verified)
│   ├── version_map.md           # Version-specific terms
│   ├── phase_c_checklist.md     # Self-check rules
│   ├── translation_workflow.md  # Optional workflow background
│   ├── term_decisions.md        # Terminology ruling log
│   ├── pending_terms.md         # Terms awaiting review (runtime data, gitignored)
│   ├── pending_terms.template.md # Tracked template; installs seed the buffer from it
│   └── changelog.md             # Update history
├── scripts/                 # 15 scripts + shared core
│   ├── translate.py             # Main entry: prepare→translate→finish pipeline
│   ├── auto_pipeline.py         # Pre-processing (internal to translate.py)
│   ├── check_translation.py     # Residue + untranslated output + slang + structure checks
│   ├── completeness_guard.py    # Final gate
│   ├── phase_c_check.py         # Self-check
│   ├── term_enforcer.py         # Card data verification
│   ├── context_lock.py          # Context / abbreviation lock
│   ├── effect_verifier.py       # Official effect text check
│   ├── build_effect_reference.py      # Build effect_text.json (fetch-at-build: online/offline)
│   ├── build_card_names_reference.py  # Build card_names_4lang.json (--check: patch diff mode)
│   ├── build_card_meta.py       # Build card_meta.json (reproducible, byte-identical)
│   ├── lookup.py                # Term + card lookup (md tables + full 1381-card corpus)
│   ├── learn.py                 # Learn new terms
│   ├── health_check.py          # Integrity check (115 PASS)
│   ├── test_rebuild.py          # Behavior regression suite (64 tests)
│   └── _shared.py               # Shared logic (TermAuthority, run_utf8)
├── lite/                    # Облегчённый навык (перевод чата, 3 шага)
│   ├── SKILL.md                 # Определение навыка lite (перевод чата)
│   └── AGENTS.md                # Агент-независимый интерфейс lite
└── flash/                   # Flash-навык — живой чат (1 проход, самопроверка в ходе)
    └── SKILL.md                 # Определение навыка flash
```

## Ключевые термины

Небольшая выборка — полный набор в `references/`.

**Названия колод** (признанные сообществом):

| Английский | Китайский |
|---|---|
| Devotion Knights | 赤诚骑士北 |
| GN Movement | 孽鬼跳松 |
| Aristocrats | 状态帝国 |
| Lined Pockets Crimes | 罪行迪迦 |
| Blaze of Glory Eist Warriors | 荣耀圣焰征战 |

**Алиасы фракций**: Northern Realms → 北, Skellige → 岛, Monsters → 怪, Nilfgaard → 帝, Scoia'tael → 松, Syndicate → 迪迦.

## Пользователи Claude Code

Установите в `~/.claude/skills/gwent-translation-pro/` и перезапустите Claude Code. Триггеры: `/gwent-translation-pro`, "Gwent translation", "昆特牌翻译", "meta report translation", "平衡委员会". Как обновить установленную копию — см. [Обновление](#обновление).

`install.sh` устанавливает **все три уровня вместе**: основной `gwent-translation-pro`, `gwent-translation-lite` и `gwent-translation-flash`. Навык lite срабатывает на перевод чата / короткого контента (например, «昆特聊天翻译», "Gwent chat translation" — просьбы вроде «翻一下这句»); flash — когда важна скорость живого чата («昆特秒翻», "gwent flash translate").

## Содействие

1. Сделайте форк репозитория
2. Добавьте или обновите термины в `references/`
3. Новые термины сообщества должны пройти через `pending_terms.md`
4. Запустите `python3 scripts/health_check.py` перед отправкой
5. Откройте pull request

## Лицензия

См. [LICENSE](LICENSE).
