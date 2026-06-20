# tests/test_llm_client.py

import os
import sys
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.services.llm_client import LLMClient


class TestLLMClient(unittest.TestCase):
    def test_local_provider_status(self):
        """
        Проверяем, что клиент в локальном режиме отдаёт статус провайдера.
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

            self.assertEqual(status["provider"], "ollama")
            self.assertEqual(status["model"], "mistral")

    def test_plan_tool_sequence_without_provider(self):
        """
        Если провайдер не настроен, должен вернуться fallback-план.
        """
        with patch.dict(os.environ, {"LLM_PROVIDER": "unknown"}, clear=True):
            client = LLMClient()

            plan = client.plan_tool_sequence(
                text="Текст лекции",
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
