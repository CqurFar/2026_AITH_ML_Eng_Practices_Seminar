# Metaflow: артефакты и возобновление запуска

**Тема 3.3 | 20 минут | локальный CPU-демо**

---

## 1. Титул

**Metaflow: артефакты и возобновление запуска**

- Тема семинара 3.3
- Демо: две параллельные модели, артефакты, сбой и `resume`
- Всё локально: CPU, небольшой датасет, без Kubernetes и платных сервисов

![Metaflow](assets/01-title.png)

---

## 2. Зачем Metaflow

- Ноутбук и набор Python-скриптов хороши для исследования, но по мере роста проекта теряется воспроизводимость: сложно понять, какая версия данных, кода и гиперпараметров дала результат
- Перенос такого кода в production требует ручной сборки окружения, запуска шагов, сохранения результатов и обработки ошибок
- `Metaflow` — Python-библиотека для организации data/ML-пайплайнов от прототипа до production
- Создан в Netflix, в 2019 году открыт как open source (Apache 2.0)
- Ключевой принцип: локальный запуск не требует инфраструктуры, а усложнение проекта не требует переписывать flow с нуля

![Жизненный цикл: Prototype → Scaling → Production](assets/02-lifecycle.png)

---

## 3. Возможности Metaflow

Metaflow даёт единый Python API для шести слоёв инфраструктуры:

- **Modeling** — любые Python-библиотеки, доступные во всех средах
- **Deployment** — production-оркестрация и развёртывание
- **Versioning** — автоматический учёт flow, запусков, артефактов и экспериментов
- **Orchestration** — описание workflow и локальная проверка
- **Compute** — облачный аккаунт, вычислительные кластеры и Kubernetes
- **Data** — передача данных между шагами и доступ к хранилищам и data lake

Вместо набора несвязанных инструментов исследователь получает один согласованный интерфейс

![Шесть слоёв единого API Metaflow](assets/03-capabilities.png)

---

## 4. Фокус Metaflow

- Дата-сайентист больше всего ценит моделирование и развёртывание, а инфраструктурная сложность растёт к нижним слоям: data, compute, orchestration
- Metaflow берёт инфраструктурный plumbing на себя: локальные шаги выглядят как обычные Python-функции, а декораторы и параметры меняют окружение и ресурсы
- Простой сценарий остаётся простым, а production-возможности можно подключать постепенно

![Ценность для data scientist и потребность в инфраструктуре](assets/04-priorities.png)

---

## 5. Flow, шаги и сущности

- **Flow** — граф вычислений; описывается классом-наследником `FlowSpec`
- **Step** — отдельный этап с декоратором `@step`; это единица checkpoint: после успешного шага его артефакты сохраняются
- **Run** — конкретный запуск flow со своим `Run ID`, параметрами и результатами
- **Task** — выполнение отдельного step в рамках run; у одного step может быть несколько Task (например, в `foreach` или при рекурсии)
- В каждом flow обязательны шаги `start` и `end`; переходы задаются `self.next(...)`, артефакты — присваиванием `self.x = ...`

```python
from metaflow import FlowSpec, step

class LinearFlow(FlowSpec):
    @step
    def start(self):
        self.message = "hello"
        self.next(self.end)

    @step
    def end(self):
        print(self.message)

if __name__ == "__main__":
    LinearFlow()
```

Запуск: `python linear.py run`; граф: `python linear.py show`

![Линейный граф start → a → end](assets/05-linear-flow.png)

---

## 6. Переходы и ветвления

- **Линейный переход:** `self.next(self.next_step)`
- **Ветвление:** `self.next(self.model_a, self.model_b)`; ветки должны сойтись в `join(self, inputs)`
- **`foreach`:** `self.next(self.step, foreach="items")`; для каждого элемента создаётся отдельный Task, текущий элемент доступен как `self.input`, затем обязателен join
- **Conditionals (2.18+):** `self.next({"a": self.a, "b": self.b}, condition="choice")`; выполняется ровно одна ветка, join не нужен
- **Recursion (2.18+):** один и тот же step может выполняться повторно через условие; это особый случай, произвольные циклы в графе запрещены
- **Join и артефакты:** в `join` доступны `inputs`; `self.merge_artifacts(inputs)` переносит однозначные артефакты, конфликтующие нужно разрешить вручную (`inputs.a.x`, `exclude=...`)
- Flow остаётся DAG: зависимости направлены от `start` к `end` без произвольных циклов

