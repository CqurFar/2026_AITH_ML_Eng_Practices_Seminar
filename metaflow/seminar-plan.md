# Семинар 3.3. Metaflow — план, ревью и новая структура

**Ветка:** `seminar` (от `main`, ветка чистая — файлы семинара лежат в `metaflow/`).
**Тема курса:** 3.3. Metaflow: артефакты и возобновление запуска.
**Формат:** 20 минут, обычный ноутбук CPU/8 ГБ, локальный небольшой датасет, без GPU, платных API, Kubernetes и облака как обязательных требований.

---

## 1. Что уже есть в исходном docx

Текст (`Metaflow. Артефакты и возобновление запуска..docx`, 80 абзацев, ~10,4 тыс. знаков) уже содержит хорошую базу:

- Введение: зачем нужны workflow-фреймворки и почему ноутбуки плохо масштабируются на команду/продакшн
- Определение Metaflow, история Netflix/2019/open-source, преимущества
- 6 возможностей (Modeling, Deployment, Versioning, Orchestration, Compute, Data) и 5 сценариев использования
- Workflow / Directed Graph / DAG
- Объектная модель: Flow, FlowSpec, Step, Run, Task
- Упоминание `spin` (Metaflow 2.19)
- Artifact, Parameter, Config

В `metaflow/assets` было 10 изображений: введение/обложка, экосистема и шесть слоёв, треугольник приоритетов, схема кода с декораторами, жизненный цикл Prototype→Scaling→Production, линейный граф, граф с ветвлением, сравнение run/resume/spin, области видимости Config/Parameter/Artifact, схема local development → scale to clouds → operate in production. В docx также есть скриншот Metaflow UI, которого не было в assets.

---

## 2. Ошибки, неточности и опечатки в исходном тексте

| Было | Проблема | Как исправить |
|---|---|---|
| `MetaFlow`, `Metaflow`, `MetaFlow` вперемешку | Разное написание | Везде `Metaflow` |
| «В 2019 года компания открыла проект как open–source» | Грамматика и неточность | «В 2019 году Netflix открыл исходный код Metaflow (open source, Apache 2.0)» |
| «Он позволяет, в масштабах Netflix, надёжно…» | Лишние запятые и смешение «инструмент для Netflix» и «используется в Netflix» | «Metaflow используется в Netflix и других компаниях…» |
| «Вычисления — использует облачную инфраструктуру, запись и кластеры Kubernetes» | «запись» — явная опечатка/потерянный смысл | «облачный аккаунт, вычислительные кластеры и Kubernetes» |
| «DataLake» | Слитное написание | «data lake» / «озеро данных» |
| «те невозможно пройти…» | Опечатка | «то есть невозможно пройти…» |
| «на а этапе `start`» | Опечатка | «на этапе `start`» |
| «Инкременты работы» | Непонятный заголовок; в разделе Artifact/Parameter/Config | «Артефакты, Parameters и Configs» |
| «Графы Metaflow являются ориентированными и ациклическими… поддерживает условные переходы и рекурсивные шаги» | Противоречие без оговорки | Уточнить: произвольные циклы запрещены; с 2.18 есть conditionals (один из вариантов) и recursion (особый случай повторного выполнения одного шага) |
| «`spin` позволяет быстро перезапустить отдельный фрагмент `@step`» | Неточная суть `spin`: это не перезапуск упавшего run | `spin` выполняет один шаг с входными артефактами последнего/прошлого run; по умолчанию не сохраняет метаданные/артефакты, не работает удалённо; `--persist` — явное сохранение |
| «…очень похожа на ячейки в блокнотах» | Оборванная фраза | «По духу похоже на запуск одной ячейки ноутбука» |
| «Config — конфиг workflow до начала его выполнения» | Не сказано, что это версия 2.13+, и не описаны `--config`/`config_expr` | Добавить версию, область действия (deployment/flow), read-only, `config_expr` для декораторов, `--config`/`--config-value` до `run` |
| «Разделение на выборки и OOF» в типичном ML-workflow | OOF — не выборка, а способ оценки | «train/validation/test или фолды для CV» |
| Не сказано про `start`/`end` | Без них Metaflow-flow не запускается | Обязательные шаги `start` и `end`; успех = успешное завершение `end` |
| Не сказано про `resume` | Заголовок обещает «возобновление запуска», но механики нет | Добавить отдельный раздел с командами, `--origin-run-id`, ограничениями по Parameters/Configs |
| Не сказано про `branch`/`join` и `merge_artifacts` | Ключевой сценарий семинара — две параллельные ветки | Добавить синтаксис, `inputs`, правило join, `merge_artifacts`, разрешение неоднозначных артефактов |
| Нет ни одной команды запуска, `show`, `resume`, `spin`, Client API | Текст невозможно сразу показать на демо | Добавить конкретные команды и пример кода |

