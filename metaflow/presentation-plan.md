# Metaflow — план презентации в Quarto (.qmd)

**Ветка:** `seminar` (от `main`).  
**Формат:** Quarto RevealJS-презентация в `metaflow/` (`presentation.qmd` + локальный SCSS), 12 слайдов, 20 минут.  
**Фокус:** `Metaflow` как Python-фреймворк для data/ML-пайплайнов; граф flow, артефакты и возобновление запуска.  
**Источники:** официальная документация `docs.metaflow.org` + требования семинара 3.3 с сайта курса + подготовленный пользователем текст/ассеты.  
**Без живого демо:** вместо запуска показываем схему flow, ключевые фрагменты кода, команды и ожидаемый результат; код полного примера остаётся в заметках/приложении.

---

## 1. Визуальный стиль

- **Шрифты (проверено, есть в `C:\Windows\Fonts` и поддерживают кириллицу):**
  - заголовки и крупные цифры: `Bahnschrift` (геометричный, современный, хорошо сочетается с технической темой);
  - основной текст: `Lato` (спокойный гуманистический sans, хорошая читаемость на проекторе);
  - код и команды: `Consolas` (моноширинный, предсказуемая ширина, есть на Windows).
- **Акцентный цвет:** `#1278ef` (синий Metaflow).
  - основной текст: `#111827` / `#1f2937`;
  - вторичный текст: `#64748b`;
  - светлый фон: `#fbfcff`;
  - подложки карточек/кода: `#f2f6fd`, границы `#d9e6ff`.
- **Оформление:** белый/светлый фон, синяя вертикальная полоса у заголовков или тонкая линия под заголовком, карточки без тяжёлых теней, скругления 6–8 px; синим выделяем ключевые термины, стрелки и акценты; изображения — в единой рамке/на светлой подложке; на титуле и финальном слайде — акцентная синяя плашка.
- **Поведение RevealJS:** номер слайда, прогресс-бар синим `#1278ef`, навигация стрелками; без перегруженных анимаций; код в блоках с подсветкой; длинные списки разбиваем на две колонки.
- **Плотность:** на слайд — 1 главная мысль, 3–5 коротких тезисов, 1 схема или 1 небольшой блок кода; текст не дублирует то, что уже видно на картинке.

---

## 2. Логика всей презентации

Цепочка повествования:

1. **Проблема** → почему ноутбуков и скриптов недостаточно для командной и production-работы.
2. **Появление Metaflow** → Netflix, 2019, open source, Apache 2.0; локальный старт без инфраструктуры.
3. **Что такое Metaflow** → единый API для шести слоёв: modeling, deployment, versioning, orchestration, compute, data.
4. **Сценарии** → коллаборация, продолжение после сбоя, гибридный запуск, анализ метаданных, разные версии зависимостей.
5. **Граф** → workflow → directed graph → DAG; Flow / FlowSpec / Step / Run / Task; `start`/`end`, `self.next`, линейный flow.
6. **Ветвления и переходы** → branch/join, foreach, conditionals и recursion (2.18+), `merge_artifacts`.
7. **Артефакты, Parameters, Configs** → что живёт внутри шага, run и deployment; read-only и области видимости.
8. **Доступ к результатам** → Client API, CLI, `@card`; иерархия объектов и pathspec.
9. **Сбой и восстановление** → `resume`, `--origin-run-id`, `spin` (2.19+), ограничения и отличия.
10. **Пример** → две параллельные модели, метрики как артефакты, выбор лучшей, сбой `finalize` и `resume`.
11. **Масштабирование и production** → `@pypi`/`@conda`/`uv`, `@resources`/`@kubernetes`/`@batch`, `@schedule`/`@trigger`/`@project`.
12. **Выводы и ссылки** → когда Metaflow полезен, ограничения, официальные источники, вопросы.

---

## 3. Структура: 12 слайдов

