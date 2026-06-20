
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from app.agent.orchestrator import generate_lecture_notes
from app.api.schemas import LectureRequest, LectureResponse
from app.services.llm_client import LLMClient


router = APIRouter()


def _build_ui_html() -> str:
    """
    Собирает простую HTML-страницу для ручной проверки сервиса.

    Почему UI сделан здесь, а не в отдельном фронтенд-проекте:
    - для учебного проекта важнее показать end-to-end работу;
    - не нужно добавлять лишний стек и отдельную сборку;
    - браузерный интерфейс сразу использует тот же REST API;
    - на защите можно быстро показать полный сценарий: ввод -> обработка -> Markdown.

    Почему добавлены кнопки копирования:
    - это типичная и удобная функция для текстовых сервисов;
    - пользователь сразу может забрать результат в буфер обмена;
    - это делает UI практичнее без усложнения архитектуры.
    """
    return """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Lecture Notes Generator</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 24px;
            background: #f6f7f9;
            color: #1f1f1f;
        }

        .container {
            max-width: 1100px;
            margin: 0 auto;
            background: #ffffff;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 6px 24px rgba(0, 0, 0, 0.08);
        }

        h1 {
            margin-top: 0;
        }

        .hint {
            color: #666;
            margin-bottom: 16px;
        }

        textarea {
            width: 100%;
            min-height: 260px;
            padding: 12px;
            box-sizing: border-box;
            border: 1px solid #ccc;
            border-radius: 8px;
            resize: vertical;
            font-size: 15px;
            line-height: 1.5;
        }

        .actions {
            margin-top: 12px;
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
        }

        button {
            padding: 10px 16px;
            border: none;
            border-radius: 8px;
            background: #2563eb;
            color: white;
            font-size: 15px;
            cursor: pointer;
        }

        button.secondary {
            background: #475569;
        }

        button.ghost {
            background: #e2e8f0;
            color: #111827;
        }

        button:disabled {
            opacity: 0.7;
            cursor: not-allowed;
        }

        .grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            margin-top: 20px;
        }

        .panel {
            border: 1px solid #e5e7eb;
            border-radius: 10px;
            padding: 16px;
            background: #fafafa;
            min-height: 200px;
        }

        .panel-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 10px;
        }

        .panel-header h3 {
            margin: 0;
        }

        pre {
            white-space: pre-wrap;
            word-break: break-word;
            margin: 0;
            font-size: 14px;
            line-height: 1.5;
        }

        .status {
            margin-top: 12px;
            font-weight: bold;
        }

        .small {
            font-size: 13px;
            color: #666;
        }

        .copy-feedback {
            font-size: 13px;
            color: #166534;
            min-height: 18px;
            margin-top: 8px;
        }

        @media (max-width: 900px) {
            .grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Lecture Notes Generator</h1>
        <div class="hint">
            Вставьте текст лекции и нажмите кнопку. Сервис разобьёт текст на разделы,
            выделит ключевые термины и вернёт итоговый Markdown-конспект.
        </div>

        <!-- textarea нужен специально: лекция почти всегда содержит переносы строк,
             и обычный input здесь был бы неудобен и ломал бы UX. -->
        <textarea id="text" placeholder="Вставьте текст лекции сюда..."></textarea>

        <div class="actions">
            <button id="submitBtn" type="button" onclick="generateNotes()">Сгенерировать конспект</button>
            <button id="clearBtn" type="button" class="ghost" onclick="clearAll()">Очистить</button>
        </div>

        <div id="status" class="status"></div>

        <div class="grid">
            <div class="panel">
                <div class="panel-header">
                    <h3>Markdown</h3>
                    <button id="copyMarkdownBtn" type="button" class="secondary" onclick="copyPanelText('markdown', 'copyMarkdownFeedback', 'copyMarkdownBtn')">
                        Скопировать Markdown
                    </button>
                </div>

                <!-- pre сохраняет структуру Markdown и переносы строк,
                     поэтому результат можно сразу читать и копировать. -->
                <pre id="markdown">Результат появится здесь.</pre>
                <div id="copyMarkdownFeedback" class="copy-feedback"></div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <h3>Метаданные</h3>
                    <button id="copyMetaBtn" type="button" class="secondary" onclick="copyPanelText('meta', 'copyMetaFeedback', 'copyMetaBtn')">
                        Скопировать метаданные
                    </button>
                </div>

                <pre id="meta">Здесь появятся sections, keywords и summary.</pre>
                <div id="copyMetaFeedback" class="copy-feedback"></div>
            </div>
        </div>

        <p class="small">
            Подсказка: этот UI использует тот же endpoint <code>/generate-notes</code>,
            что и внешние клиенты. Поэтому он удобен для быстрой демонстрации и отладки.
        </p>
    </div>

    <script>
        function setFeedback(elementId, message) {
            const element = document.getElementById(elementId);
            if (element) {
                element.textContent = message;
            }
        }

        function resetFeedback() {
            setFeedback("copyMarkdownFeedback", "");
            setFeedback("copyMetaFeedback", "");
        }

        function clearAll() {
            document.getElementById("text").value = "";
            document.getElementById("markdown").textContent = "Результат появится здесь.";
            document.getElementById("meta").textContent = "Здесь появятся sections, keywords и summary.";
            document.getElementById("status").textContent = "";
            resetFeedback();
        }

        async function copyPanelText(sourceId, feedbackId, buttonId) {
            const sourceElement = document.getElementById(sourceId);
            const button = document.getElementById(buttonId);

            if (!sourceElement) {
                setFeedback(feedbackId, "Нечего копировать.");
                return;
            }

            const text = sourceElement.textContent || "";

            if (!text.trim()) {
                setFeedback(feedbackId, "Пустой результат.");
                return;
            }

            try {
                // navigator.clipboard работает в современных браузерах
                // и обычно доступен на localhost как в безопасном контексте.
                await navigator.clipboard.writeText(text);
                setFeedback(feedbackId, "Скопировано в буфер обмена.");
            } catch (error) {
                // Если clipboard API недоступен, используем fallback:
                // временный textarea + execCommand.
                const tempArea = document.createElement("textarea");
                tempArea.value = text;
                tempArea.setAttribute("readonly", "");
                tempArea.style.position = "absolute";
                tempArea.style.left = "-9999px";
                document.body.appendChild(tempArea);
                tempArea.select();

                try {
                    const ok = document.execCommand("copy");
                    setFeedback(feedbackId, ok ? "Скопировано в буфер обмена." : "Не удалось скопировать.");
                } catch (fallbackError) {
                    setFeedback(feedbackId, "Не удалось скопировать.");
                } finally {
                    document.body.removeChild(tempArea);
                }
            }

            // Небольшой UX-плюс: через пару секунд сообщение убирается,
            // чтобы интерфейс не засорялся лишними статусами.
            window.setTimeout(() => {
                setFeedback(feedbackId, "");
            }, 2000);
        }

        async function generateNotes() {
            const textArea = document.getElementById("text");
            const submitBtn = document.getElementById("submitBtn");
            const status = document.getElementById("status");
            const markdown = document.getElementById("markdown");
            const meta = document.getElementById("meta");

            const text = textArea.value.trim();

            // Пустой текст лучше отсеять сразу в UI:
            // это быстрее для пользователя и снижает лишние запросы на сервер.
            if (!text) {
                status.textContent = "Введите текст лекции.";
                markdown.textContent = "Результат появится здесь.";
                meta.textContent = "Здесь появятся sections, keywords и summary.";
                resetFeedback();
                return;
            }

            submitBtn.disabled = true;
            status.textContent = "Обработка...";
            markdown.textContent = "";
            meta.textContent = "";
            resetFeedback();

            try {
                const response = await fetch("/generate-notes", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({ text })
                });

                const data = await response.json();

                if (!response.ok) {
                    // Ошибка показывается явно, чтобы не было "тихого" провала.
                    const errorText = data && data.detail ? data.detail : "Ошибка обработки запроса";
                    status.textContent = "Ошибка";
                    markdown.textContent = errorText;
                    meta.textContent = JSON.stringify(data, null, 2);
                    return;
                }

                status.textContent = data.status === "success" ? "Готово" : "Ошибка";
                markdown.textContent = data.markdown || "";
                meta.textContent = JSON.stringify(
                    {
                        sections: data.sections,
                        keywords: data.keywords,
                        summary: data.summary,
                        processing_time_ms: data.processing_time_ms,
                        status: data.status,
                        error: data.error
                    },
                    null,
                    2
                );
            } catch (error) {
                // Сетевые ошибки отдельно полезны, если backend не запущен
                // или если пользователь открыл UI без сервера.
                status.textContent = "Сетевая ошибка";
                markdown.textContent = String(error);
                meta.textContent = "Не удалось связаться с сервером.";
            } finally {
                submitBtn.disabled = false;
            }
        }
    </script>
</body>
</html>
    """.strip()


@router.get("/ui", response_class=HTMLResponse)
def ui_page() -> HTMLResponse:
    """
    Отдаёт HTML-интерфейс для ручной проверки проекта.

    Почему UI вынесен в отдельный endpoint:
    - корень / остаётся стабильным JSON-ответом для тестов и технической проверки;
    - UI можно открыть отдельно в браузере;
    - контракт API не смешивается с интерфейсом.
    """
    return HTMLResponse(content=_build_ui_html())


@router.post("/generate-notes", response_model=LectureResponse)
def generate_notes(request: LectureRequest) -> LectureResponse:
    """
    Основной endpoint для генерации конспекта.
    """
    try:
        return generate_lecture_notes(request.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/health")
def health():
    """
    Проверка, что сервер работает.
    """
    return {"status": "ok"}


@router.get("/llm-status")
def llm_status():
    """
    Диагностика локальной модели.
    """
    client = LLMClient()

    return {
        "config": client.get_status(),
        "connection": client.check_connection(),
    }
