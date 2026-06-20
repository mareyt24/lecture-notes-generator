# tests/test_api.py

"""
Тесты REST API.

Почему это нужно:
- по ТЗ обязательно должен быть REST API;
- именно API является точкой входа для пользователя;
- здесь проверяем не внутреннюю логику, а поведение сервиса как приложения.
"""

import os
import sys
import unittest

from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.main import app


class TestAPI(unittest.TestCase):
    def setUp(self):
        """
        Создаём клиент один раз перед каждым тестом.
        TestClient позволяет проверять FastAPI без запуска отдельного сервера.
        """
        self.client = TestClient(app)

    def test_root_endpoint(self):
        """
        Проверяем, что сервер отвечает на корневой маршрут.
        Это удобно для быстрой проверки, что приложение поднялось.
        """
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("message", response.json())

    def test_generate_notes_success(self):
        """
        Проверяем основной сценарий: текст отправлен, конспект возвращён.
        """
        payload = {
            "text": (
                "Введение\n"
                "Машинное обучение — это раздел искусственного интеллекта.\n\n"
                "Нейронные сети\n"
                "Нейронные сети используются для анализа данных."
            )
        }

        response = self.client.post("/generate-notes", json=payload)

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertIn("markdown", data)
        self.assertIn("sections", data)
        self.assertIn("keywords", data)
        self.assertIn("summary", data)
        self.assertIn("processing_time_ms", data)

    def test_generate_notes_empty_text(self):
        """
        Пустой текст должен быть отклонён ещё на уровне схемы.
        """
        payload = {"text": ""}

        response = self.client.post("/generate-notes", json=payload)

        self.assertEqual(response.status_code, 422)

    def test_generate_notes_too_long_text(self):
        """
        Текст длиннее 25 000 символов должен быть отклонён.
        Это напрямую соответствует нефункциональному требованию проекта.
        """
        payload = {"text": "a" * 25001}

        response = self.client.post("/generate-notes", json=payload)

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