| № | Страница | Ценность / главная мысль | Блоки внутри | Код/команды | Ассеты |
|---|---|---|---|---|---|
| 1 | **Титул** | Сразу обозначить тему и рамку: не обзор всего MLOps, а артефакты и возобновление запуска в Metaflow | Название, подзаголовок «Тема 3.3 · артефакты и возобновление запуска», строка «локальный CPU · Python · 20 минут», 3 тега: `steps`, `artifacts`, `resume` | — | `01-title.png` |
| 2 | **Как появился Metaflow и зачем он нужен** | Показать причину появления: разрыв между исследовательским кодом в ноутбуках и production-системами; Metaflow создан в Netflix и открыт в 2019 под Apache 2.0 | Слева — короткая хронология: Netflix → 2019 open source → Apache 2.0; справа — схема жизненного цикла Prototype → Scaling → Production и петля Debug & Improve; внизу — вывод «локальный старт без инфраструктуры, production — продолжение того же flow» | — | `02-lifecycle.png` |
| 3 | **Что даёт Metaflow: единый API для шести слоёв** | Объяснить ценность фреймворка: он объединяет код, данные, вычисления и инфраструктуру в одном Python API, а не добавляет ещё один разрозненный инструмент | 6 коротких карточек/пунктов: Modeling, Deployment, Versioning, Orchestration, Compute, Data — по одной строке «что это значит для DS»; схема шести слоёв; подпись с ссылкой на раздел docs «What is Metaflow» | — | `03-capabilities.png` |
| 4 | **Фокус Metaflow и сценарии использования** | Связать возможности с реальными задачами: DS важнее modeling/deployment, а инфраструктурная сложность растёт к data/compute; показать 5 сценариев из исходного текста и какой механизм их закрывает | Слева — треугольник «сколько cares DS / сколько нужно инфраструктуры»; справа — 5 сценариев: коллаборация → Client API/артефакты; продолжение после сбоя → `resume`; гибридный запуск → локальные шаги + `@kubernetes`/`@batch`; анализ метаданных → Run/Step/Client API/cards; разные версии зависимостей → `@conda`/`@pypi`/образы; вывод: сценарии держатся на checkpoint-ах, артефактах и декораторах | Короткая строка декораторов: `@conda`, `@pypi`, `@kubernetes` (без больших блоков кода) | `04-priorities.png` |
| 5 | **Граф и базовый Flow** | Главный технический фундамент: flow — это граф шагов; объяснить Workflow, Directed Graph, DAG, сущности и минимальный код | Определения: Workflow — последовательность операций; Directed Graph — вершины-операции и рёбра-зависимости; DAG — без направленных циклов; объекты: Flow, FlowSpec, Step, Run, Task; обязательные `start` и `end`, переход `self.next(...)`, артефакт `self.x`; минимальный пример `LinearFlow`; команды `python linear.py run` и `python linear.py show` | Код `LinearFlow` (~12 строк): `FlowSpec`, `@step`, `start`, `self.message`, `self.next(self.end)`, `end`, `LinearFlow()`; команды `run` и `show` | `05-linear-flow.png` |
| 6 | **Ветвления и другие переходы** | Показать, что граф умеет не только линейный сценарий: branch/join для двух моделей, foreach для динамического параллелизма, conditionals/recursion (2.18+), правила DAG и merge артефактов | Слева/сверху — схема `start → a / b → join → end`; блок «branch + join»: `self.next(self.model_a, self.model_b)`, `join(self, inputs)`; блок «foreach»: `foreach="items"`, `self.input`, много Task; строка про conditionals и recursion (2.18+), «произвольные циклы запрещены, recursion — особый случай одного шага»; правило `merge_artifacts(inputs, exclude/include)` и разрешение неоднозначных артефактов | Небольшой фрагмент кода ветвления/join (без полного класса): `self.next(self.model_a, self.model_b)`, `def join(self, inputs):`, `self.merge_artifacts(...)` | `06-branch.png` |
| 7 | **Артефакты, Parameters, Configs** | Объяснить три разных уровня состояния и почему это не одно и то же: step-артефакты, run-параметры, deployment/flow-конфиги | Схема вложенных областей: Flow scope — Configs, Run scope — Parameters, Step scope — Artifacts; таблица из 3 строк: где задаётся, область действия, пример; заметки: артефакт = любой `self.*` после шага; Parameter — CLI и read-only; Config — 2.13+, `config_expr`, `--config`/`--config-value` до `run`; всё сохраняется и доступно как read-only | Компактные примеры: `self.metrics = ...`; `alpha = Parameter("alpha", default=0.01, type=float)`; `cfg = Config("config", default="config.json")` + `python flow.py --config config config.json run` | `07-artifacts-scopes.png` |
| 8 | **Доступ к артефактам: Client API и карточки** | Показать, как получить результаты завершённого запуска без повторного выполнения кода: через Python API, CLI и визуальные карточки | Слева — иерархия `Metaflow → Flow → Run → Step → Task → DataArtifact` и pathspec `Flow/run/step/task`; пример Client API: `Flow("ModelSelectionFlow").latest_successful_run`, `.data.best_model`, `Step(f"{run.pathspec}/model_logreg").task.data.metrics`; различия `latest_run` / `latest_successful_run`, namespace; справа/снизу — `@card`, Default Card (параметры, артефакты, DAG), команды `card view` / `card server` (`localhost:8324`) и `card list` | Python-пример на 4–5 строк; команды `python flow.py show`, `python flow.py card view join`, `python flow.py card server` | `08-client-api-hierarchy.png`, `09-card-example.png` (два изображения: схема крупнее, пример карточки компактнее) |
| 9 | **Сбой, `resume` и `spin`** | Ключевой слайд темы: показать, что происходит при ошибке, чем `resume` отличается от `run` и от `spin`, и какие ограничения важно знать | Слева — схема `run` / `resume` / `spin`: run — весь граф, resume — с упавшего шага с переиспользованием успешных, spin — один шаг; буллеты про `resume`: последний run или `--origin-run-id`, `resume start`, новый run id, Parameters/Configs не меняются; буллеты про `spin`: 2.19+, входные артефакты последнего/прошлого run, по умолчанию без метаданных/артефактов, `--persist` + `inspect_spin(".")`, `--artifacts-module`, не работает удалённо, ограничение с conditionals; одна строка про `@retry`, `@catch`, `@timeout` | Команды: `python flow.py resume`, `python flow.py resume --origin-run-id 3`, `python flow.py resume start`, `python flow.py spin model_logreg`, `python flow.py spin model_logreg --persist` | `10-run-resume-spin.png` |
| 10 | **Пример: две параллельные модели и resume** | Связать все понятия в один сценарий из плана семинара 3.3: две ветки сравнивают модели, метрики сохраняются как артефакты, join выбирает лучшую, сбой в `finalize` восстанавливается через `resume` | Слева/сверху — схема `start → model_logreg / model_rf → join → finalize (сбой) → end`; блоки кода: `start` делит данные и вызывает две ветки; ветки сохраняют `model_name` и `metrics`; `join(self, inputs)` собирает `results`, выбирает `best_model` по accuracy и вызывает `merge_artifacts(inputs, exclude=["model_name", "metrics"])`; `finalize` проверяет `ready.txt` и бросает `RuntimeError`; команды `python model_selection.py show`, `run` (сбой), создать `ready.txt`, `resume`; справа — что проверить после resume: `latest_successful_run`, `best_model`, метрики веток | Сокращённый, но читаемый фрагмент кода (ветки/join/finalize) + 5 команд; в заметках — полный код flow | `11-demo-flow.png` |
| 11 | **Масштабирование и production** | Показать, что локальный flow — не игрушка: те же шаги масштабируются без переписывания логики; при этом подчеркнуть, что для семинара это не требуется | Слева — схема Local development → Scale to clouds → Operate in production и цикл inspect/debug; справа/снизу — три группы: зависимости (`@pypi`, `@conda`, `uv`), вычисления (`@resources`, `@kubernetes`, `@batch`, `foreach`), production (`@schedule`, `@trigger`, `@project`, Argo Workflows / Step Functions / Airflow); подпись «локальное демо работает без всего этого» | Короткие строки декораторов без больших примеров; `run --with kubernetes` как иллюстрация | `12-workflow.png`, `13-toolkit.png` (два изображения: workflow крупнее, toolkit компактнее) |
| 12 | **Выводы и источники** | Закрепить 4 главные мысли и честно обозначить границы; дать ссылки на официальную документацию и страницу курса; оставить место для вопросов | 4 тезиса: (1) шаг = checkpoint, артефакты сохраняются автоматически; (2) ветвления и join позволяют сравнивать модели, `merge_artifacts` требует явности; (3) результаты доступны через Client API/CLI/карточки; (4) `resume` переиспользует успешные шаги, `spin` ускоряет разработку одного шага; ограничения: локальный режим, Windows через WSL2, `spin` без метаданных/remote, Metaflow не заменяет DVC и model serving; ссылки: docs.metaflow.org (What is Metaflow, Creating Flows, Client API, Debugging/Resume, Authoring Flows/spin, Configuring Flows, Production), страница семинаров курса, GitHub Netflix/metaflow; блок «Вопросы?» | — | Без нового изображения; синяя акцентная плашка и, при желании, маленький `01-title.png` в углу |

