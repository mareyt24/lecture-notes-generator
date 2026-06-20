# tests/test_tools.py

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.api.schemas import Section
from app.tools.segmentation import clean_text, segment_text
from app.tools.keywords import extract_keywords
from app.tools.summary import generate_summary
from app.tools.markdown import build_markdown


class TestSegmentation(unittest.TestCase):
    def test_clean_text_removes_extra_spaces(self):
        text = "  Привет,   мир! \n\n\nЭто   тест.  "
        cleaned = clean_text(text)
        self.assertEqual(cleaned, "Привет, мир!\n\nЭто тест.")

    def test_segment_text_with_headings(self):
        text = (
            "Введение\n"
            "Машинное обучение — это раздел искусственного интеллекта.\n\n"
            "Нейронные сети\n"
            "Нейронные сети используются для анализа данных."
        )
        sections = segment_text(text)
        self.assertGreaterEqual(len(sections), 2)
        self.assertEqual(sections[0].title, "Введение")
        self.assertIn("Машинное обучение", sections[0].content)

    def test_segment_text_empty(self):
        self.assertEqual(segment_text("   "), [])


class TestKeywords(unittest.TestCase):
    def test_extract_keywords_empty_input(self):
        self.assertEqual(extract_keywords([]), [])

    def test_extract_keywords_returns_terms(self):
        sections = [
            Section(title="Введение", content="Модель анализирует данные. Данные важны для модели."),
            Section(title="Тема", content="Модель обучается на данных и улучшает прогноз."),
        ]
        keywords = extract_keywords(sections, max_keywords=5)
        # LLM может вернуть "модель" или "анализ данных", проверим наличие хотя бы одного
        self.assertIsInstance(keywords, list)
        self.assertGreater(len(keywords), 0)
        # Проверяем, что слова "модель" или "данные" встречаются в любом виде
        has_model_or_data = any("модель" in kw.lower() or "данные" in kw.lower() for kw in keywords)
        self.assertTrue(has_model_or_data, f"Ключевые слова не содержат 'модель' или 'данные': {keywords}")


class TestSummary(unittest.TestCase):
    def test_generate_summary_contains_content(self):
        sections = [
            Section(title="Введение", content="Первое предложение. Второе предложение."),
            Section(title="Основная часть", content="Третье предложение. Четвёртое предложение."),
        ]
        keywords = ["модель", "данные"]
        summary = generate_summary(sections, keywords)
        self.assertIsInstance(summary, str)
        self.assertGreater(len(summary), 10)
        # Не проверяем конкретный формат, только что есть хоть какое-то содержание

    def test_generate_summary_empty_sections(self):
        summary = generate_summary([], [])
        self.assertTrue(summary)


class TestMarkdown(unittest.TestCase):
    def test_build_markdown_contains_all_blocks(self):
        sections = [
            Section(title="Введение", content="Текст раздела."),
            Section(title="Основная часть", content="Другой текст."),
        ]
        keywords = ["модель", "данные"]
        summary = "Краткая выжимка."
        markdown = build_markdown(sections, keywords, summary)
        self.assertIn("# Конспект лекции", markdown)
        self.assertIn("## Краткая выжимка", markdown)
        self.assertIn("## Ключевые термины", markdown)
        self.assertIn("### 1. Введение", markdown)
        self.assertIn("Краткая выжимка.", markdown)


if __name__ == "__main__":
    unittest.main()