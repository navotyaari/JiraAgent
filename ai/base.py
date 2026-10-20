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
    @abstractmethod
    def send(self, messages: list, tools: list) -> AIResponse: ...
