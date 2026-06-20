# app/utils/validators.py

from __future__ import annotations

from dataclasses import dataclass


MAX_LECTURE_TEXT_LENGTH = 25_000


def normalize_input_text(text: str) -> str:
    """
    Приводит входной текст к предсказуемому виду перед обработкой.

    Почему это важно:
    - реальные лекции часто приходят с разными переводами строк;
    - в тексте могут быть лишние пробелы в конце строк;
    - сегментация и summary работают стабильнее, если вход не "грязный".

    При этом мы НЕ схлопываем все пробелы внутри строк,
    потому что это может повредить структуру текста и заголовки.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Убираем хвостовые пробелы в строках, но не ломаем абзацы.
    lines = [line.rstrip() for line in text.split("\n")]

    # trim по краям нужен, чтобы отсеять пустоту в начале и конце.
    return "\n".join(lines).strip()


def validate_lecture_text(text: str, max_length: int = MAX_LECTURE_TEXT_LENGTH) -> str:
    """
    Проверяет входной текст до запуска агента.

    Почему это вынесено отдельно:
    - API-схема ловит базовые ошибки;
    - этот слой защищает и прямой вызов orchestrator.generate_lecture_notes();
    - так проще повторно использовать в других местах проекта.

    Возвращает уже нормализованный текст.
    """
    if not isinstance(text, str):
        raise TypeError("Lecture text must be a string")

    normalized = normalize_input_text(text)

    if not normalized:
        raise ValueError("Lecture text must not be empty")

    if len(normalized) > max_length:
        raise ValueError(f"Lecture text must be at most {max_length} characters")

    return normalized