---

## 4. Где какой код обязателен

Код нужен только там, где он объясняет механику, а не ради объёма:

1. **Слайд 5:** минимальный линейный flow (`FlowSpec`, `@step`, `start`, `self.next`, `self.x`, `end`) и команды `run` / `show`.
2. **Слайд 6:** только фрагмент ветвления и `join(self, inputs)` + строка `merge_artifacts`/`foreach`; не весь класс.
3. **Слайд 7:** по одной короткой строке на Artifact / Parameter / Config + команда `--config`.
4. **Слайд 8:** Client API на 4–5 строк (`Flow`, `Step`, `.latest_successful_run`, `.task.data.metrics`) и команды `card view` / `card server`.
5. **Слайд 9:** команды `resume` / `--origin-run-id` / `resume start` / `spin` / `--persist`.
6. **Слайд 10:** сокращённый код `start` + ветки/`join` + `finalize` и последовательность команд `show → run → ready.txt → resume` + Client API-проверка.
7. **Слайд 11:** только имена декораторов и одна команда `run --with kubernetes`; полные примеры не нужны.

Полный код `ModelSelectionFlow` и команды лежат в `metaflow/seminar.md` (приложение A) и могут быть вынесены в заметки докладчика или скрытый слайд-приложение, чтобы не перегружать основные 12 слайдов.