---

## 3. Проблемы структуры и повествования

1. **Заголовок и содержание не совпадают.** «Артефакты и возобновление запуска» — но после раздела «Инкременты работы» текст обрывается на `Config`; отдельного раздела про `resume` и демонстрацию сбоя нет.
2. **Перегруженное начало.** Введение, история, 6 возможностей, 5 сценариев и определения графов занимают больше половины текста до первого упоминания того, как Metaflow реально устроен в коде.
3. **Нет единого сквозного примера.** Понятия Flow/Run/Step/Task/Artifact/Parameter/Config перечислены по отдельности; нет одного flow, на котором они встречаются вместе и который можно запустить.
4. **Нарушен порядок объяснения.** `spin` вводится до Artifact/Parameter/Config, хотя `spin` работает именно с входными артефактами. `Config` идёт последним и никак не связывается с `resume` (а связь важна: при `resume` параметры и конфиги не меняются).
5. **Определения графов оторваны от Metaflow.** Workflow/Directed Graph/DAG объясняются как учебник по алгоритмам, но не привязаны к `start/end`, `self.next`, ветвлению и join.
6. **Списки ради списков.** 6 возможностей и 5 сценариев дублируют друг друга; часть пунктов («коллаборация», «несколько версий пакета») не раскрыта и не показана в демо.
7. **Картинки не встроены в повествование.** В тексте нет ссылок на изображения и подписей; непонятно, какую мысль подтверждает конкретная схема.
8. **Нет привязки к требованиям семинара.** В плане курса для темы 3.3 явно нужно: объяснить steps/transitions/artifacts; собрать flow с двумя параллельными вариантами модели; сохранить метрики как артефакты и выбрать лучшую модель; показать доступ к артефактам завершённого запуска; возобновить flow после заранее подготовленного сбоя. В тексте эти шаги не собраны в сценарий демонстрации.
9. **Нет ограничений и выводов.** Не сказано, когда Metaflow уместен, а когда достаточно скрипта/ноутбука; нет честных ограничений локального режима (`spin`, Windows/WSL, отсутствие встроенного model serving).
10. **Нет источников.** Для оценки «качество источников и самостоятельность» нужен список официальной документации и материалов курса.

---

## 4. Важные аспекты, которых не хватает (сверка с docs.metaflow.org и курсом)

### 4.1. Установка и первый запуск
- Официально: `pip install metaflow`; пакет для macOS/Linux, на Windows — через WSL2 (или Linux-окружение)
- Для темы нужна версия с `spin`: Metaflow 2.19+; conditionals/recursion — 2.18+; Config — 2.13+
- Показать установку как короткий блок, но не тратить на неё время демо (по требованиям курса установка не входит в 20 минут)
- Команды запуска: `python flow.py run`, `python flow.py show`, `python flow.py run --help`

### 4.2. Устройство Flow и переходы
- Обязательные `start` и `end`; выполнение начинается со `start`, успех — когда завершился `end`
- `FlowSpec`, `@step`, `self.next(...)`, `if __name__ == "__main__": Flow()`
- Линейный переход, branch (`self.next(self.a, self.b)` → `join(self, inputs)`), foreach (`foreach="list"`, `self.input`, много Task), conditionals (2.18, без join), recursion (2.18, один шаг повторно, не произвольный цикл)
- Все ветки/foreach должны быть соединены; `merge_artifacts(inputs, ...)`; неоднозначные артефакты нужно разрешать явно (`inputs.a.x` / `exclude` / `include`)
- Step — единица checkpoint: успешный шаг сохраняет артефакты, даже если следующий упал

