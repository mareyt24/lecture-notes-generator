# tests/test_agent.py

"""
Тесты для агентного слоя.

Что мы проверяем:
- агент действительно собирает LectureResponse;
- он проходит через цепочку шагов;
- можно подменить планирование LLM через mock;
- результат формируется не пустым.

Почему это важно:
- по ТЗ нужен agent layer;
- по ТЗ агент должен последовательно вызывать инструменты;
- по ТЗ результат должен формироваться автоматически.
"""

import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.agent.orchestrator import generate_lecture_notes


class TestAgentOrchestration(unittest.TestCase):
    def test_generate_lecture_notes_returns_response(self):
        """
        Проверяем, что агент возвращает корректный объект ответа.
        """
        text = (
            "Введение\n"
            "Машинное обучение — это раздел искусственного интеллекта.\n\n"
            "Нейронные сети\n"
            "Нейронные сети используются для анализа данных."
        )

        response = generate_lecture_notes(text)

        self.assertEqual(response.status, "success")
        self.assertTrue(response.markdown)
        self.assertGreaterEqual(len(response.sections), 1)
        self.assertGreaterEqual(len(response.keywords), 1)
        self.assertTrue(response.summary)

    def test_agent_uses_planned_sequence(self):
        """
        Проверяем, что агент способен работать с планом, который возвращает LLM-клиент.

        Здесь мы подменяем метод планирования, чтобы не зависеть от реальной LLM.
        Это правильный подход для тестов: мы тестируем логику агента,
        а не внешний сервис.
        """
        text = (
            "Введение\n"
            "Машинное обучение — это раздел искусственного интеллекта.\n\n"
            "Нейронные сети\n"
            "Нейронные сети используются для анализа данных."
        )

        with patch("app.agent.orchestrator.LLMClient.plan_tool_sequence") as mocked_plan:
            mocked_plan.return_value = [
                "segment_text",
                "extract_keywords",
                "generate_summary",
                "build_markdown",
            ]

            response = generate_lecture_notes(text)

        self.assertEqual(response.status, "success")
        self.assertTrue(response.markdown)
        self.assertGreaterEqual(len(response.sections), 1)


if __name__ == "__main__":
    unittest.main()
