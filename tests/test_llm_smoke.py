import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.services.llm_client import LLMClient


class TestLLMSmoke(unittest.TestCase):
    def test_get_status_returns_dict(self):
        """
        Проверяем, что LLMClient всегда умеет отдать диагностический статус.

        Это важно, потому что /llm-status должен работать даже тогда,
        когда локальная модель не поднята.
        """
        with patch.dict(
            os.environ,
            {
                "LLM_PROVIDER": "ollama",
                "OLLAMA_HOST": "http://localhost:11434",
                "OLLAMA_MODEL": "mistral",
                "LLM_REQUEST_TIMEOUT_SEC": "60",
            },
            clear=True,
        ):
            client = LLMClient()
            status = client.get_status()

            self.assertIsInstance(status, dict)
            self.assertEqual(status["provider"], "ollama")
            self.assertIn("available", status)

    def test_check_connection_does_not_crash(self):
        """
        Проверяем, что проверка соединения возвращает структурированный ответ,
        а не выбрасывает исключение наружу.

        Для учебного проекта это важно: UI и API должны получать понятную диагностику.
        """
        with patch.dict(
            os.environ,
            {
                "LLM_PROVIDER": "unknown",
                "OLLAMA_HOST": "http://localhost:11434",
                "OLLAMA_MODEL": "mistral",
                "LLM_REQUEST_TIMEOUT_SEC": "60",
            },
            clear=True,
        ):
            client = LLMClient()
            result = client.check_connection()

            self.assertIsInstance(result, dict)
            self.assertIn("ok", result)
            self.assertFalse(result["ok"])

    def test_fallback_plan_is_safe(self):
        """
        Если LLM-провайдер недоступен, клиент должен вернуть безопасный план,
        а не падать и не возвращать мусор.
        """
        with patch.dict(os.environ, {"LLM_PROVIDER": "unknown"}, clear=True):
            client = LLMClient()

            plan = client.plan_tool_sequence(
                text="Введение. Текст лекции.",
                available_tools=[
                    "segment_text",
                    "extract_keywords",
                    "generate_summary",
                    "build_markdown",
                ],
            )

            self.assertEqual(
                plan,
                [
                    "segment_text",
                    "extract_keywords",
                    "generate_summary",
                    "build_markdown",
                ],
            )


if __name__ == "__main__":
    unittest.main()