### 4.3. Артефакты, Parameters, Configs
- Артефакт — любой `self.*`, присвоенный в шаге; сохраняется автоматически после шага; доступен в последующих шагах, Client API, карточках и других flow
- `Parameter` — run-scoped, CLI `--name`, типизация по default/`type`, `required=True`, `JSONType`, read-only
- `Config` (2.13+) — flow/deployment-scoped, читается до старта, может настраивать декораторы (`config_expr`), CLI `--config`/`--config-value` до `run`, read-only, сохраняется в запуске
- Все три становятся доступны как read-only артефакты; при `resume` используются исходные Parameter/Config, менять их нельзя
- Хранение локально в `.metaflow/` (метаданные и датастор); в облаке — внешний датастор; артефакты версионируются вместе с Run/Task

### 4.4. Доступ к результатам завершённого запуска
- CLI: `python flow.py show` (DAG), `python flow.py card view <step>`, `python flow.py card server`, `card list`
- Client API: `Metaflow() → Flow → Run → Step → Task → DataArtifact`; pathspec `Flow/run/step/task`
- `Flow("Name").latest_run` и `.latest_successful_run`; `Run("Name/2")`; `Step("Name/2/join").task.data.results`; `Task.data`, `.artifacts`, `.successful`, `.exception`, `.stdout`, `.stderr`
- `@card` и Default Card: показывают параметры, артефакты, метаданные и DAG; карточки версионируются и сохраняются; локальный viewer `card server` на `localhost:8324`
- Ограничение: Client API фильтруется текущим namespace; для локального режима — локальные метаданные

### 4.5. Сбой, `resume` и `spin`
- При ошибке шага выполнение останавливается, но артефакты успешных шагов уже сохранены
- `python flow.py resume` — продолжает последний (или указанный `--origin-run-id`) run с упавшего шага; успешные шаги переиспользуются, создаётся новый run id
- `python flow.py resume start` — перезапуск с указанного шага; если указать шаг после упавшего, всё равно начнёт с упавшего
- При `resume` нельзя менять Parameters/Configs; код изменённого шага подхватывается
- `spin` (2.19+): `python flow.py spin <step>` или pathspec `run/step/task`; входные артефакты берутся из последнего/прошлого run; по умолчанию не пишет метаданные и артефакты, не работает удалённо; `--persist` + `inspect_spin(".")`, `--artifacts-module`, ограничение с conditionals; полезен для разработки шага, карточек и unit-тестов через Runner
- Дополнительно про надёжность: `@retry`, `@catch`, `@timeout`; `resume` можно использовать для локального разбора упавшего production run по `--origin-run-id`

### 4.6. Масштабирование и production (кратко, необязательно для демо)
- Зависимости: `@pypi`, `@conda`, поддержка `uv` (2.15.8+), локальные модули и кастомные образы
- Вычисления: `@resources`, `@kubernetes`, `@batch`, `foreach` для параллельных задач; `run --with kubernetes`
- Production: `@schedule`, `@trigger`, `@project`, деплой в Argo Workflows / AWS Step Functions / Airflow без переписывания кода
- Для семинара важно подчеркнуть: облако/GPU/Kubernetes не нужны; это продолжение того же локального flow

### 4.7. Требования курса к докладу
- Тайминг: ~3 мин теория + 12 мин демо + 3 мин выводы + 2 мин вопросы
- Демо должно работать локально на CPU/8 ГБ, на маленьком датасете, без платных сервисов
- Обязательно показать: граф выполнения, результаты двух веток, доступ к артефактам завершённого run, восстановление после заранее подготовленного сбоя
- Критерии: корректность/понимание, практическая демонстрация, обоснованные выводы, структура/тайминг, качество источников

---

## 5. Новая структура (13 блоков + приложение)

