# tests/test_mcp.py

"""
Тесты для MCP-слоя.

Почему это важно:
- по ТЗ нужен MCP tool interface;
- агент должен вызывать инструменты через единый интерфейс;
- это отдельная архитектурная часть проекта, её надо проверить отдельно.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.services.mcp_server import MCPToolServer


class TestMCPServer(unittest.TestCase):
    def test_register_and_call_tool(self):
        """
        Проверяем, что инструмент можно зарегистрировать и вызвать по имени.
        """
        server = MCPToolServer()

        def add(a, b):
            return a + b

        server.register_tool("add", add, "Складывает два числа")
        result = server.call_tool("add", 2, 3)

        self.assertEqual(result, 5)

    def test_list_tools(self):
        """
        Проверяем, что сервер возвращает список зарегистрированных инструментов.
        """
        server = MCPToolServer()

        def tool_one():
            return 1

        def tool_two():
            return 2

        server.register_tool("tool_one", tool_one, "Первый инструмент")
        server.register_tool("tool_two", tool_two, "Второй инструмент")

        tools = server.list_tools()

        self.assertIn("tool_one", tools)
        self.assertIn("tool_two", tools)

    def test_call_unregistered_tool_raises(self):
        """
        Вызов неизвестного инструмента должен завершаться ошибкой.
        Это защита от некорректного использования MCP-слоя.
        """
        server = MCPToolServer()

        with self.assertRaises(KeyError):
            server.call_tool("unknown_tool")


if __name__ == "__main__":
    unittest.main()
