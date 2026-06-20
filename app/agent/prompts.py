# app/agent/prompts.py

DEFAULT_TOOL_PLAN = [
    "segment_text",
    "extract_keywords",
    "generate_summary",
    "build_markdown",
]


def build_tool_planning_prompt(text: str, available_tools: list[str]) -> str:
    """
    Формирует промпт для LLM-планировщика.

    Почему промпт выделен отдельно:
    - это отделяет текст инструкции от кода логики;
    - так проще менять поведение агента;
    - в отчёте проще показать роль LLM в цепочке обработки.
    """
    tools = ", ".join(available_tools)

    return f"""
Ты — агент для обработки текста лекции.

Твоя задача: вернуть порядок вызова инструментов для обработки текста.

Доступные инструменты:
{tools}

Нужно использовать только эти шаги, если они доступны:
1. segment_text
2. extract_keywords
3. generate_summary
4. build_markdown

Верни только JSON без пояснений в таком виде:
{{"plan": ["segment_text", "extract_keywords", "generate_summary", "build_markdown"]}}

Текст лекции:
{text}
""".strip()
