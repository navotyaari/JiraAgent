import json
import pytest
from unittest.mock import MagicMock

from ai.base import AIResponse, ToolCallProposal
from agents.design.steps.base import Step


SYSTEM_PROMPT = "You are a design agent. Write structured MD documents."
OUTPUT_PATH = "/tmp/output.md"


def _make_registry(dispatch_result=None):
    registry = MagicMock()
    registry.get_schemas.return_value = []
    registry.dispatch.return_value = dispatch_result or {"success": True, "data": {"path": OUTPUT_PATH}}
    return registry


def _make_step(ai_provider=None, tool_registry=None):
    return Step(
        name="test_step",
        system_prompt=SYSTEM_PROMPT,
        output_path=OUTPUT_PATH,
        ai_provider=ai_provider or MagicMock(),
        tool_registry=tool_registry or _make_registry(),
    )


def test_step_starts_incomplete():
    assert _make_step().is_complete() is False


def test_text_response_is_returned_and_step_stays_incomplete():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="Here is the draft.", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)

    result = step.run_turn("Write a document about authentication")

    assert result == "Here is the draft."
    assert step.is_complete() is False


def test_create_file_tool_call_marks_step_complete():
    proposal = ToolCallProposal(
        tool_call_id="tc-001",
        tool_name="create_file",
        arguments={"path": OUTPUT_PATH, "content": "# Draft\n\nContent."},
    )
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text=None, tool_calls=[proposal])

    step = _make_step(ai_provider=mock_ai, tool_registry=_make_registry())
    step.run_turn("Write a document about authentication")

    assert step.is_complete() is True


def test_run_turn_after_complete_raises():
    proposal = ToolCallProposal(
        tool_call_id="tc-001",
        tool_name="create_file",
        arguments={"path": OUTPUT_PATH, "content": "# Done"},
    )
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text=None, tool_calls=[proposal])

    step = _make_step(ai_provider=mock_ai, tool_registry=_make_registry())
    step.run_turn("Write a document")
    assert step.is_complete() is True

    with pytest.raises(RuntimeError):
        step.run_turn("another turn")


def test_system_prompt_is_included_in_messages_sent_to_ai():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="response", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)

    step.run_turn("create a document")

    messages_sent = mock_ai.send.call_args.args[0]
    all_content = " ".join(msg.get("content", "") for msg in messages_sent)
    assert SYSTEM_PROMPT in all_content


def test_prompt_loaded_from_file(tmp_path):
    prompt_file = tmp_path / "system_prompt.txt"
    prompt_file.write_text("You are a test assistant.")

    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="response", tool_calls=[])
    step = Step(
        name="test_step",
        prompt_file=str(prompt_file),
        output_path=OUTPUT_PATH,
        ai_provider=mock_ai,
        tool_registry=_make_registry(),
    )

    step.run_turn("create a document")

    messages_sent = mock_ai.send.call_args.args[0]
    all_content = " ".join(msg.get("content", "") for msg in messages_sent)
    assert "You are a test assistant." in all_content


def test_missing_prompt_file_raises_at_init():
    with pytest.raises(FileNotFoundError):
        Step(
            name="test_step",
            prompt_file="/nonexistent/path/system_prompt.txt",
            output_path=OUTPUT_PATH,
            ai_provider=MagicMock(),
            tool_registry=_make_registry(),
        )


# --- Files MCP client tests (TS-58) ---
# These tests are expected to fail until TS-59 implements mcp_client support in Step.

def _make_mcp_step(ai_provider=None, mcp_client=None):
    return Step(
        name="test_step",
        system_prompt=SYSTEM_PROMPT,
        output_path=OUTPUT_PATH,
        ai_provider=ai_provider or MagicMock(),
        tool_registry=_make_registry(),
        mcp_client=mcp_client or MagicMock(),
    )


def test_mcp_create_file_forwarded_to_execute():
    proposal = ToolCallProposal(
        tool_call_id="tc-001",
        tool_name="create_file",
        arguments={"path": OUTPUT_PATH, "content": "# Draft"},
    )
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text=None, tool_calls=[proposal])
    mock_mcp_client = MagicMock()
    mock_mcp_client.execute.return_value = {"success": True, "data": {"path": OUTPUT_PATH}}

    step = _make_mcp_step(ai_provider=mock_ai, mcp_client=mock_mcp_client)
    step.run_turn("Write a document")

    mock_mcp_client.execute.assert_called_once_with(
        "create_file", {"path": OUTPUT_PATH, "content": "# Draft"}
    )
    assert step.is_complete() is True


def test_mcp_edit_file_forwarded_to_execute():
    proposal = ToolCallProposal(
        tool_call_id="tc-002",
        tool_name="edit_file",
        arguments={"path": OUTPUT_PATH, "old_string": "old", "new_string": "new"},
    )
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text=None, tool_calls=[proposal])
    mock_mcp_client = MagicMock()
    mock_mcp_client.execute.return_value = {"success": True, "data": {"path": OUTPUT_PATH}}

    step = _make_mcp_step(ai_provider=mock_ai, mcp_client=mock_mcp_client)
    step.run_turn("Edit the document")

    mock_mcp_client.execute.assert_called_once_with(
        "edit_file", {"path": OUTPUT_PATH, "old_string": "old", "new_string": "new"}
    )
    assert step.is_complete() is False


# --- system_prompt placement tests (TS-75) ---


def test_run_turn_passes_system_prompt_as_kwarg_to_send():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="response", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)

    step.run_turn("hello")

    assert mock_ai.send.call_args.kwargs.get("system_prompt") == SYSTEM_PROMPT


def test_run_turn_does_not_include_system_role_in_messages_passed_to_send():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="response", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)

    step.run_turn("hello")

    messages_sent = mock_ai.send.call_args.args[0]
    roles = [m["role"] for m in messages_sent]
    assert "system" not in roles


def test_state_history_contains_no_system_role_message_after_full_turn():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="response", tool_calls=[])
    step = _make_step(ai_provider=mock_ai)

    step.run_turn("hello")

    roles = [m["role"] for m in step._state.get_history()]
    assert "system" not in roles


# ---


def test_mcp_execution_error_appends_structured_error_to_state():
    proposal = ToolCallProposal(
        tool_call_id="tc-003",
        tool_name="create_file",
        arguments={"path": OUTPUT_PATH, "content": "# Draft"},
    )
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text=None, tool_calls=[proposal])
    mock_mcp_client = MagicMock()
    mock_mcp_client.execute.side_effect = RuntimeError("disk full")

    step = _make_mcp_step(ai_provider=mock_ai, mcp_client=mock_mcp_client)
    step.run_turn("Write a document")

    assert step.is_complete() is False
    tool_results = [m for m in step._state.get_history() if m["role"] == "tool_result"]
    assert len(tool_results) == 1
    result = json.loads(tool_results[0]["content"])
    assert result["success"] is False
    assert "error_message" in result
