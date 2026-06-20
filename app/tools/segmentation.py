# app/tools/segmentation.py

import re
from typing import List

from app.api.schemas import Section


def clean_text(text: str) -> str:
    """
    Приводит текст к нормальному виду перед сегментацией.

    Почему это нужно:
    - в лекциях часто бывают лишние пробелы;
    - встречаются табы и пустые строки;
    - если не нормализовать текст, разбиение будет менее стабильным.
    """
    text = text.strip()

    # Убираем пробелы и табы в конце строк перед переносом строки.
    # Например: "текст   \n" -> "текст\n"
    text = re.sub(r"[ \t]+\n", "\n", text)

    # Сжимаем последовательности пробелов и табов внутри строк в один пробел.
    text = re.sub(r"[ \t]+", " ", text)

    # Сжимаем слишком большие блоки пустых строк.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text


def split_by_headings(text: str) -> List[Section]:
    """
    Пытается разбить текст по заголовкам.

    Это предпочтительный способ, потому что заголовки обычно отражают
    структуру лекции лучше, чем простое разбиение по длине.

    Если заголовков нет, функция вернёт пустой список,
    и тогда будет использован запасной способ — разбиение по абзацам.
    """
    lines = text.split("\n")
    sections: List[Section] = []

    current_title = None
    current_buffer = []

    # Простая эвристика для поиска заголовков.
    # Это не идеальный NLP-алгоритм, но для проекта достаточно:
    # главное, чтобы код был понятным и тестируемым.
    heading_pattern = re.compile(
        r"^(?:"
        r"\d+(?:\.\d+)*\s+.+|"
        r"[А-ЯA-ZЁ][^.!?]{2,40}:|"
        r"[А-ЯA-ZЁ][A-Za-zА-Яа-яЁё0-9 \-]{2,60}$"
        r")$"
    )

    for raw_line in lines:
        line = raw_line.strip()

        if not line: continue

        if heading_pattern.match(line):
            # Если перед заголовком уже был текст, сохраняем его как отдельный раздел.
            if current_title is not None and current_buffer:
                sections.append(
                    Section(
                        title=current_title,
                        content="\n".join(current_buffer).strip(),
                    )
                )

            current_title = line.rstrip(":")
            current_buffer = []
        else:
            # Если явного заголовка ещё нет, начинаем с условного "Введения".
            if current_title is None: current_title = "Введение"
            current_buffer.append(line)

    # Сохраняем последний накопленный раздел.
    if current_title is not None and current_buffer:
        sections.append(
            Section(
                title=current_title,
                content="\n".join(current_buffer).strip(),
            )
        )

    return sections


def split_by_paragraphs(text: str, max_paragraphs_per_section: int = 3) -> List[Section]:
    """
    Делит текст на разделы по абзацам, если заголовков нет.

    Это запасной механизм для неструктурированных лекций.
    Он не пытается угадать смысл слишком сложно, а просто собирает
    текст в более крупные смысловые блоки.
    """
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    if not paragraphs: return []

    sections: List[Section] = []
    buffer = []

    for paragraph in paragraphs:
        buffer.append(paragraph)

        if len(buffer) >= max_paragraphs_per_section:
            sections.append(
                Section(
                    title=f"Раздел {len(sections) + 1}",
                    content="\n\n".join(buffer).strip(),
                )
            )
            buffer = []

    if buffer:
        sections.append(
            Section(
                title=f"Раздел {len(sections) + 1}",
                content="\n\n".join(buffer).strip(),
            )
        )

    return sections


def segment_text(text: str) -> List[Section]:
    """
    Главная функция сегментации.

    Логика:
    1. чистим текст;
    2. пробуем найти заголовки;
    3. если заголовков нет — режем по абзацам.

    Почему здесь нет LLM:
    - сегментация должна быть быстрой;
    - она должна быть стабильной;
    - её удобно тестировать обычными unit-тестами.
    """
    text = clean_text(text)

    if not text: return []

    sections = split_by_headings(text)

    if not sections: sections = split_by_paragraphs(text)

    return sections
