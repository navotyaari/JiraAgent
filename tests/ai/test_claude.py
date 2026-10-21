import pytest
from unittest.mock import MagicMock, patch

from ai.base import AIResponse, ToolCallProposal
from ai.claude import ClaudeAdapter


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


def test_text_response_returns_ai_response_with_text_and_empty_tool_calls(fake_config):
    sdk_response = _make_sdk_response([_make_text_block("Hello, I can help with that.")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)

        result = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    assert isinstance(result, AIResponse)
    assert result.text == "Hello, I can help with that."
    assert result.tool_calls == []


def test_tool_call_response_returns_ai_response_with_tool_call_proposal(fake_config):
    arguments = {"project_key": "PROJ", "summary": "Fix bug"}
    sdk_response = _make_sdk_response(
        [_make_tool_use_block("tc-001", "create_issue", arguments)]
    )

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)

        result = adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    assert isinstance(result, AIResponse)
    assert result.text is None
    assert len(result.tool_calls) == 1
    proposal = result.tool_calls[0]
    assert isinstance(proposal, ToolCallProposal)
    assert proposal.tool_call_id == "tc-001"
    assert proposal.tool_name == "create_issue"
    assert proposal.arguments == arguments


def test_model_string_from_config_is_passed_to_sdk(fake_config):
    sdk_response = _make_sdk_response([_make_text_block("ok")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)

        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert sent_kwargs["model"] == fake_config.ai_model


def test_system_prompt_is_passed_as_system_kwarg_when_provided(fake_config):
    sdk_response = _make_sdk_response([_make_text_block("ok")])
    system_prompt = "You are a Jira assistant."

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config, system_prompt=system_prompt)

        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert sent_kwargs["system"] == system_prompt


