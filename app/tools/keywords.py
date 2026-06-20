# app/tools/keywords.py

import json
import logging
from typing import List
from app.api.schemas import Section
from app.services.llm_client import LLMClient

logger = logging.getLogger(__name__)

def extract_keywords(sections: List[Section], max_keywords: int = 10) -> List[str]:
    """Выделяет ключевые термины через LLM (Ollama)"""
    if not sections:
        return []

    full_text = "\n".join([s.content for s in sections])
    truncated_text = full_text[:3000]

    prompt = f"""Ты — помощник. Выдели из текста лекции ключевые термины (важные понятия, определения, названия).
Ответь строго в формате JSON: {{"keywords": ["термин1", "термин2", ...]}}
Максимум {max_keywords} терминов. Никаких пояснений, только JSON.

Текст:
{truncated_text}
"""
    client = LLMClient()
    response = client.generate_text(prompt)
    logger.info(f"LLM keywords response: {response}")

    # Парсим JSON
    try:
        start = response.find('{')
        end = response.rfind('}') + 1
        if start != -1 and end > start:
            json_str = response[start:end]
            data = json.loads(json_str)
            if "keywords" in data and isinstance(data["keywords"], list):
                return [kw.strip() for kw in data["keywords"][:max_keywords] if kw.strip()]
    except Exception as e:
        logger.error(f"Keywords parse error: {e}")

    # Если не получилось, возвращаем пустой список
    return []