import json
import os
import uuid

from google import genai
from google.genai import types

from ai.base import AIProvider, AIResponse, ToolCallProposal
from config.manager import Config


class GeminiAdapter(AIProvider):
    def __init__(self, config: Config, system_prompt: str | None = None) -> None:
        super().__init__(system_prompt)
        self._model_name = config.ai_model
        self._client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", ""))
        # Maps tool_call_id → (function_name, arguments) so tool_result messages
        # in the neutral format can be reconstructed into Gemini's required
        # model-function_call / user-function_response turn pair.
        self._call_id_to_name: dict[str, str] = {}
        self._call_id_to_args: dict[str, dict] = {}

    def _send(self, messages: list, tools: list, system_prompt: str | None) -> AIResponse:
        effective_system = system_prompt or _extract_system_prompt(messages)
        non_system = [m for m in messages if m.get("role") != "system"]
        contents = self._to_gemini_contents(non_system)

        config_kwargs: dict = {}
        if effective_system:
            config_kwargs["system_instruction"] = effective_system
        if tools:
            config_kwargs["tools"] = [
                types.Tool(function_declarations=_to_function_declarations(tools))
            ]

        response = self._client.models.generate_content(
            model=self._model_name,
            contents=contents,
            config=types.GenerateContentConfig(**config_kwargs),
        )
        return self._parse_response(response)

    def _to_gemini_contents(self, messages: list) -> list:
        contents = []
        i = 0
        while i < len(messages):
            msg = messages[i]
            role = msg["role"]
            if role == "user":
                contents.append({"role": "user", "parts": [{"text": msg["content"]}]})
                i += 1
            elif role == "assistant":
                contents.append({"role": "model", "parts": [{"text": msg["content"]}]})
                i += 1
            elif role == "tool_result":
                # Collect all consecutive tool_results — they came from the same model turn.
                batch = []
                while i < len(messages) and messages[i]["role"] == "tool_result":
                    batch.append(messages[i])
                    i += 1
                # Gemini requires the model's function_call turn to precede the responses.
                contents.append({
                    "role": "model",
                    "parts": [
                        {
                            "function_call": {
                                "name": self._call_id_to_name[m["tool_call_id"]],
                                "args": self._call_id_to_args[m["tool_call_id"]],
                            }
                        }
                        for m in batch
                    ],
                })
                contents.append({
                    "role": "user",
                    "parts": [
                        {
                            "function_response": {
                                "name": self._call_id_to_name[m["tool_call_id"]],
                                "response": json.loads(m["content"]),
                            }
                        }
                        for m in batch
                    ],
                })
            else:
                i += 1
        return contents

    def _parse_response(self, response) -> AIResponse:
        parts = response.candidates[0].content.parts
        text_parts = [p.text for p in parts if p.text]

        tool_calls = []
        for part in parts:
            fc = part.function_call
            if fc is None:
                continue
            call_id = uuid.uuid4().hex[:8]
            args = dict(fc.args)
            self._call_id_to_name[call_id] = fc.name
            self._call_id_to_args[call_id] = args
            tool_calls.append(ToolCallProposal(
                tool_call_id=call_id,
                tool_name=fc.name,
                arguments=args,
            ))

        if tool_calls:
            return AIResponse(text=None, tool_calls=tool_calls)

        return AIResponse(
            text="\n".join(text_parts) if text_parts else None,
            tool_calls=[],
        )


def _extract_system_prompt(messages: list) -> str | None:
    for msg in messages:
        if msg.get("role") == "system":
            return msg["content"]
    return None


def _to_function_declarations(tools: list) -> list:
    return [
        types.FunctionDeclaration(
            name=tool["name"],
            description=tool["description"],
            parameters=tool["input_schema"],
        )
        for tool in tools
    ]
