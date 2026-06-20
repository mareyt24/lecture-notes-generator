# app/agent/state.py

from dataclasses import dataclass, field
from typing import List

from app.api.schemas import Section


@dataclass
class AgentState:
    """
    Состояние агента во время обработки текста.

    Почему state нужен отдельно:
    - агент делает несколько шагов подряд;
    - промежуточные результаты надо где-то хранить;
    - так код оркестрации становится чище и понятнее.
    """
    text: str
    sections: List[Section] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    summary: str = ""
    markdown: str = ""
    execution_order: List[str] = field(default_factory=list)