---

## 5. Распределение времени (ориентир)

- Слайды 1–4: 3 минуты — контекст, история, возможности, сценарии
- Слайды 5–9: 4 минуты — граф, переходы, артефакты, Client API/карточки, resume/spin (теория; можно ужать до 3 минут, объединив 3–4)
- Слайд 10: 2–3 минуты — разбор примера с двумя моделями и resume
- Слайд 11: 1 минута — масштабирование/production как продолжение
- Слайд 12: 1–2 минуты — выводы и ссылки, затем 2 минуты вопросов

Итого — 20 минут; при сокращении первыми убираем детализацию слайдов 3–4 и 11.

---

## 6. Что проверить перед реализацией qmd

- [ ] Утвердить 12 слайдов и порядок (особенно два слайда с двумя изображениями: 8 и 11)
- [ ] Утвердить визуальный стиль: `Bahnschrift` + `Lato` + `Consolas`, акцент `#1278ef`
- [ ] Утвердить глубину слайда 10: только ключевые фрагменты кода или больше кода
- [ ] Утвердить, оставлять ли `13-toolkit.png` на слайде 11 или вынести в приложение
- [ ] После утверждения: собрать `metaflow/presentation.qmd` + `custom.scss` + `_quarto.yml`, проверить `quarto render metaflow` (или `quarto render metaflow/presentation.qmd`), проверить ссылки/картинки и шрифты на Windows
