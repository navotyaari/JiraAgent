from unittest.mock import MagicMock, patch

from ai.base import AIProvider, AIResponse, ToolCallProposal
from core.state import StateManager
from agents.jira.orchestrator import Orchestrator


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

TEXT_RESPONSE = AIResponse(text="Here are the results.", tool_calls=[])
READ_TOOL_RESPONSE = AIResponse(text=None, tool_calls=[READ_PROPOSAL])
WRITE_TOOL_RESPONSE = AIResponse(text=None, tool_calls=[WRITE_PROPOSAL])
FOLLOW_UP_RESPONSE = AIResponse(text="Done.", tool_calls=[])


def _make_orchestrator(state=None):
    mock_ai = MagicMock(spec=AIProvider)
    mock_registry = MagicMock()
    mock_registry.get_schemas.return_value = []
    actual_state = state if state is not None else MagicMock(spec=StateManager)
    mock_confirm = MagicMock()
    orchestrator = Orchestrator(mock_ai, mock_registry, actual_state, mock_confirm)
    return orchestrator, mock_ai, mock_registry, actual_state, mock_confirm


def test_text_response_is_printed_and_no_tool_dispatch_occurs():
    orchestrator, mock_ai, mock_registry, _, _ = _make_orchestrator()
    mock_ai.send.return_value = TEXT_RESPONSE

    with patch("builtins.print") as mock_print:
        orchestrator.run_turn("Hello")

    mock_print.assert_called()
    mock_registry.dispatch.assert_not_called()


def test_read_tool_call_dispatches_without_confirmation():
    orchestrator, mock_ai, mock_registry, mock_state, mock_confirm = _make_orchestrator()
    mock_ai.send.side_effect = [READ_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_registry.is_write.return_value = False
    mock_registry.dispatch.return_value = {"success": True, "data": []}

    orchestrator.run_turn("List projects")

    mock_confirm.assert_not_called()
    mock_registry.dispatch.assert_called_once()
    mock_state.append_tool_result.assert_called_once()


def test_write_tool_call_approved_dispatches_and_appends_result():
    orchestrator, mock_ai, mock_registry, mock_state, mock_confirm = _make_orchestrator()
    mock_ai.send.side_effect = [WRITE_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_registry.is_write.return_value = True
    mock_confirm.return_value = "approved"
    mock_registry.dispatch.return_value = {"success": True, "data": {"issue_key": "PROJ-1"}}

    orchestrator.run_turn("Create an issue")

    mock_confirm.assert_called_once()
    mock_registry.dispatch.assert_called_once()
    mock_state.append_tool_result.assert_called_once()


def test_write_tool_call_rejected_skips_dispatch_and_appends_rejection():
    orchestrator, mock_ai, mock_registry, mock_state, mock_confirm = _make_orchestrator()
    mock_ai.send.side_effect = [WRITE_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_registry.is_write.return_value = True
    mock_confirm.return_value = "rejected"

    orchestrator.run_turn("Create an issue")

    mock_registry.dispatch.assert_not_called()
    mock_state.append_tool_result.assert_called_once()


def test_tool_result_is_included_in_messages_for_next_ai_call():
    state = StateManager()
    orchestrator, mock_ai, mock_registry, _, _ = _make_orchestrator(state=state)
    mock_ai.send.side_effect = [READ_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_registry.is_write.return_value = False
    mock_registry.dispatch.return_value = {"success": True, "tool_call_id": "tc-001", "data": []}

    orchestrator.run_turn("List projects")

    second_call_messages = mock_ai.send.call_args_list[1].args[0]
    tool_result_entries = [m for m in second_call_messages if m["role"] == "tool_result"]
    assert len(tool_result_entries) == 1
    assert tool_result_entries[0]["tool_call_id"] == "tc-001"