![Ветвление start → a / b → join → end](assets/06-branch.png)

---

## 7. Артефакты, Parameters, Configs

| Конструкция | Где задаётся | Область действия | Пример |
|---|---|---|---|
| **Artifact** | `self.x = ...` внутри step | шаг → последующие шаги и весь run | `self.metrics = {"accuracy": 0.95}` |
| **Parameter** | `Parameter("alpha", default=0.01, type=float)` в классе flow | конкретный run, задаётся в CLI | `python flow.py run --alpha 0.2` |
| **Config** | `Config("config", default="config.json")` в классе flow | flow/deployment, читается до старта (2.13+) | `python flow.py --config config config.json run` |

- **Artifact** сохраняется автоматически после успешного step; доступен в следующих step, через Client API, карточки и даже в других flow; в ветках одинаковые имена с разными значениями создают неоднозначность
- **Parameter** типизируется по значению по умолчанию (или `type=`), поддерживает `required=True`, `JSONType`; внутри flow доступен как read-only артефакт
- **Config** позволяет настраивать в том числе декораторы (`config_expr`), например `@timeout(seconds=config.timeout)`; в методах доступен через `self.config.timeout`; `--config`/`--config-value` указываются до команды `run`
- Все три конструкции сохраняются в запуске; при `resume` используются исходные Parameters и Configs, менять их нельзя

![Области видимости: Flow — Configs, Run — Parameters, Step — Artifacts](assets/07-artifacts-scopes.png)

---

## 8. Доступ к артефактам завершённого запуска

**CLI:**

```bash
python model_selection.py show          # граф flow
python model_selection.py card view join # карточка шага (если используется @card)
```

**Client API** — иерархия объектов `Metaflow → Flow → Run → Step → Task → DataArtifact`:

```python
from metaflow import Flow, Step

run = Flow("ModelSelectionFlow").latest_successful_run
print(run.data.best_model)
print(Step(f"{run.pathspec}/model_logreg").task.data.metrics)
```

- `Run("FlowName/2")`, `Step("FlowName/2/join")`, pathspec `Flow/run/step/task`
- `latest_run` — последний запуск (может быть упавшим), `latest_successful_run` — последний успешный
- У `Task` доступны `.data`, `.artifacts`, `.successful`, `.exception`, `.stdout`, `.stderr`; у `Run` — `.successful`, `.finished`, `.data`
- Client API фильтрует объекты по текущему namespace; локальные метаданные лежат в `.metaflow/`

`@card` добавляет к шагу визуальный отчёт (Default Card показывает параметры, артефакты, метаданные и DAG); карточки сохраняются и версионируются. Локальный просмотр: `python flow.py card server` → `http://localhost:8324`

![Иерархия объектов Client API](assets/08-client-api-hierarchy.png)

![Пример Default Card: параметры, артефакты и DAG](assets/09-card-example.png)

---

## 9. Сбой, `resume` и `spin`

**Что происходит при сбое:**

- Flow останавливается на упавшем step; в логах видны `run-id/step/task-id`
- Артефакты уже успешных step сохранены — их не нужно пересчитывать

**`resume`:**

```bash
python model_selection.py resume                 # продолжить последний локальный run с упавшего шага
python model_selection.py resume --origin-run-id 3
python model_selection.py resume start           # начать с более раннего шага
```

- Успешные шаги переиспользуются, создаётся новый run id
- Код изменённого шага применяется, а Parameters и Configs берутся из исходного run — менять их при `resume` нельзя
- `resume` можно использовать и для локального разбора упавшего production run по его `--origin-run-id`

**`spin` (2.19+):**