def test_system_kwarg_is_absent_when_no_system_prompt_given(fake_config):
    sdk_response = _make_sdk_response([_make_text_block("ok")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)

        adapter.send(FAKE_MESSAGES, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert "system" not in sent_kwargs


def test_neutral_messages_are_mapped_to_anthropic_format(fake_config):
    neutral_messages = [
        {"role": "user", "content": "List all projects", "tool_call_id": None},
        {"role": "assistant", "content": "Sure, let me check.", "tool_call_id": None},
    ]
    sdk_response = _make_sdk_response([_make_text_block("ok")])

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)

        adapter.send(neutral_messages, FAKE_TOOLS)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    sent_messages = sent_kwargs["messages"]
    assert sent_messages[0]["role"] == "user"
    assert sent_messages[0]["content"] == "List all projects"
    assert sent_messages[1]["role"] == "assistant"
    assert sent_messages[1]["content"] == "Sure, let me check."


# --- MCP connection tests (TS-54) ---
# These tests are expected to fail until TS-55 implements mcp_connection support.

MCP_SCHEMAS = [
    {
        "name": "list_projects",
        "description": "List all Jira projects.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    }
]


def test_mcp_schemas_fetched_from_connection_are_passed_to_anthropic_api(fake_config):
    mock_connection = MagicMock()
    mock_connection.get_schemas.return_value = MCP_SCHEMAS

    sdk_response = _make_sdk_response([_make_text_block("ok")])
    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config, mcp_connection=mock_connection)
        adapter.send(FAKE_MESSAGES, tools=[])

    sent_tools = mock_client.messages.create.call_args.kwargs["tools"]
    assert sent_tools == MCP_SCHEMAS


def test_mcp_connection_error_raised_before_first_turn(fake_config):
    mock_connection = MagicMock()
    mock_connection.connect.side_effect = ConnectionError("MCP server unreachable")

    with patch("ai.claude.anthropic.Anthropic"):
        with pytest.raises(ConnectionError, match="MCP server unreachable"):
            ClaudeAdapter(fake_config, mcp_connection=mock_connection)


# --- _format_messages tests (TS-67) ---


def _make_adapter(fake_config) -> ClaudeAdapter:
    with patch("ai.claude.anthropic.Anthropic"):
        return ClaudeAdapter(fake_config)


def test_format_messages_user_text_produces_role_user_with_string_content(fake_config):
    adapter = _make_adapter(fake_config)
    internal = [{"role": "user", "content": "List projects", "tool_call_id": None}]
    result = adapter._format_messages(internal)
    assert result == [{"role": "user", "content": "List projects"}]


def test_format_messages_assistant_text_produces_role_assistant_with_string_content(fake_config):
    adapter = _make_adapter(fake_config)
    internal = [{"role": "assistant", "content": "I found 3 projects.", "tool_call_id": None}]
    result = adapter._format_messages(internal)
    assert result == [{"role": "assistant", "content": "I found 3 projects."}]


def test_format_messages_assistant_tool_calls_produces_tool_use_content_blocks(fake_config):
    proposal = ToolCallProposal(
        tool_call_id="tc-001",
        tool_name="list_projects",
        arguments={"project_key": "PROJ"},
    )
    adapter = _make_adapter(fake_config)
    internal = [{"role": "assistant", "content": None, "tool_calls": [proposal], "tool_call_id": None}]
    result = adapter._format_messages(internal)
    assert result == [
        {
            "role": "assistant",
            "content": [
                {"type": "tool_use", "id": "tc-001", "name": "list_projects", "input": {"project_key": "PROJ"}},
            ],
        }
    ]


def test_format_messages_tool_result_produces_user_message_with_tool_result_block(fake_config):
    adapter = _make_adapter(fake_config)
    internal = [{"role": "tool_result", "content": '{"success": true}', "tool_call_id": "tc-001"}]
    result = adapter._format_messages(internal)
    assert result == [
        {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": "tc-001", "content": '{"success": true}'}],
        }
    ]


# --- system_prompt placement tests (TS-73) ---


def test_send_with_system_prompt_passes_it_as_system_kwarg_to_api(fake_config):
    sdk_response = _make_sdk_response([_make_text_block("ok")])
    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)
        adapter.send(FAKE_MESSAGES, FAKE_TOOLS, system_prompt="You are a Jira assistant")

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert sent_kwargs.get("system") == "You are a Jira assistant"


def test_send_with_system_role_in_messages_does_not_pass_it_in_messages_array(fake_config):
    messages_with_system = [
        {"role": "system", "content": "You are a Jira assistant.", "tool_call_id": None},
        {"role": "user", "content": "List projects", "tool_call_id": None},
    ]
    sdk_response = _make_sdk_response([_make_text_block("ok")])
    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)
        adapter.send(messages_with_system, FAKE_TOOLS, system_prompt="You are a Jira assistant")

    sent_messages = mock_client.messages.create.call_args.kwargs["messages"]
    roles = [m["role"] for m in sent_messages]
    assert "system" not in roles


def test_send_with_system_prompt_none_omits_system_kwarg_from_api_call(fake_config):
    sdk_response = _make_sdk_response([_make_text_block("ok")])
    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_client = mock_anthropic_class.return_value
        mock_client.messages.create.return_value = sdk_response
        adapter = ClaudeAdapter(fake_config)
        adapter.send(FAKE_MESSAGES, FAKE_TOOLS, system_prompt=None)

    sent_kwargs = mock_client.messages.create.call_args.kwargs
    assert "system" not in sent_kwargs or sent_kwargs.get("system") is None


# ---