| № | Блок | Время | Содержание | Изображение |
|---|---|---|---|---|
| 1 | Титул | 0:00–0:15 | Metaflow: артефакты и возобновление запуска; тема 3.3; формат локального CPU-демо | `assets/01-title.png` |
| 2 | Зачем Metaflow | 0:15–0:45 | Проблема ноутбуков и перехода в production; Metaflow из Netflix, open source 2019, Apache 2.0; локальный старт без инфраструктуры | `assets/02-lifecycle.png` |
| 3 | Возможности | 0:45–1:15 | Единый Python API для шести слоёв: Modeling, Deployment, Versioning, Orchestration, Compute, Data | `assets/03-capabilities.png` |
| 4 | Фокус Metaflow | 1:15–1:45 | Data scientist больше всего ценит modeling/deployment, инфраструктурная сложность растёт к data/compute; Metaflow скрывает plumbing | `assets/04-priorities.png` |
| 5 | Flow, шаги и сущности | 1:45–2:15 | `FlowSpec`, `@step`, обязательные `start`/`end`, `self.next`, артефакты через `self.x`; Flow / Run / Step / Task; минимальный код и `run`/`show` | `assets/05-linear-flow.png` |
| 6 | Переходы и ветвления | 2:15–2:50 | branch + join, `inputs`, `merge_artifacts`; foreach и много Task; conditionals/recursion (2.18); DAG без произвольных циклов | `assets/06-branch.png` |
| 7 | Артефакты, Parameters, Configs | 2:50–3:25 | Artifact = `self.*` после шага; Parameter = run-scoped CLI; Config = flow/deployment-scoped (2.13+); read-only, `config_expr`, `--config`; таблица различий | `assets/07-artifacts-scopes.png` |
| 8 | Доступ к артефактам | 3:25–3:50 | CLI `show`; Client API: Metaflow→Flow→Run→Step→Task→DataArtifact, pathspec, `latest_successful_run`, `.data`; `@card` и локальный viewer | `assets/08-client-api-hierarchy.png`, `assets/09-card-example.png` |
| 9 | Сбой, resume и spin | 3:50–4:25 | Артефакты успешных шагов остаются; `resume`, `--origin-run-id`, `resume <step>`, нельзя менять Parameters/Configs; `spin` 2.19: один шаг, local-only, `--persist`/`--artifacts-module`; `@retry/@catch/@timeout` | `assets/10-run-resume-spin.png` |
| 10 | Демо: постановка и flow | 4:25–7:30 | Локальный датасет sklearn; две параллельные модели `model_logreg` и `model_rf`; метрики как артефакты; `join` выбирает `best_model`; `finalize` падает без `ready.txt`; граф и код | `assets/11-demo-flow.png` |
| 11 | Демо: запуск, ветки, сбой, resume, артефакты | 7:30–16:25 | `show` → `run` (ветки и метрики) → сбой `finalize` → создать `ready.txt` → `resume` (reuse успешных шагов) → Client API `latest_successful_run`, `.data.best_model`, `Step(...).task.data.metrics` | без новой картинки: экран терминала/вывод |
| 12 | Масштабирование и production | 16:25–18:25 | `@pypi/@conda/uv`, `@resources/@kubernetes/@batch`, `@schedule/@trigger/@project`, Argo/Step Functions/Airflow; это продолжение того же локального flow, не требование семинара | `assets/12-workflow.png`, `assets/13-toolkit.png` |
| 13 | Выводы, ограничения, источники | 18:25–20:00 | Когда Metaflow полезен; что показали артефакты и resume; ограничения: локальный режим, WSL на Windows, `spin` без метаданных, не заменяет DVC/model serving; Q&A | — |

**Тайминг:** теория ~4 мин (близко к рекомендуемым 3; при нехватке времени блоки 3–4 можно объединить и сократить до 3 мин), демо ~12 мин, выводы ~1,5–2 мин, вопросы ~2 мин. Итог — 20 минут.

---

## 6. План демонстрации (12 минут)

**Данные:** встроенный маленький датасет `sklearn.datasets.load_breast_cancer()` (не требует сети, GPU и внешних файлов).  
**Окружение:** macOS/Linux или WSL2 на Windows; `pip install "metaflow>=2.19" scikit-learn`.

**Flow `ModelSelectionFlow`:**

1. `start`: загружает датасет, делит на train/test (`random_state=42`, `stratify`), делает `self.next(self.model_logreg, self.model_rf)`.
2. `model_logreg`: обучает `LogisticRegression`, сохраняет `self.model_name = "logreg"` и `self.metrics = {"accuracy": ..., "f1": ...}`, идёт в `join`.
3. `model_rf`: обучает `RandomForestClassifier`, сохраняет `self.model_name = "random_forest"` и `self.metrics`, идёт в `join`.
4. `join(self, inputs)`: собирает `self.results = {inp.model_name: inp.metrics for inp in inputs}`, выбирает `self.best_model` по accuracy, вызывает `self.merge_artifacts(inputs, exclude=["model_name", "metrics"])` и идёт в `finalize`.
5. `finalize`: проверяет наличие `ready.txt`; если файла нет — `raise RuntimeError("Simulated failure: create ready.txt and resume")`; если есть — сохраняет `self.report` с победителем и результатами.
6. `end`: печатает `best_model` и `results`.

