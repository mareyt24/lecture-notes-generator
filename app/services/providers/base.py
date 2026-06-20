# app/services/providers/base.py

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class LLMProvider(ABC):
    """
    Базовый интерфейс для любых LLM-провайдеров.

    Идея в том, что agent layer не должен знать:
    - OpenAI у нас;
    - Ollama;
    - или любой другой backend.

    Агенту нужны только три вещи:
    1) проверить соединение;
    2) получить статус;
    3) запросить план вызова инструментов.
    """

    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """
        Возвращает диагностическую информацию о провайдере.
        """
        raise NotImplementedError

    @abstractmethod
    def check_connection(self) -> Dict[str, Any]:
        """
        Проверяет, отвечает ли модель.
        """
        raise NotImplementedError

    @abstractmethod
    def plan_tool_sequence(self, text: str, available_tools: List[str]) -> List[str]:
        """
        Просит модель вернуть порядок вызова инструментов.
        """
        raise NotImplementedError
