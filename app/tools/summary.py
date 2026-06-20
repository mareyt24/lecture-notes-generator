# app/tools/summary.py

import re
import json
from typing import List
from app.api.schemas import Section
from app.services.llm_client import LLMClient

def generate_summary(sections: List[Section], keywords: List[str]) -> str:
    if not sections:
        return "Текст лекции отсутствует."

    full_text = "\n".join([s.content for s in sections])
    # Ограничиваем длину для LLM
    truncated_text = full_text[:4000]

    # Промпт: просим только выжимку, без терминов и без лишних фраз
    prompt = f"""Ты — ассистент, который составляет краткую выжимку лекции.
Напиши выжимку из 3-5 предложений, передающую главную мысль текста.
Выжимка должна быть связным текстом на русском языке.
НЕ включай в выжимку слова "Ключевые термины:", не перечисляй термины.
НЕ начинай с фразы "Выжимка:".
Просто напиши текст.

Текст лекции:
{truncated_text}
"""
    client = LLMClient()
    raw_summary = client.generate_text(prompt)

    # Постобработка: удаляем возможные фразы "Ключевые термины:" и "Выжимка:"
    raw_summary = re.sub(r'(?i)(ключевые термины:).*?($|\n)', '', raw_summary)
    raw_summary = re.sub(r'(?i)^выжимка:\s*', '', raw_summary)
    raw_summary = raw_summary.strip()

    # Если LLM не ответила или вернула пустую строку – fallback
    if not raw_summary or len(raw_summary) < 20:
        sentences = re.split(r'[.!?]', sections[0].content)
        fallback = (sentences[0] + '.') if sentences else sections[0].content[:200]
        raw_summary = fallback

    return raw_summary