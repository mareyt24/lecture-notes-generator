# app/services/llm_config.py

from __future__ import annotations

from dataclasses import dataclass, field
import os

from dotenv import load_dotenv


# Загружаем .env на уровне модуля, чтобы локальный запуск был простым.
# Это удобно для учебного проекта: не нужно отдельно настраивать окружение
# в каждом скрипте или тесте.
load_dotenv()


def _read_str_env(name: str, default: str) -> str:
    """
    Читает строку из окружения.

    Почему это не делаем прямо в полях dataclass:
    - значения должны читаться в момент создания объекта;
    - тогда тесты с patch.dict(os.environ) работают предсказуемо;
    - это делает конфиг реально динамическим, а не "застывшим" при импорте.
    """
    return os.getenv(name, default).strip()


def _read_int_env(name: str, default: int) -> int:
    """
    Читает целое число из окружения.

    Если в .env случайно окажется мусор, лучше упасть явно,
    чем тихо запустить проект с неверным таймаутом.
    """
    raw_value = os.getenv(name)
    if raw_value is None:
        return default

    return int(raw_value.strip())


@dataclass(frozen=True)
class LLMConfig:
    """
    Единая конфигурация для LLM-слоя.

    Почему это отдельный класс:
    - orchestrator и provider не должны читать env напрямую;
    - конфиг легко мокать в тестах;
    - позже можно добавить другие провайдеры без переписывания логики.
    """
    provider: str = field(default_factory=lambda: _read_str_env("LLM_PROVIDER", "ollama").lower())
    ollama_host: str = field(default_factory=lambda: _read_str_env("OLLAMA_HOST", "http://localhost:11434"))
    ollama_model: str = field(default_factory=lambda: _read_str_env("OLLAMA_MODEL", "mistral"))
    request_timeout_sec: int = field(default_factory=lambda: _read_int_env("LLM_REQUEST_TIMEOUT_SEC", 60))
