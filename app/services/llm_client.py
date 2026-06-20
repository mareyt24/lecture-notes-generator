# app/services/llm_client.py

from __future__ import annotations

from typing import Any, Dict, List

from app.services.llm_config import LLMConfig
from app.services.providers.base import LLMProvider
from app.services.providers.ollama_provider import OllamaProvider


class LLMClient:
    """
    Фасад над LLM-слоем.

    Зачем он нужен:
    - agent layer не должен знать детали конкретного провайдера;
    - позже можно добавить другую модель без переписывания orchestrator;
    - тесты можно строить вокруг одного стабильного интерфейса.
    """

    def __init__(self, config: LLMConfig | None = None) -> None:
        # Конфиг можно подменить в тестах, но по умолчанию берём его из .env.
        self.config = config or LLMConfig()

        # Сейчас поддерживается локальный режим через Ollama.
        # Это удобно для учебного проекта: нет зависимости от внешнего API.
        if self.config.provider == "ollama":
            self.provider: LLMProvider | None = OllamaProvider(self.config)
        else:
            self.provider = None

    def is_available(self) -> bool:
        """
        Проверяет, создан ли активный провайдер.
        """
        return self.provider is not None

    def get_status(self) -> Dict[str, Any]:
        """
        Возвращает статус LLM-слоя для endpoint'а /llm-status.
        """
        if self.provider is None:
            return {
                "provider": self.config.provider,
                "available": False,
                "mode": "fallback",
            }

        return self.provider.get_status()

    def check_connection(self) -> Dict[str, Any]:
        """
        Проверяет, отвечает ли локальная модель.
        """
        if self.provider is None:
            return {
                "ok": False,
                "error": "LLM provider is not configured",
                "provider": self.config.provider,
            }

        return self.provider.check_connection()

    def plan_tool_sequence(self, text: str, available_tools: List[str]) -> List[str]:
        """
        Просит LLM вернуть порядок вызова инструментов.

        Если провайдер недоступен, возвращается безопасный fallback-план.
        """
        from app.agent.prompts import DEFAULT_TOOL_PLAN

        default_plan = [
            tool for tool in DEFAULT_TOOL_PLAN
            if tool in available_tools
        ]

        if self.provider is None:
            return default_plan

        try:
            plan = self.provider.plan_tool_sequence(text, available_tools)
            return plan if plan else default_plan
        except Exception:
            return default_plan

    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        """
        Генерирует текст через LLM.
        Если провайдер недоступен, возвращает сообщение об ошибке.
        """
        if self.provider is None:
            return "LLM провайдер не настроен. Используется fallback режим."
        return self.provider.generate_text(prompt, system_prompt)