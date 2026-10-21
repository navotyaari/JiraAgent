import pytest

from core.state import StateManager


def _make_proposal(tool_call_id: str = "tc-001", tool_name: str = "list_projects"):
    from unittest.mock import MagicMock
    proposal = MagicMock()
    proposal.tool_call_id = tool_call_id
    proposal.tool_name = tool_name
    return proposal


def test_append_user_message_adds_entry_with_user_role():
    state = StateManager()
    state.append_user("List all projects")
    history = state.get_history()
    assert len(history) == 1
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "List all projects"


def test_append_assistant_message_adds_entry_with_assistant_role():
    state = StateManager()
    state.append_assistant("I found 3 projects.")
    history = state.get_history()
    assert len(history) == 1
    assert history[0]["role"] == "assistant"
    assert history[0]["content"] == "I found 3 projects."


def test_append_tool_result_adds_entry_with_tool_result_role_and_tool_call_id():
    state = StateManager()
    state.append_tool_result("Success", tool_call_id="tc-001")
    history = state.get_history()
    assert len(history) == 1
    assert history[0]["role"] == "tool_result"
    assert history[0]["content"] == "Success"
    assert history[0]["tool_call_id"] == "tc-001"


def test_get_history_returns_all_messages_in_insertion_order():
    state = StateManager()
    state.append_user("List projects")
    state.append_assistant("Let me check.")
    state.append_tool_result("Done", tool_call_id="tc-001")
    history = state.get_history()
    assert len(history) == 3
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"
    assert history[2]["role"] == "tool_result"


def test_get_history_entries_contain_role_content_and_tool_call_id_fields():
    state = StateManager()
    state.append_user("Hello")
    message = state.get_history()[0]
    assert "role" in message
    assert "content" in message
    assert "tool_call_id" in message
    assert message["tool_call_id"] is None


# --- append_tool_calls tests (TS-63) ---


def test_append_tool_calls_adds_assistant_message_with_proposals():
    state = StateManager()
    proposal = _make_proposal()
    state.append_tool_calls([proposal])
    history = state.get_history()
    assert len(history) == 1
    assert history[0]["role"] == "assistant"
    assert history[0]["content"] is None
    assert history[0]["tool_calls"] == [proposal]


def test_append_tool_calls_message_appears_immediately_before_tool_result():
    state = StateManager()
    proposal = _make_proposal(tool_call_id="tc-007")
    state.append_tool_calls([proposal])
    state.append_tool_result("done", tool_call_id="tc-007")
    history = state.get_history()
    assert len(history) == 2
    assert history[0]["role"] == "assistant"
    assert history[0]["tool_calls"] == [proposal]
    assert history[1]["role"] == "tool_result"
    assert history[1]["tool_call_id"] == "tc-007"


def test_append_tool_calls_raises_value_error_on_empty_list():
    state = StateManager()
    with pytest.raises(ValueError):
        state.append_tool_calls([])
