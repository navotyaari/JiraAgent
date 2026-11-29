import pytest
from unittest.mock import MagicMock, call

from ai.base import AIResponse, ToolCallProposal
from core.state import StateManager
from core.agent_loop import AgentLoop


READ_PROPOSAL = ToolCallProposal(
    tool_call_id="tc-001",
    tool_name="list_projects",
    arguments={},
)

WRITE_PROPOSAL = ToolCallProposal(
    tool_call_id="tc-002",
    tool_name="create_issue",
    arguments={"project_key": "PROJ", "summary": "Fix bug"},
)


def _make_loop(ai_provider=None):
    return AgentLoop(ai_provider or MagicMock())


def _make_state():
    mock = MagicMock(spec=StateManager)
    mock.get_history.return_value = []
    return mock


def _make_dispatch(result=None):
    dispatch = MagicMock()
    dispatch.return_value = result or {"success": True, "data": {}}
    return dispatch


def test_text_only_response_is_returned_and_dispatch_not_called():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text="Found 3 projects.", tool_calls=[])
    mock_state = _make_state()

    loop = _make_loop(mock_ai)
    result = loop.run(mock_state, [], "list projects", "You are a Jira assistant.", _make_dispatch())

    assert result == "Found 3 projects."
    mock_state.append_tool_calls.assert_not_called()


def test_tool_call_response_appends_tool_calls_dispatches_and_loops_back():
    mock_ai = MagicMock()
    mock_ai.send.side_effect = [
        AIResponse(text=None, tool_calls=[READ_PROPOSAL]),
        AIResponse(text="Here are the projects.", tool_calls=[]),
    ]
    mock_state = _make_state()
    dispatch_tool = _make_dispatch({"success": True, "data": [{"key": "PROJ"}]})

    loop = _make_loop(mock_ai)
    result = loop.run(mock_state, [], "list projects", "You are a Jira assistant.", dispatch_tool)

    mock_state.append_tool_calls.assert_called_once_with([READ_PROPOSAL])
    dispatch_tool.assert_called_once_with(READ_PROPOSAL)
    assert mock_ai.send.call_count == 2
    assert result == "Here are the projects."


def test_mixed_response_renders_text_and_dispatches_tool_calls():
    mock_ai = MagicMock()
    mock_ai.send.side_effect = [
        AIResponse(text="I'll look that up.", tool_calls=[READ_PROPOSAL]),
        AIResponse(text="Here are the results.", tool_calls=[]),
    ]
    mock_state = _make_state()
    dispatch_tool = _make_dispatch()

    loop = _make_loop(mock_ai)
    result = loop.run(mock_state, [], "list projects", "You are a Jira assistant.", dispatch_tool)

    mock_state.append_assistant.assert_any_call("I'll look that up.")
    dispatch_tool.assert_called_once_with(READ_PROPOSAL)
    assert result == "Here are the results."


def test_loop_exits_and_returns_text_after_tool_calls_resolve():
    mock_ai = MagicMock()
    mock_ai.send.side_effect = [
        AIResponse(text=None, tool_calls=[READ_PROPOSAL]),
        AIResponse(text="Done.", tool_calls=[]),
    ]
    mock_state = _make_state()

    loop = _make_loop(mock_ai)
    result = loop.run(mock_state, [], "list projects", "You are a Jira assistant.", _make_dispatch())

    assert result == "Done."
    assert mock_ai.send.call_count == 2


def test_two_tool_calls_in_one_response_are_each_dispatched_independently():
    mock_ai = MagicMock()
    mock_ai.send.side_effect = [
        AIResponse(text=None, tool_calls=[READ_PROPOSAL, WRITE_PROPOSAL]),
        AIResponse(text="Both done.", tool_calls=[]),
    ]
    mock_state = _make_state()
    dispatch_tool = _make_dispatch()

    loop = _make_loop(mock_ai)
    result = loop.run(mock_state, [], "do two things", "You are a Jira assistant.", dispatch_tool)

    assert dispatch_tool.call_count == 2
    dispatch_tool.assert_any_call(READ_PROPOSAL)
    dispatch_tool.assert_any_call(WRITE_PROPOSAL)
    assert result == "Both done."


def test_loop_raises_when_max_iterations_exceeded():
    mock_ai = MagicMock()
    mock_ai.send.return_value = AIResponse(text=None, tool_calls=[READ_PROPOSAL])
    mock_state = _make_state()

    loop = AgentLoop(mock_ai, max_iterations=3)
    with pytest.raises(RuntimeError):
        loop.run(mock_state, [], "list projects", "You are a Jira assistant.", _make_dispatch())


def test_loop_completes_before_reaching_max_iterations():
    mock_ai = MagicMock()
    mock_ai.send.side_effect = [
        AIResponse(text=None, tool_calls=[READ_PROPOSAL]),
        AIResponse(text="Done.", tool_calls=[]),
    ]
    mock_state = _make_state()

    loop = AgentLoop(mock_ai, max_iterations=3)
    result = loop.run(mock_state, [], "list projects", "You are a Jira assistant.", _make_dispatch())

    assert result == "Done."
