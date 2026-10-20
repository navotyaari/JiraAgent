from agent.state import StateManager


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
