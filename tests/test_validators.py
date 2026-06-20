# tests/test_validators.py

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.utils.validators import normalize_input_text, validate_lecture_text


class TestValidators(unittest.TestCase):
    def test_normalize_input_text_preserves_paragraphs(self):
        """
        Проверяем, что нормализация не ломает структуру текста.
        Это важно, потому что сегментация опирается на абзацы и заголовки.
        """
        text = "  Введение  \r\n\r\n  Модель обучается.  "
        normalized = normalize_input_text(text)

        self.assertEqual(normalized, "Введение\n\n  Модель обучается.")

    def test_validate_lecture_text_rejects_whitespace_only(self):
        """
        Строка из одних пробелов не должна считаться валидным текстом.
        """
        with self.assertRaises(ValueError):
            validate_lecture_text("   \n\t   ")

    def test_validate_lecture_text_rejects_too_long_text(self):
        """
        Ограничение по длине защищает от слишком тяжёлых запросов.
        """
        with self.assertRaises(ValueError):
            validate_lecture_text("a" * 25001)

    def test_validate_lecture_text_accepts_valid_text(self):
        """
        Нормальный текст должен проходить без ошибок.
        """
        text = "Введение\n\nМашинное обучение — это раздел искусственного интеллекта."
        validated = validate_lecture_text(text)

        self.assertIn("Машинное обучение", validated)


if __name__ == "__main__":
    unittest.main()
