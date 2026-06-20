# \tests\test_ui.py

"""
Тесты для UI-страницы.

Почему это нужно:
- по ТЗ у проекта есть UI;
- UI — часть пользовательского сценария;
- даже простая HTML-страница должна быть проверена как endpoint.
"""

import os
import sys
import unittest

from fastapi.testclient import TestClient


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.main import app


class TestUI(unittest.TestCase):
    def setUp(self):
        """
        Создаём клиент для тестирования FastAPI-приложения без отдельного сервера.
        """
        self.client = TestClient(app)

    def test_ui_page(self):
        """
        Проверяем, что UI страница открывается и содержит основные элементы.
        """
        response = self.client.get("/ui")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Lecture Notes Generator", response.text)
        self.assertIn("<textarea", response.text)
        self.assertIn("generateNotes", response.text)
        self.assertIn("/generate-notes", response.text)
        self.assertIn("Скопировать Markdown", response.text)
        self.assertIn("Скопировать метаданные", response.text)


if __name__ == "__main__":
    unittest.main()
