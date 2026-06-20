<!-- \README.md -->

# Lecture Notes Generator

Учебный сервис на Python/FastAPI, который превращает текст лекции в структурированный Markdown-конспект с использованием agent-based архитектуры и MCP-подобного интерфейса вызова инструментов.

## Что делает сервис

Сервис принимает текст лекции и поэтапно обрабатывает его:

- разбивает текст на логические разделы;
- выделяет ключевые термины;
- формирует краткую выжимку;
- собирает итоговый Markdown;
- использует агент для управления порядком обработки;
- поддерживает локальный LLM-провайдер через Ollama;
- возвращает вместе с Markdown промежуточные данные и метаданные.

## Почему проект устроен именно так

Проект сделан как учебный пример архитектуры с агентом.  
Здесь важно не просто получить итоговый текст, а показать саму цепочку обработки:

1. API принимает запрос.
2. Агент строит план.
3. Инструменты выполняют отдельные шаги.
4. Результат собирается в Markdown.
5. Пользователь получает готовый конспект.

Такой подход удобен для защиты, потому что можно отдельно показать:

- API;
- agent layer;
- MCP tool interface;
- LLM integration;
- tools;
- тесты.

## Архитектура

Проект разделён на несколько слоёв:

- **API** — принимает запросы и возвращает ответы;
- **Agent layer** — строит и исполняет план обработки;
- **MCP tool interface** — даёт единый способ вызывать инструменты;
- **Tools** — сегментация, ключевые слова, summary, Markdown;
- **LLM layer** — планирует последовательность вызова инструментов.

## Основные возможности

- `POST /generate-notes` — генерация конспекта;
- `GET /ui` — встроенный HTML-интерфейс;
- `GET /health` — проверка работоспособности сервера;
- `GET /llm-status` — диагностика LLM-слоя;
- поддержка Markdown-результата;
- обработка текста длиной до 25 000 символов;
- базовые тесты для всех основных частей системы.

## Структура проекта

```text
lecture-notes-generator/
├── .env
├── .env.example
├── README.md
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── orchestrator.py
│   │   ├── prompts.py
│   │   └── state.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_config.py
│   │   ├── llm_client.py
│   │   ├── mcp_server.py
│   │   └── providers/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       └── ollama_provider.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── segmentation.py
│   │   ├── keywords.py
│   │   ├── summary.py
│   │   └── markdown.py
│   └── utils/
│       ├── __init__.py
│       ├── text_cleaner.py
│       └── validators.py
├── scripts/
│   └── check_local_llm.py
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_agent.py
│   ├── test_llm_client.py
│   ├── test_llm_smoke.py
│   ├── test_mcp.py
│   ├── test_tools.py
│   ├── test_ui.py
│   └── test_validators.py
└── docs/
    ├── architecture.md
    ├── api.md
    └── report_template.md
```

# Запуск через Docker

## 1. Клонирование репозитория

```bash
git clone https://github.com/mareyt24/lecture-notes-generator
cd lecture-notes-generator
```

## 2. Настройка переменных окружения

В корне проекта создайте файл `.env` на основе шаблона `.env.example`.

**Linux / macOS**

```bash
cp .env.example .env
```

**Windows (PowerShell)**

```powershell
Copy-Item .env.example .env
```

Файл `.env.example` содержит настройки по умолчанию:

```env
LLM_PROVIDER=ollama
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=mistral
LLM_REQUEST_TIMEOUT_SEC=60
```

При необходимости измените значение `OLLAMA_MODEL`, если планируете использовать другую локальную модель.


---


## 3. Запуск контейнеров

```bash
docker compose up -d
```

---

## 4. Загрузка модели

```bash
docker exec ollama-service ollama pull mistral
```

Загрузка выполняется один раз. После скачивания модель сохраняется в Docker Volume.

---

## 5. Проверка работы

```
http://localhost:8000/health
```

```
http://localhost:8000/llm-status
```

Если подключение успешно, сервис готов к работе.

---

## 6. Использование веб-интерфейса

```
http://localhost:8000/ui
```

Введите текст лекции и получите готовый Markdown-конспект.

---

# Выбор модели

Модель задаётся через переменную окружения:

```env
OLLAMA_MODEL=mistral
```

### Смена модели

Измените:

```env
OLLAMA_MODEL=Другая модель
```

После этого:

```bash
docker exec ollama-service ollama pull Другая модель
docker compose restart
```

---

# Тестирование

Локально:

```bash
pytest -v
```

В Docker:

```bash
docker exec -it lecture-notes-generator-app pytest -v
```

---

# Возможные проблемы

## Ollama не запускается

Возможные причины:

* недостаточно памяти;
* модель ещё не загружена;
* ошибка создания TTY.



---

## Ошибка `could not open a new TTY`

Для Ollama в контейнере это нормальное поведение.

Загрузите модель вручную:

```bash
docker exec ollama-service ollama pull mistral
```

---

## Недостаточно памяти

Если контейнер завершается с ошибкой:

```
signal: killed
```

используйте более лёгкую модель (`tinyllama` и замените промт на поддерживаемый язык) или увеличьте объём выделенной памяти Docker до 6–8 ГБ.

---

## LLM не отвечает

Проверьте:

```
http://localhost:8000/llm-status
```

Если отображается:

```json
"connection": {
    "ok": false
}
```

убедитесь, что:

* контейнер `ollama-service` запущен;
* модель загружена;
* имя модели совпадает со значением `OLLAMA_MODEL`.

---


