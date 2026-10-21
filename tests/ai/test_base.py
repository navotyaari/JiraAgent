import pytest

from ai.base import AIProvider, AIResponse


def _make_text_response() -> AIResponse:
    return AIResponse(text="ok", tool_calls=[])


def test_subclass_without_format_messages_cannot_be_instantiated():
    class IncompleteProvider(AIProvider):
        def _send(self, messages, tools, system_prompt):
            return _make_text_response()

    with pytest.raises(TypeError):
        IncompleteProvider()


def test_send_calls_format_messages_with_history_before_api_call():
    raw_messages = [{"role": "user", "content": "List projects", "tool_call_id": None}]
    formatted_messages = [{"role": "user", "content": "List projects"}]

    class SpyProvider(AIProvider):
        def __init__(self):
            super().__init__()
            self.format_messages_calls = []
            self.send_received = None

        def _format_messages(self, messages: list) -> list:
            self.format_messages_calls.append(messages)
            return formatted_messages

        def _send(self, messages, tools, system_prompt):
            self.send_received = messages
            return _make_text_response()

    provider = SpyProvider()
    provider.send(raw_messages, tools=[])

    assert len(provider.format_messages_calls) == 1
    assert provider.format_messages_calls[0] == raw_messages
    assert provider.send_received == formatted_messages


# --- system_prompt parameter tests (TS-71) ---


def _make_spy_provider(init_system_prompt=None):
    class SpyProvider(AIProvider):
        def __init__(self):
            super().__init__(system_prompt=init_system_prompt)
            self.received_system_prompt = "not-set"

        def _format_messages(self, messages: list) -> list:
            return messages

        def _send(self, messages, tools, system_prompt):
            self.received_system_prompt = system_prompt
            return _make_text_response()

    return SpyProvider()


def test_send_accepts_system_prompt_and_passes_it_to_send_impl():
    provider = _make_spy_provider()
    provider.send([{"role": "user", "content": "hi"}], tools=[], system_prompt="You are a test assistant")
    assert provider.received_system_prompt == "You are a test assistant"


def test_send_system_prompt_defaults_to_none_independent_of_init_value():
    provider = _make_spy_provider(init_system_prompt="init prompt")
    provider.send([{"role": "user", "content": "hi"}], tools=[])
    assert provider.received_system_prompt is None
