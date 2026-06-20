# app/services/mcp_server.py

from dataclasses import dataclass
from typing import Any, Callable, Dict, List


ToolFunction = Callable[..., Any]


@dataclass(frozen=True)
class MCPTool:
    """
    Описание одного инструмента в MCP-слое.

    Идея здесь простая:
    - агент работает с именем инструмента;
    - внутренняя реализация функции скрыта;
    - позже этот слой можно заменить на настоящий MCP-адаптер без переписывания tools.
    """
    name: str
    description: str
    func: ToolFunction


class MCPToolServer:
    """
    Упрощённый внутренний MCP-интерфейс для проекта.

    Это не полноценный внешний MCP-сервер, а аккуратная прослойка:
    - регистрирует инструменты;
    - выдаёт список доступных tools;
    - вызывает их по имени;
    - даёт единый интерфейс для agent layer.
    """

    def __init__(self) -> None:
        self._tools: Dict[str, MCPTool] = {}

    def register_tool(self, name: str, func: ToolFunction, description: str = "") -> None:
        """
        Регистрирует инструмент в MCP-слое.

        Почему проверяем callable:
        если случайно зарегистрировать не функцию, ошибка должна быть явной
        уже на этапе сборки pipeline, а не во время обработки лекции.
        """
        if not callable(func):
            raise TypeError(f"Tool '{name}' must be callable")

        if name in self._tools:
            # Дублирование имени инструмента почти всегда ошибка конфигурации.
            # Лучше поймать её сразу, чем перезаписать старую реализацию молча.
            raise ValueError(f"Tool '{name}' is already registered")

        self._tools[name] = MCPTool(
            name=name,
            description=description,
            func=func,
        )

    def call_tool(self, name: str, *args: Any, **kwargs: Any) -> Any:
        """
        Вызывает зарегистрированный инструмент по имени.

        Почему это нужно:
        - agent layer не должен знать, где и как реализована функция;
        - так проще логировать и тестировать каждый шаг;
        - интерфейс получается стабильным и прозрачным.
        """
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool '{name}' is not registered")

        return tool.func(*args, **kwargs)

    def list_tools(self) -> List[str]:
        """
        Возвращает список доступных инструментов.

        Агент использует это, чтобы понимать, какие шаги вообще разрешены.
        """
        return list(self._tools.keys())

    def describe_tools(self) -> List[dict]:
        """
        Возвращает краткое описание всех инструментов.

        Полезно для отладки и для будущего расширения LLM-планировщика.
        """
        return [
            {
                "name": tool.name,
                "description": tool.description,
            }
            for tool in sorted(self._tools.values(), key=lambda item: item.name)
        ]
