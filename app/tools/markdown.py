# app/tools/markdown.py

from typing import List

from app.api.schemas import Section


def build_markdown(sections: List[Section], keywords: List[str], summary: str) -> str:
    """
    Собирает итоговый ответ в Markdown.

    Это важно по ТЗ: результат сервиса должен поддерживать Markdown-формат.
    Поэтому отдельно выделяем слой форматирования, чтобы:
    - не смешивать его с логикой сегментации и summary;
    - легко менять внешний вид результата;
    - удобно тестировать структуру ответа.
    """
    lines = []
    lines.append("# Конспект лекции")
    lines.append("")

    lines.append("## Краткая выжимка")
    lines.append(summary.strip() if summary.strip() else "Нет краткой выжимки.")
    lines.append("")

    if keywords:
        lines.append("## Ключевые термины")
        for keyword in keywords: lines.append(f"- {keyword}")
        lines.append("")

    if sections:
        lines.append("## Разделы")
        for i, section in enumerate(sections, start=1):
            lines.append(f"### {i}. {section.title}")
            lines.append(section.content.strip())
            lines.append("")

    return "\n".join(lines).strip()
