import anthropic

from ai.base import AIProvider, AIResponse, ToolCallProposal
from config.manager import Config

_MAX_TOKENS = 4096


class ClaudeAdapter(AIProvider):
    def __init__(
        self,
        config: Config,
        system_prompt: str | None = None,
        mcp_connection=None,
    ) -> None:
        super().__init__(system_prompt)
        self._client = anthropic.Anthropic()
        self._model = config.ai_model
        self._mcp_connection = mcp_connection
        if mcp_connection is not None:
            mcp_connection.connect()

    def send(self, messages: list, tools: list, system_prompt: str | None = None) -> AIResponse:
        effective = system_prompt if system_prompt is not None else self._system_prompt
        return super().send(messages, tools, effective)

    def _format_messages(self, messages: list) -> list:
        result = []
        for msg in messages:
            role = msg["role"]
            if role == "system":
                continue
            elif role == "assistant" and msg.get("tool_calls"):
                result.append({
                    "role": "assistant",
                    "content": [
                        {"type": "tool_use", "id": call.tool_call_id, "name": call.tool_name, "input": call.arguments}
                        for call in msg["tool_calls"]
                    ],
                })
            elif role == "tool_result":
                result.append({
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": msg["tool_call_id"], "content": msg["content"]}],
                })
            else:
                result.append({"role": role, "content": msg["content"]})
        return _merge_consecutive_tool_results(result)

    def _send(self, messages: list, tools: list, system_prompt: str | None) -> AIResponse:
        effective_tools = self._mcp_connection.get_schemas() if self._mcp_connection else tools
        kwargs: dict = dict(
            model=self._model,
            messages=_to_anthropic_messages(messages),
            tools=effective_tools,
            max_tokens=_MAX_TOKENS,
        )
        if system_prompt:
            kwargs["system"] = system_prompt
        response = self._client.messages.create(**kwargs)
        return _to_ai_response(response)


def _is_tool_result_user_message(msg: dict) -> bool:
    return (
        msg["role"] == "user"
        and isinstance(msg["content"], list)
        and all(block.get("type") == "tool_result" for block in msg["content"])
    )


def _merge_consecutive_tool_results(messages: list) -> list:
    merged = []
    for msg in messages:
        if merged and _is_tool_result_user_message(msg) and _is_tool_result_user_message(merged[-1]):
            merged[-1]["content"] = merged[-1]["content"] + msg["content"]
        else:
            merged.append(msg)
    return merged


def _to_anthropic_messages(messages: list) -> list:
    return [{"role": msg["role"], "content": msg["content"]} for msg in messages]


def _to_ai_response(response) -> AIResponse:
    text_parts = [block.text for block in response.content if block.type == "text"]
    tool_calls = [
        ToolCallProposal(
            tool_call_id=block.id,
            tool_name=block.name,
            arguments=block.input,
        )
        for block in response.content
        if block.type == "tool_use"
    ]
    return AIResponse(
        text="\n".join(text_parts) if text_parts else None,
        tool_calls=tool_calls,
    )
