import json
from unittest.mock import MagicMock, patch

from config.manager import Config
from ai.base import AIResponse, ToolCallProposal
from ai.gemini import GeminiAdapter


FAKE_CONFIG = Config(
    jira_base_url="https://fake.atlassian.net",
    credentials_path="~/.jira-agent/credentials",
    ai_provider="gemini",
    ai_model="gemini-1.5-flash",
)

FAKE_TOOLS = [
    {
        "name": "list_projects",
        "description": "List all Jira projects.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    }
]

FAKE_MESSAGES = [{"role": "user", "content": "List all projects", "tool_call_id": None}]


def _make_text_response(text: str) -> MagicMock:
    part = MagicMock()
    part.text = text
    part.function_call = None
    part.thought = False
    candidate = MagicMock()
    candidate.content.parts = [part]
    response = MagicMock()
    response.candidates = [candidate]
    return response


def _make_function_call_response(tool_name: str, arguments: dict) -> MagicMock:
    fc = MagicMock()
    fc.name = tool_name
    fc.args = arguments
    part = MagicMock()
    part.text = None
    part.function_call = fc
    candidate = MagicMock()
    candidate.content.parts = [part]
    response = MagicMock()
    response.candidates = [candidate]
    return response


def test_text_response_returns_ai_response_with_text():
    gemini_response = _make_text_response("Here are your projects.")

    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.return_value = gemini_response
        adapter = GeminiAdapter(FAKE_CONFIG)
        result = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    assert isinstance(result, AIResponse)
    assert result.text == "Here are your projects."
    assert result.tool_calls == []


def test_function_call_response_returns_ai_response_with_tool_call():
    arguments = {"project_key": "PROJ", "summary": "Fix bug"}
    gemini_response = _make_function_call_response("create_issue", arguments)

    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.return_value = gemini_response
        adapter = GeminiAdapter(FAKE_CONFIG)
        result = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    assert isinstance(result, AIResponse)
    assert result.text is None
    assert len(result.tool_calls) == 1
    proposal = result.tool_calls[0]
    assert isinstance(proposal, ToolCallProposal)
    assert proposal.tool_name == "create_issue"
    assert proposal.arguments == arguments


def test_model_string_from_config_is_passed_to_generate_content():
    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.return_value = _make_text_response("ok")
        adapter = GeminiAdapter(FAKE_CONFIG)
        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    call_kwargs = mock_client.models.generate_content.call_args.kwargs
    assert call_kwargs["model"] == "gemini-1.5-flash"


def test_system_prompt_is_passed_as_system_instruction():
    system_prompt = "You are a Jira assistant."

    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.return_value = _make_text_response("ok")
        adapter = GeminiAdapter(FAKE_CONFIG, system_prompt=system_prompt)
        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    call_kwargs = mock_client.models.generate_content.call_args.kwargs
    assert call_kwargs["config"].system_instruction == system_prompt


def test_system_message_in_history_is_used_as_system_instruction():
    messages_with_system = [
        {"role": "system", "content": "You are a design agent.", "tool_call_id": None},
        {"role": "user", "content": "Write a doc.", "tool_call_id": None},
    ]

    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.return_value = _make_text_response("ok")
        adapter = GeminiAdapter(FAKE_CONFIG)
        adapter.send(messages_with_system, FAKE_TOOLS)

    call_kwargs = mock_client.models.generate_content.call_args.kwargs
    assert call_kwargs["config"].system_instruction == "You are a design agent."
    contents = call_kwargs["contents"]
    assert all(c["role"] != "system" for c in contents)


def test_assistant_tool_call_message_with_null_content_is_not_sent_as_empty_text_part():
    first_response = _make_function_call_response("list_projects", {})
    second_response = _make_text_response("Here are your projects.")

    proposal = ToolCallProposal(tool_call_id=None, tool_name="list_projects", arguments={})

    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.side_effect = [first_response, second_response]
        adapter = GeminiAdapter(FAKE_CONFIG)

        result1 = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)
        tool_call_id = result1.tool_calls[0].tool_call_id

        messages_with_assistant_turn = [
            {"role": "user", "content": "List projects", "tool_call_id": None},
            {"role": "assistant", "content": None, "tool_calls": [proposal], "tool_call_id": None},
            {"role": "tool_result", "content": json.dumps([{"key": "PROJ"}]), "tool_call_id": tool_call_id},
        ]
        result2 = adapter.send(messages_with_assistant_turn, FAKE_TOOLS)

    assert result2.text == "Here are your projects."
    second_call_contents = mock_client.models.generate_content.call_args_list[1].kwargs["contents"]
    for content in second_call_contents:
        if isinstance(content, dict) and content.get("role") == "model":
            for part in content.get("parts", []):
                assert part.get("text") is not None, "model turn must not have a null text part"


def test_tool_result_in_history_is_reconstructed_as_function_call_and_response():
    first_response = _make_function_call_response("list_projects", {})
    second_response = _make_text_response("Here are your projects.")

    messages_first = [{"role": "user", "content": "List projects", "tool_call_id": None}]

    with patch("ai.gemini.genai.Client") as mock_client_class:
        mock_client = mock_client_class.return_value
        mock_client.models.generate_content.side_effect = [first_response, second_response]
        adapter = GeminiAdapter(FAKE_CONFIG)

        result1 = adapter.send(messages_first, FAKE_TOOLS)
        assert len(result1.tool_calls) == 1
        tool_call_id = result1.tool_calls[0].tool_call_id

        messages_second = [
            {"role": "user", "content": "List projects", "tool_call_id": None},
            {
                "role": "tool_result",
                "content": json.dumps([{"key": "PROJ"}]),
                "tool_call_id": tool_call_id,
            },
        ]
        result2 = adapter.send(messages_second, FAKE_TOOLS)
        assert result2.text == "Here are your projects."

    second_call_contents = mock_client.models.generate_content.call_args_list[1].kwargs["contents"]
    assert len(second_call_contents) == 3

    assert second_call_contents[0]["role"] == "user"

    # Model turn is the original Content object preserved verbatim (carries thought_signature).
    assert second_call_contents[1] is first_response.candidates[0].content

    response_turn = second_call_contents[2]
    assert response_turn["role"] == "user"
    assert response_turn["parts"][0]["function_response"]["name"] == "list_projects"
