# app/agent/orchestrator.py

from __future__ import annotations

import time

from app.agent.state import AgentState
from app.api.schemas import LectureResponse
from app.services.llm_client import LLMClient
from app.services.mcp_server import MCPToolServer
from app.tools.keywords import extract_keywords
from app.tools.markdown import build_markdown
from app.tools.segmentation import segment_text
from app.tools.summary import generate_summary
from app.utils.validators import validate_lecture_text


def _build_mcp_server() -> MCPToolServer:
    """
    Создаёт MCP-слой и регистрирует все инструменты.

    Почему это вынесено в отдельную функцию:
    - orchestrator становится короче и чище;
    - проще тестировать регистрацию инструментов;
    - сразу видно, какие tools доступны агенту.
    """
    mcp = MCPToolServer()

    mcp.register_tool(
        "segment_text",
        segment_text,
        "Разбивает текст лекции на логические разделы",
    )
    mcp.register_tool(
        "extract_keywords",
        extract_keywords,
        "Выделяет ключевые термины из разделов текста",
    )
    mcp.register_tool(
        "generate_summary",
        generate_summary,
        "Формирует краткую выжимку лекции",
    )
    mcp.register_tool(
        "build_markdown",
        build_markdown,
        "Собирает итоговый ответ в Markdown-формате",
    )

    return mcp


def _safe_plan(plan: list[str], available_tools: list[str]) -> list[str]:
    """
    Делает план безопасным и предсказуемым.

    Даже если LLM вернёт странный порядок, мы приводим его к рабочему виду,
    потому что некоторые шаги зависят друг от друга.
    """
    required_order = [
        "segment_text",
        "extract_keywords",
        "generate_summary",
        "build_markdown",
    ]

    allowed_set = set(available_tools)
    cleaned = [step for step in plan if step in allowed_set]

    # Убираем дубли.
    unique: list[str] = []
    for step in cleaned:
        if step not in unique:
            unique.append(step)

    # Гарантируем наличие всех обязательных шагов.
    for step in required_order:
        if step in allowed_set and step not in unique:
            unique.append(step)

    # Приводим к правильному порядку зависимостей.
    order_index = {name: index for index, name in enumerate(required_order)}
    unique.sort(key=lambda name: order_index.get(name, 999))

    return unique


def generate_lecture_notes(
    text: str,
    llm_client: LLMClient | None = None,
    mcp_server: MCPToolServer | None = None,
) -> LectureResponse:
    """
    Главная функция агентной обработки текста.

    Здесь реализована ключевая идея проекта:
    - агент получает текст;
    - LLM предлагает порядок действий;
    - агент вызывает инструменты через MCP-интерфейс;
    - результат собирается в Markdown.

    Почему здесь есть optional-параметры:
    - так проще писать тесты;
    - можно подменять LLMClient и MCP-сервер;
    - production-вызов остаётся простым: generate_lecture_notes(text).
    """
    start_time = time.perf_counter()

    try:
        # Проверяем вход заранее.
        # Это защищает и API, и прямой вызов функции из тестов или скриптов.
        normalized_text = validate_lecture_text(text)

        state = AgentState(text=normalized_text)
        mcp = mcp_server or _build_mcp_server()

        # Точка подключения к LLM.
        # Если провайдер не настроен, внутри клиента сработает fallback-план.
        llm = llm_client or LLMClient()

        available_tools = mcp.list_tools()
        planned_steps = llm.plan_tool_sequence(
            text=state.text,
            available_tools=available_tools,
        )
        state.execution_order = _safe_plan(planned_steps, available_tools)

        # Последовательное выполнение pipeline.
        # Здесь важно не "магически" объединять шаги:
        # по ТЗ агент должен именно управлять цепочкой вызовов.
        for step in state.execution_order:
            if step == "segment_text":
                state.sections = mcp.call_tool("segment_text", state.text)

            elif step == "extract_keywords":
                if not state.sections:
                    state.sections = mcp.call_tool("segment_text", state.text)
                state.keywords = mcp.call_tool("extract_keywords", state.sections)

            elif step == "generate_summary":
                if not state.sections:
                    state.sections = mcp.call_tool("segment_text", state.text)
                if not state.keywords:
                    state.keywords = mcp.call_tool("extract_keywords", state.sections)
                state.summary = mcp.call_tool("generate_summary", state.sections, state.keywords)

            elif step == "build_markdown":
                if not state.sections:
                    state.sections = mcp.call_tool("segment_text", state.text)
                if not state.keywords:
                    state.keywords = mcp.call_tool("extract_keywords", state.sections)
                if not state.summary:
                    state.summary = mcp.call_tool("generate_summary", state.sections, state.keywords)

                state.markdown = mcp.call_tool(
                    "build_markdown",
                    state.sections,
                    state.keywords,
                    state.summary,
                )

        # Страховка: если план оказался неполным, всё равно собираем финальный ответ.
        if not state.markdown:
            if not state.sections:
                state.sections = mcp.call_tool("segment_text", state.text)
            if not state.keywords:
                state.keywords = mcp.call_tool("extract_keywords", state.sections)
            if not state.summary:
                state.summary = mcp.call_tool("generate_summary", state.sections, state.keywords)

            state.markdown = mcp.call_tool(
                "build_markdown",
                state.sections,
                state.keywords,
                state.summary,
            )

        processing_time_ms = int((time.perf_counter() - start_time) * 1000)

        return LectureResponse(
            markdown=state.markdown,
            sections=state.sections,
            keywords=state.keywords,
            summary=state.summary,
            processing_time_ms=processing_time_ms,
            status="success",
            error=None,
        )

    except (TypeError, ValueError) as exc:
        # Ошибки валидации и плохой ввод лучше возвращать как контролируемый ответ.
        processing_time_ms = int((time.perf_counter() - start_time) * 1000)

        return LectureResponse(
            markdown="",
            sections=[],
            keywords=[],
            summary="",
            processing_time_ms=processing_time_ms,
            status="error",
            error=str(exc),
        )

    except Exception as exc:
        # Любая неожиданная ошибка не должна ронять весь API.
        # Для учебного проекта это особенно полезно: сервис всегда отвечает структурно.
        processing_time_ms = int((time.perf_counter() - start_time) * 1000)

        return LectureResponse(
            markdown="",
            sections=[],
            keywords=[],
            summary="",
            processing_time_ms=processing_time_ms,
            status="error",
            error=str(exc),
        )
