# \scripts\check_local_llm.py

from pathlib import Path
import sys


# Добавляем корень проекта в sys.path.
#
# Почему это нужно:
# - этот файл лежит в папке scripts/;
# - пакет app/ находится уровнем выше;
# - при запуске из IDLE, из scripts/ или напрямую Python может не видеть корень проекта;
# - без этого импорт app.services.llm_client упадёт с ModuleNotFoundError.
#
# Path(__file__).resolve() даёт полный путь до этого файла.
# .parent поднимает нас в папку scripts.
# .parent.parent поднимает ещё на уровень выше — в корень проекта.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.llm_client import LLMClient


def main() -> None:
    """
    Ручная проверка локальной LLM без запуска всего FastAPI-приложения.

    Что проверяем:
    1. Подхватилась ли конфигурация из .env.
    2. Доступен ли провайдер LLM.
    3. Отвечает ли Ollama.
    4. Возвращает ли LLM план инструментов.

    Почему это полезно:
    - помогает быстро понять, проблема в LLM или в API;
    - удобно для отладки на Windows;
    - удобно показывать на защите, что агентный слой действительно работает.
    """
    client = LLMClient()

    print("=" * 60)
    print("LLM CONFIG")
    print("=" * 60)
    print(client.get_status())

    print("\n" + "=" * 60)
    print("LLM CONNECTION CHECK")
    print("=" * 60)
    print(client.check_connection())

    print("\n" + "=" * 60)
    print("TOOL PLANNING TEST")
    print("=" * 60)

    sample_text = (
        "Введение\n"
        "Машинное обучение — это раздел искусственного интеллекта.\n\n"
        "Нейронные сети\n"
        "Нейронные сети используются для анализа данных."
    )

    available_tools = [
        "segment_text",
        "extract_keywords",
        "generate_summary",
        "build_markdown",
    ]

    # Просим клиент построить план вызова инструментов.
    # Даже если локальная модель недоступна, должен сработать fallback-план.
    plan = client.plan_tool_sequence(
        text=sample_text,
        available_tools=available_tools,
    )

    print(plan)

    print("\n" + "=" * 60)
    print("CHECK FINISHED")
    print("=" * 60)


if __name__ == "__main__":
    main()
