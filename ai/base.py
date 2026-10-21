from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCallProposal:
    tool_call_id: str
    tool_name: str
    arguments: dict


@dataclass(frozen=True)
class AIResponse:
    text: str | None
    tool_calls: list[ToolCallProposal]


class AIProvider(ABC):
    def __init__(self, system_prompt: str | None = None) -> None:
        self._system_prompt = system_prompt

    def send(self, messages: list, tools: list, system_prompt: str | None = None) -> AIResponse:
        return self._send(self._format_messages(messages), tools, system_prompt)

    @abstractmethod
    def _format_messages(self, messages: list) -> list: ...

    @abstractmethod
    def _send(self, messages: list, tools: list, system_prompt: str | None) -> AIResponse: ...