def test_format_messages_full_tool_turn_sequence_produces_valid_anthropic_messages(fake_config):
    proposal = ToolCallProposal(
        tool_call_id="tc-042",
        tool_name="create_issue",
        arguments={"project_key": "PROJ", "summary": "Fix bug"},
    )
    adapter = _make_adapter(fake_config)
    internal = [
        {"role": "user", "content": "Create a ticket for the login bug", "tool_call_id": None},
        {"role": "assistant", "content": None, "tool_calls": [proposal], "tool_call_id": None},
        {"role": "tool_result", "content": '{"issue_key": "PROJ-201"}', "tool_call_id": "tc-042"},
    ]
    result = adapter._format_messages(internal)
    assert len(result) == 3
    assert result[0] == {"role": "user", "content": "Create a ticket for the login bug"}
    assert result[1] == {
        "role": "assistant",
        "content": [{"type": "tool_use", "id": "tc-042", "name": "create_issue", "input": {"project_key": "PROJ", "summary": "Fix bug"}}],
    }
    assert result[2] == {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": "tc-042", "content": '{"issue_key": "PROJ-201"}'}],
    }


# --- multi-tool bundling tests (TS-83) ---


def test_format_messages_consecutive_tool_results_merged_into_single_user_message(fake_config):
    proposal_1 = ToolCallProposal(tool_call_id="tc-001", tool_name="list_projects", arguments={})
    proposal_2 = ToolCallProposal(tool_call_id="tc-002", tool_name="get_project", arguments={"key": "PROJ"})
    adapter = _make_adapter(fake_config)
    internal = [
        {"role": "user", "content": "List and describe PROJ", "tool_call_id": None},
        {"role": "assistant", "content": None, "tool_calls": [proposal_1, proposal_2], "tool_call_id": None},
        {"role": "tool_result", "content": '{"data": []}', "tool_call_id": "tc-001"},
        {"role": "tool_result", "content": '{"data": {"key": "PROJ"}}', "tool_call_id": "tc-002"},
    ]
    result = adapter._format_messages(internal)
    assert len(result) == 3
    assert result[2] == {
        "role": "user",
        "content": [
            {"type": "tool_result", "tool_use_id": "tc-001", "content": '{"data": []}'},
            {"type": "tool_result", "tool_use_id": "tc-002", "content": '{"data": {"key": "PROJ"}}'},
        ],
    }


def test_format_messages_tool_results_from_separate_turns_are_not_merged(fake_config):
    proposal_1 = ToolCallProposal(tool_call_id="tc-001", tool_name="list_projects", arguments={})
    proposal_2 = ToolCallProposal(tool_call_id="tc-002", tool_name="create_issue", arguments={"summary": "Bug"})
    adapter = _make_adapter(fake_config)
    internal = [
        {"role": "user", "content": "List projects", "tool_call_id": None},
        {"role": "assistant", "content": None, "tool_calls": [proposal_1], "tool_call_id": None},
        {"role": "tool_result", "content": '{"data": []}', "tool_call_id": "tc-001"},
        {"role": "user", "content": "Create a bug issue", "tool_call_id": None},
        {"role": "assistant", "content": None, "tool_calls": [proposal_2], "tool_call_id": None},
        {"role": "tool_result", "content": '{"data": {"key": "PROJ-1"}}', "tool_call_id": "tc-002"},
    ]
    result = adapter._format_messages(internal)
    assert len(result) == 6
    assert result[2] == {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": "tc-001", "content": '{"data": []}'}],
    }
    assert result[5] == {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": "tc-002", "content": '{"data": {"key": "PROJ-1"}}'}],
    }


def test_format_messages_single_tool_result_produces_one_user_message_with_one_block(fake_config):
    proposal = ToolCallProposal(tool_call_id="tc-001", tool_name="list_projects", arguments={})
    adapter = _make_adapter(fake_config)
    internal = [
        {"role": "user", "content": "List projects", "tool_call_id": None},
        {"role": "assistant", "content": None, "tool_calls": [proposal], "tool_call_id": None},
        {"role": "tool_result", "content": '{"data": []}', "tool_call_id": "tc-001"},
    ]
    result = adapter._format_messages(internal)
    assert len(result) == 3
    assert result[2] == {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": "tc-001", "content": '{"data": []}'}],
    }