```bash
python model_selection.py spin model_logreg
python model_selection.py spin model_logreg --persist
python model_selection.py spin 32455/train/355   # входные артефакты конкретного task
```

- Выполняет один step с входными артефактами последнего или указанного прошлого run
- По умолчанию не пишет метаданные и артефакты, не отображается в UI и Client API и не работает удалённо; `--persist` сохраняет результат в локальный `.metaflow_spin` (доступ через `inspect_spin(".")`); `--artifacts-module` позволяет подменить входные артефакты
- Удобен для разработки отдельного шага, работы с `@card` (`card server --mode spin`) и unit-тестов; с conditionals может работать нестабильно
- Это не замена `resume`: `resume` продолжает реальный упавший запуск, `spin` — быстрый локальный эксперимент с одним шагом

**Дополнительно для устойчивости:** `@retry` (по умолчанию 3 попытки), `@catch` (поймать ошибку в переменную и продолжить), `@timeout` (ограничить время шага)

![run — выполнить всё, resume — с упавшего шага, spin — один шаг](assets/10-run-resume-spin.png)

---

## 10. Демо: две параллельные модели

**Цель демо:** показать граф, две ветки, артефакты, выбор лучшей модели, сбой и `resume` на локальном CPU.

**Данные:** встроенный датасет `sklearn.datasets.load_breast_cancer()` — не требует сети и GPU.  
**Установка:** macOS/Linux или WSL2 на Windows; `pip install "metaflow>=2.19" scikit-learn`.

**Архитектура flow `ModelSelectionFlow`:**

- `start` загружает данные, делит на train/test и запускает две ветки: `model_logreg` и `model_rf`
- каждая ветка обучает свою модель, сохраняет `self.model_name` и `self.metrics = {"accuracy": ..., "f1": ...}`
- `join(self, inputs)` собирает `self.results`, выбирает `self.best_model` по accuracy и вызывает `self.merge_artifacts(inputs, exclude=["model_name", "metrics"])`
- `finalize` проверяет наличие `ready.txt`: без файла шаг падает с `RuntimeError`, с файлом сохраняет `self.report`
- `end` печатает победителя и метрики

![Граф демо: две параллельные ветки и сбой в finalize](assets/11-demo-flow.png)

---

## 11. Демо: запуск, ветки, сбой, resume и артефакты

**Порядок показа (12 минут):**

1. **Граф:** `python model_selection.py show` — показать ветвление и join
2. **Первый запуск:** `python model_selection.py run` без `ready.txt` — обе ветки успешны, `finalize` падает; зафиксировать run id и сохранённые метрики веток
3. **Исправление и `resume`:**
   ```bash
   touch ready.txt
   python model_selection.py resume
   ```
   Показать, что `start`, `model_logreg`, `model_rf` переиспользованы, а выполнились только `finalize` и `end`
4. **Доступ к артефактам:**
   ```python
   from metaflow import Flow, Step
   run = Flow("ModelSelectionFlow").latest_successful_run
   print(run.data.best_model)
   print(Step(f"{run.pathspec}/model_logreg").task.data.metrics)
   ```
   Сравнить `latest_run` и `latest_successful_run`
5. **Опционально:** `python model_selection.py card view join` и `python model_selection.py spin model_logreg`
6. **Вывод:** показаны граф выполнения, результаты двух веток, артефакты завершённого запуска и восстановление после сбоя

**Что должно быть видно на экране:** граф с двумя ветками, метрики обеих моделей, имя лучшей модели, сообщение об ошибке `finalize`, переиспользование успешных шагов после `resume` и значения артефактов через Client API

---

## 12. Масштабирование и production

- **Зависимости:** `@pypi`, `@conda`, поддержка `uv` (2.15.8+); локальные модули и кастомные образы
- **Вычисления:** `@resources`, `@kubernetes`, `@batch`; `foreach` запускает параллельные задачи; `run --with kubernetes`
- **Production:** `@schedule`, `@trigger`, `@project`; деплой в Argo Workflows, AWS Step Functions или Airflow без переписывания кода flow
- **Для семинара это необязательно:** демо полностью локальное; production-декораторы показывают, что тот же flow можно масштабировать дальше

