# app/services/providers/ollama_provider.py

import json
import re
from typing import Any, Dict, List
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.agent.prompts import DEFAULT_TOOL_PLAN, build_tool_planning_prompt
from app.services.llm_config import LLMConfig
from app.services.providers.base import LLMProvider


class OllamaProvider(LLMProvider):
    """
    Провайдер для локальной модели Ollama.

    Почему он нужен отдельно:
    - чтобы заменить внешнюю LLM локальной без переписывания agent layer;
    - чтобы упростить отладку;
    - чтобы можно было показывать на защите, что LLM работает локально.
    """

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.host = config.ollama_host.rstrip("/")
        self.model = config.ollama_model
        self.timeout = config.request_timeout_sec

    def _post_json(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Делает POST-запрос к локальному Ollama API.

        Почему используем urllib, а не requests:
        - не нужен дополнительный пакет;
        - меньше зависимостей;
        - проще запускать учебный проект на любой машине.
        """
        url = f"{self.host}{path}"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        request = Request(
            url=url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urlopen(request, timeout=self.timeout) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)

    def get_status(self) -> Dict[str, Any]:
        """
        Возвращает статус локального LLM-слоя.

        Здесь мы показываем не только модель, но и то,
        какой локальный хост используется.
        """
        return {
            "provider": "ollama",
            "host": self.host,
            "model": self.model,
            "available": True,
            "mode": "local",
        }

    def check_connection(self) -> Dict[str, Any]:
        """
        Проверяет, отвечает ли локальная модель.

        Если Ollama запущена и модель доступна, ok=True.
        Если нет — вернётся понятная ошибка, которую можно показать в /llm-status.
        """
        try:
            data = self._post_json(
                "/api/generate",
                {
                    "model": self.model,
                    "prompt": "Reply only with: OK",
                    "stream": False,
                },
            )

            response_text = str(data.get("response", "")).strip()

            return {
                "ok": bool(response_text),
                "response": response_text,
                "provider": "ollama",
                "host": self.host,
                "model": self.model,
            }

        except (HTTPError, URLError, json.JSONDecodeError, OSError) as exc:
            # Ошибка возвращается не исключением, а в JSON.
            # Это удобнее для диагностики через браузер или Swagger UI.
            return {
                "ok": False,
                "error": str(exc),
                "provider": "ollama",
                "host": self.host,
                "model": self.model,
            }

    def plan_tool_sequence(self, text: str, available_tools: List[str]) -> List[str]:
        """
        Запрашивает у локальной модели порядок вызова инструментов.

        Мы просим модель вернуть план.
        Если модель ошибётся, ниже есть жёсткая нормализация и fallback-план.
        """
        default_plan = [
            tool for tool in DEFAULT_TOOL_PLAN
            if tool in available_tools
        ]

        prompt = build_tool_planning_prompt(text, available_tools)

        try:
            data = self._post_json(
                "/api/generate",
                {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    # Температуру держим низкой, потому что нам нужен
                    # не "креатив", а стабильный план из шагов.
                    "options": {
                        "temperature": 0,
                    },
                },
            )

            raw_output = str(data.get("response", "")).strip()
            parsed_plan = self._parse_plan(raw_output)
            normalized_plan = self._normalize_plan(parsed_plan, available_tools)

            return normalized_plan if normalized_plan else default_plan

        except Exception:
            # Если локальная модель недоступна или ответ сломан,
            # сервис всё равно продолжает работать по безопасному плану.
            return default_plan

    def _parse_plan(self, raw_response: str) -> List[str]:
        """
        Пытается извлечь план из ответа модели.

        Поддерживаем:
        1) JSON вида {"plan": [...]}
        2) простой список через строки или запятые
        """
        raw_response = raw_response.strip()

        try:
            data = json.loads(raw_response)

            if isinstance(data, dict) and isinstance(data.get("plan"), list):
                return [
                    str(item).strip()
                    for item in data["plan"]
                    if str(item).strip()
                ]

            if isinstance(data, list):
                return [
                    str(item).strip()
                    for item in data
                    if str(item).strip()
                ]

        except json.JSONDecodeError:
            pass

        parts = re.split(r"[\n,]+", raw_response)
        return [
            part.strip(" -•\t")
            for part in parts
            if part.strip(" -•\t")
        ]

    def _normalize_plan(self, plan: List[str], available_tools: List[str]) -> List[str]:
        """
        Приводит план к безопасному и предсказуемому виду.

        Почему это нужно:
        - локальная модель может ответить неидеально;
        - агент должен исполнять только известные шаги;
        - порядок обработки должен оставаться правильным.
        """
        allowed_set = set(available_tools)
        cleaned: List[str] = []

        for step in plan:
            if step in allowed_set and step not in cleaned:
                cleaned.append(step)

        for step in DEFAULT_TOOL_PLAN:
            if step in allowed_set and step not in cleaned:
                cleaned.append(step)

        order_index = {name: index for index, name in enumerate(DEFAULT_TOOL_PLAN)}
        cleaned.sort(key=lambda name: order_index.get(name, 999))

        return cleaned

    def generate_text(self, prompt: str, system_prompt: str = "") -> str:
        """
        Отправляет запрос к Ollama и возвращает сгенерированный текст.
        """
        # Собираем полный промпт (если есть system_prompt, добавляем)
        full_prompt = system_prompt + "\n\n" + prompt if system_prompt else prompt

        try:
            data = self._post_json(
                "/api/generate",
                {
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,   # чуть креативности, но не слишком
                        "num_predict": 512,   # ограничиваем длину ответа
                    },
                },
            )
            response = data.get("response", "").strip()
            return response if response else "Не удалось сгенерировать текст."
        except Exception as e:
            # При ошибке возвращаем заглушку, чтобы сервис не падал
            return f"Ошибка генерации: {str(e)}"
