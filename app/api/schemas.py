# app/api/schemas.py

from typing import List, Optional

from pydantic import BaseModel, Field, constr


# Constr с strip_whitespace=True нужен не только для красоты:
# он отсекает строки из одних пробелов, которые формально не пустые,
# но по смыслу являются пустым вводом.
LectureText = constr(strip_whitespace=True, min_length=1, max_length=25000)


class LectureRequest(BaseModel):
    """
    Модель входного запроса.

    Ограничиваем длину на уровне схемы, чтобы:
    - не запускать агент на заведомо плохом запросе;
    - отдать ошибку раньше;
    - сэкономить время и ресурсы.
    """
    text: LectureText = Field(
        ...,
        description="Текст лекции или конспекта для обработки",
    )


class Section(BaseModel):
    """
    Одна логическая часть текста после сегментации.

    Отдельная модель нужна, чтобы агент и tools работали не со строкой,
    а со структурированным результатом.
    """
    title: str = Field(
        ...,
        description="Название раздела. Если явного заголовка нет, можно использовать автогенерированный.",
    )
    content: str = Field(
        ...,
        description="Текст, относящийся к данному разделу.",
    )


class LectureResponse(BaseModel):
    """
    Итоговый ответ API.

    Мы возвращаем и Markdown, и промежуточные данные.
    Это удобно и для отладки, и для тестов, и для защиты проекта.
    """
    markdown: str = Field(
        ...,
        description="Итоговый конспект в Markdown-формате.",
    )
    sections: List[Section] = Field(
        default_factory=list,
        description="Список выделенных разделов текста.",
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Ключевые термины и фразы.",
    )
    summary: str = Field(
        ...,
        description="Краткая выжимка темы.",
    )
    processing_time_ms: int = Field(
        ...,
        ge=0,
        description="Время обработки запроса в миллисекундах.",
    )
    status: str = Field(
        default="success",
        description="Статус выполнения обработки.",
    )
    error: Optional[str] = Field(
        default=None,
        description="Сообщение об ошибке, если обработка не удалась.",
    )