![Local development → Scale to clouds → Operate in production](assets/12-workflow.png)

![Код с декораторами и шесть возможностей Metaflow](assets/13-toolkit.png)

---

## 13. Выводы, ограничения и источники

**Выводы:**

- Metaflow превращает ML-пайплайн в явный граф шагов с checkpoint-ами и автоматическим сохранением артефактов
- Ветвления позволяют сравнить несколько моделей в одном запуске, а `join` — выбрать лучшую и сохранить результаты
- Артефакты доступны после завершения run через Client API, CLI и карточки
- `resume` переиспользует успешные шаги после сбоя и не требует пересчёта всего пайплайна
- `spin` ускоряет разработку отдельного шага, но не заменяет полноценный `resume`

**Ограничения:**

- Локальный режим рассчитан на одну машину; для облака и Kubernetes нужна дополнительная настройка инфраструктуры
- Официальная установка — macOS/Linux; на Windows нужен WSL2/Linux-окружение
- `spin` по умолчанию не сохраняет метаданные/артефакты и не выполняет шаги удалённо
- Metaflow не заменяет версионирование данных (DVC) и model serving; это часть более широкого MLOps-стека

**Источники:**

- [docs.metaflow.org](https://docs.metaflow.org/) — [What is Metaflow](https://docs.metaflow.org/introduction/what-is-metaflow), [Creating Flows](https://docs.metaflow.org/metaflow/basics), [Debugging Flows](https://docs.metaflow.org/metaflow/debugging), [Client API](https://docs.metaflow.org/metaflow/client), [Authoring Flows Incrementally](https://docs.metaflow.org/metaflow/authoring-flows/introduction), [Configuring Flows](https://docs.metaflow.org/metaflow/configuring-flows/introduction), [Production Deployments](https://docs.metaflow.org/production/introduction)
- [Курс: темы для семинаров](https://enginiring-practices-ml-4e22ab.gitlab.io/1.intro/4.%20seminar_topics.html) — тема 3.3 и требования к формату
- [GitHub: Netflix/metaflow](https://github.com/Netflix/metaflow)

---

## Приложение A. Код демо-пайплайна

```python
from pathlib import Path

from metaflow import FlowSpec, step
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split


class ModelSelectionFlow(FlowSpec):
    @step
    def start(self):
        data = load_breast_cancer(as_frame=True)
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            data.data,
            data.target,
            test_size=0.25,
            random_state=42,
            stratify=data.target,
        )
        self.next(self.model_logreg, self.model_rf)

    @step
    def model_logreg(self):
        model = LogisticRegression(max_iter=1000)
        model.fit(self.X_train, self.y_train)
        pred = model.predict(self.X_test)
        self.model_name = "logreg"
        self.metrics = {
            "accuracy": accuracy_score(self.y_test, pred),
            "f1": f1_score(self.y_test, pred),
        }
        self.next(self.join)

    @step
    def model_rf(self):
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(self.X_train, self.y_train)
        pred = model.predict(self.X_test)
        self.model_name = "random_forest"
        self.metrics = {
            "accuracy": accuracy_score(self.y_test, pred),
            "f1": f1_score(self.y_test, pred),
        }
        self.next(self.join)

    @step
    def join(self, inputs):
        self.results = {inp.model_name: inp.metrics for inp in inputs}
        self.best_model = max(self.results, key=lambda name: self.results[name]["accuracy"])
        self.merge_artifacts(inputs, exclude=["model_name", "metrics"])
        self.next(self.finalize)

    @step
    def finalize(self):
        if not Path("ready.txt").exists():
            raise RuntimeError("Simulated failure: create ready.txt and resume")
        self.report = {
            "best_model": self.best_model,
            "results": self.results,
        }
        self.next(self.end)

    @step
    def end(self):
        print("Best model:", self.best_model)
        print("Metrics:", self.results)


if __name__ == "__main__":
    ModelSelectionFlow()
```
