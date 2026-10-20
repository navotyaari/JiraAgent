from unittest.mock import MagicMock, patch

from config.manager import Config
from ai.base import AIResponse, ToolCallProposal
from ai.claude import ClaudeAdapter


FAKE_CONFIG = Config(
    jira_base_url="https://fake.atlassian.net",
    credentials_path="~/.jira-agent/credentials",
    ai_provider="claude",
    ai_model="claude-3-5-sonnet-20241022",
)

FAKE_TOOLS = [
    {
        "name": "list_projects",
        "description": "List all Jira projects.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    }
]

FAKE_MESSAGES = [{"role": "user", "content": "List all projects", "tool_call_id": None}]


def _make_text_block(text: str) -> MagicMock:
    block = MagicMock()
    block.type = "text"
    block.text = text
    return block


def _make_tool_use_block(tool_call_id: str, tool_name: str, arguments: dict) -> MagicMock:
    block = MagicMock()
    block.type = "tool_use"
    block.id = tool_call_id
    block.name = tool_name
    block.input = arguments
    return block


def _make_sdk_response(blocks: list) -> MagicMock:
    response = MagicMock()
    response.content = blocks
    return response


def test_text_response_returns_ai_response_with_text_and_empty_tool_calls():
    sdk_response = _make_sdk_response([_make_text_block("Hello, I can help with that.")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(FAKE_CONFIG)

        result = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    assert isinstance(result, AIResponse)
    assert result.text == "Hello, I can help with that."
    assert result.tool_calls == []


def test_tool_call_response_returns_ai_response_with_tool_call_proposal():
    arguments = {"project_key": "PROJ", "summary": "Fix bug"}
    sdk_response = _make_sdk_response(
        [_make_tool_use_block("tc-001", "create_issue", arguments)]
    )

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(FAKE_CONFIG)

        result = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    assert isinstance(result, AIResponse)
    assert result.text is None
    assert len(result.tool_calls) == 1
    proposal = result.tool_calls[0]
    assert isinstance(proposal, ToolCallProposal)
    assert proposal.tool_call_id == "tc-001"
    assert proposal.tool_name == "create_issue"
    assert proposal.arguments == arguments


def test_model_string_from_config_is_passed_to_sdk():
    sdk_response = _make_sdk_response([_make_text_block("ok")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(FAKE_CONFIG)

        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert sent_kwargs["model"] == FAKE_CONFIG.ai_model


def test_system_prompt_is_passed_as_system_kwarg_when_provided():
    sdk_response = _make_sdk_response([_make_text_block("ok")])
    system_prompt = "You are a Jira assistant."

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(FAKE_CONFIG, system_prompt=system_prompt)

        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert sent_kwargs["system"] == system_prompt


def test_system_kwarg_is_absent_when_no_system_prompt_given():
    sdk_response = _make_sdk_response([_make_text_block("ok")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(FAKE_CONFIG)

        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert "system" not in sent_kwargs


def test_neutral_messages_are_mapped_to_anthropic_format():
    neutral_messages = [
        {"role": "user", "content": "List all projects", "tool_call_id": None},
        {"role": "assistant", "content": "Sure, let me check.", "tool_call_id": None},
    ]
    sdk_response = _make_sdk_response([_make_text_block("ok")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(FAKE_CONFIG)

        adapter.send(neutral_messages, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    sent_messages = sent_kwargs["messages"]
    assert sent_messages[0]["role"] == "user"
    assert sent_messages[0]["content"] == "List all projects"
    assert sent_messages[1]["role"] == "assistant"
    assert sent_messages[1]["content"] == "Sure, let me check."