**Последовательность показа:**
1. Показать код и `python model_selection.py show` — граф с двумя ветками.
2. Запустить `python model_selection.py run` без `ready.txt` — ветки успешно завершаются, `finalize` падает; зафиксировать run id и то, что артефакты веток уже сохранены.
3. Создать `touch ready.txt` (или `New-Item ready.txt` в PowerShell/WSL) и выполнить `python model_selection.py resume` — Metaflow переиспользует `start`, `model_logreg`, `model_rf`, выполняет только `finalize` и `end`.
4. Показать Client API:
   ```python
   from metaflow import Flow, Step
   run = Flow("ModelSelectionFlow").latest_successful_run
   print(run.data.best_model)
   print(Step(f"{run.pathspec}/model_logreg").task.data.metrics)
   ```
5. (Опционально, если остаётся время) `python model_selection.py spin model_logreg` — один шаг на входных артефактах последнего run; `python model_selection.py card view join` — карточка с артефактами.
6. Выводы: граф, две ветки, артефакты и восстановление после сбоя показаны.

Полный код flow — в конце `metaflow/seminar.md` (приложение A).

---

## 7. Ассеты: новая последовательность

Все исходные 10 изображений сохранены и переименованы в последовательность по ходу текста; добавлены 3 изображения из официальной документации/схема демо. Исходные файлы до переименования сохранены во временной копии.

| Новое имя | Откуда | Где в тексте |
|---|---|---|
| `01-title.png` | было `01 - intro.png` | Титул |
| `02-lifecycle.png` | было `05 - steps.png` | Prototype → Scaling → Production |
| `03-capabilities.png` | было `02 - ecosystems.png` | 6 возможностей |
| `04-priorities.png` | было `03 - usage.png` | Фокус/приоритеты |
| `05-linear-flow.png` | было `06 - graph.png` | Линейный Flow |
| `06-branch.png` | было `07 - graph.png` | Ветвление и join |
| `07-artifacts-scopes.png` | было `09 - artifacts.png` | Configs / Parameters / Artifacts |
| `08-client-api-hierarchy.png` | docs.metaflow.org (Client API) | Объектная иерархия Client API |
| `09-card-example.png` | docs.metaflow.org (Default Card) | `@card` и просмотр артефактов |
| `10-run-resume-spin.png` | было `08 - compare.png` | run / resume / spin |
| `11-demo-flow.png` | новая схема | Граф демо-flow |
| `12-workflow.png` | было `10 - workflow.png` | Local → cloud → production |
| `13-toolkit.png` | было `04 - toolkit.png` | Декораторы и возможности |

---

## 8. Источники

- Официальная документация Metaflow: [docs.metaflow.org](https://docs.metaflow.org/)
  - [What is Metaflow](https://docs.metaflow.org/introduction/what-is-metaflow)
  - [Creating Flows](https://docs.metaflow.org/metaflow/basics)
  - [Configuring Flows](https://docs.metaflow.org/metaflow/configuring-flows/introduction)
  - [Inspecting Flows and Results (Client API)](https://docs.metaflow.org/metaflow/client)
  - [Authoring Flows Incrementally (`spin`)](https://docs.metaflow.org/metaflow/authoring-flows/introduction)
  - [Spin Inputs and Outputs](https://docs.metaflow.org/metaflow/authoring-flows/spin-input-output)
  - [Debugging Flows (`resume`)](https://docs.metaflow.org/metaflow/debugging)
  - [Dealing with Failures](https://docs.metaflow.org/scaling/failures)
  - [Visualizing Results / Default Cards](https://docs.metaflow.org/metaflow/visualizing-results/effortless-task-inspection-with-default-cards)
  - [Production Deployments](https://docs.metaflow.org/production/introduction)
- Сайт курса: [Темы для семинаров](https://enginiring-practices-ml-4e22ab.gitlab.io/1.intro/4.%20seminar_topics.html), [главная](https://enginiring-practices-ml-4e22ab.gitlab.io/)
- GitHub: [Netflix/metaflow](https://github.com/Netflix/metaflow)
- Дополнительные материалы из `links.txt`: Habr (VK, RUVDS, Wunderfund, Яндекс Практикум), zerocoder
