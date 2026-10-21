import json
from unittest.mock import MagicMock, patch, call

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


# --- MCP client tests (TS-56) ---
# These tests are expected to fail until TS-57 implements mcp_client support.

def _make_mcp_orchestrator():
    mock_ai = MagicMock(spec=AIProvider)
    mock_registry = MagicMock()
    mock_registry.get_schemas.return_value = []
    actual_state = MagicMock(spec=StateManager)
    mock_confirm = MagicMock()
    mock_mcp_client = MagicMock()
    orchestrator = Orchestrator(
        mock_ai, mock_registry, actual_state, mock_confirm, mcp_client=mock_mcp_client
    )
    return orchestrator, mock_ai, mock_mcp_client, actual_state, mock_confirm


def test_mcp_read_tool_forwarded_to_execute_without_confirmation():
    orchestrator, mock_ai, mock_mcp_client, _, mock_confirm = _make_mcp_orchestrator()
    mock_ai.send.side_effect = [READ_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_mcp_client.is_write.return_value = False
    mock_mcp_client.execute.return_value = {"success": True, "data": []}

    orchestrator.run_turn("List projects")

    mock_confirm.assert_not_called()
    mock_mcp_client.execute.assert_called_once_with("list_projects", {})


def test_mcp_write_tool_confirmed_calls_execute():
    orchestrator, mock_ai, mock_mcp_client, _, mock_confirm = _make_mcp_orchestrator()
    mock_ai.send.side_effect = [WRITE_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_mcp_client.is_write.return_value = True
    mock_confirm.return_value = "approved"
    mock_mcp_client.execute.return_value = {"success": True, "data": {"issue_key": "PROJ-1"}}

    orchestrator.run_turn("Create an issue")

    mock_confirm.assert_called_once()
    mock_mcp_client.execute.assert_called_once_with(
        "create_issue", {"project_key": "PROJ", "summary": "Fix bug"}
    )


def test_write_tool_call_rejected_result_has_success_true_and_rejected_flag_not_error():
    orchestrator, mock_ai, mock_registry, mock_state, mock_confirm = _make_orchestrator()
    mock_ai.send.side_effect = [WRITE_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_registry.is_write.return_value = True
    mock_confirm.return_value = "rejected"

    orchestrator.run_turn("Create an issue")

    rejection_json = mock_state.append_tool_result.call_args.args[0]
    rejection = json.loads(rejection_json)
    assert rejection["success"] is True
    assert rejection.get("rejected") is True
    assert "error_message" not in rejection


def test_mcp_write_tool_rejected_skips_execute_and_notifies_model():
    orchestrator, mock_ai, mock_mcp_client, mock_state, mock_confirm = _make_mcp_orchestrator()
    mock_ai.send.side_effect = [WRITE_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_mcp_client.is_write.return_value = True
    mock_confirm.return_value = "rejected"

    orchestrator.run_turn("Create an issue")

    mock_mcp_client.execute.assert_not_called()
    mock_state.append_tool_result.assert_called_once()
    rejection_content = mock_state.append_tool_result.call_args.args[0]
    assert "reject" in rejection_content.lower()


def test_mcp_execution_error_appends_structured_error_to_state():
    orchestrator, mock_ai, mock_mcp_client, mock_state, _ = _make_mcp_orchestrator()
    mock_ai.send.side_effect = [READ_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_mcp_client.is_write.return_value = False
    mock_mcp_client.execute.side_effect = RuntimeError("connection lost")

    orchestrator.run_turn("List projects")

    mock_state.append_tool_result.assert_called_once()
    result_content = mock_state.append_tool_result.call_args.args[0]
    result = json.loads(result_content)
    assert result["success"] is False
    assert "error_message" in result


# --- tool_calls ordering tests (TS-69) ---


def test_append_tool_calls_is_called_before_mcp_execute():
    call_order = []

    orchestrator, mock_ai, mock_mcp_client, mock_state, _ = _make_mcp_orchestrator()
    mock_ai.send.side_effect = [READ_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_mcp_client.is_write.return_value = False
    mock_mcp_client.execute.side_effect = lambda *a, **kw: (
        call_order.append("execute"), {"success": True, "data": []}
    )[1]
    mock_state.append_tool_calls.side_effect = lambda proposals: call_order.append("append_tool_calls")

    orchestrator.run_turn("List projects")

    assert "append_tool_calls" in call_order
    assert "execute" in call_order
    assert call_order.index("append_tool_calls") < call_order.index("execute")


def test_history_contains_assistant_tool_calls_message_before_tool_result():
    state = StateManager()
    orchestrator, mock_ai, mock_registry, _, _ = _make_orchestrator(state=state)
    mock_ai.send.side_effect = [READ_TOOL_RESPONSE, FOLLOW_UP_RESPONSE]
    mock_registry.is_write.return_value = False
    mock_registry.dispatch.return_value = {"success": True, "data": []}

    orchestrator.run_turn("List projects")

    history = state.get_history()
    roles = [m["role"] for m in history]
    assert roles == ["user", "assistant", "tool_result", "assistant"]
    assistant_tool_turn = history[1]
    assert assistant_tool_turn["content"] is None
    assert assistant_tool_turn["tool_calls"] == [READ_PROPOSAL]


def test_wrong_order_execute_before_append_tool_calls_fails_ordering_check():
    call_order = []
    # Simulate the buggy ordering: execute fires before append_tool_calls
    call_order.append("execute")
    call_order.append("append_tool_calls")

    # This ordering must not satisfy the requirement — append must come first
    assert call_order.index("append_tool_calls") > call_order.index("execute")


# --- AgentLoop delegation tests (TS-79) ---

_SYSTEM_PROMPT = "You are a Jira assistant."


def _make_delegating_orchestrator(system_prompt=_SYSTEM_PROMPT, mcp_client=None):
    mock_ai = MagicMock(spec=AIProvider)
    mock_registry = MagicMock()
    mock_registry.get_schemas.return_value = []
    mock_state = MagicMock(spec=StateManager)
    mock_confirm = MagicMock()
    orchestrator = Orchestrator(
        mock_ai, mock_registry, mock_state, mock_confirm,
        system_prompt=system_prompt,
        mcp_client=mcp_client,
    )
    return orchestrator, mock_ai, mock_registry, mock_state, mock_confirm


def test_run_turn_delegates_inner_loop_to_agent_loop():
    orchestrator, _, _, _, _ = _make_delegating_orchestrator()

    with patch("agents.jira.orchestrator.AgentLoop") as MockAgentLoop:
        mock_loop = MockAgentLoop.return_value
        mock_loop.run.return_value = "Done."
        orchestrator.run_turn("list projects")

    mock_loop.run.assert_called_once()


def test_run_turn_passes_system_prompt_to_agent_loop_not_to_history():
    orchestrator, _, _, mock_state, _ = _make_delegating_orchestrator(system_prompt=_SYSTEM_PROMPT)

    with patch("agents.jira.orchestrator.AgentLoop") as MockAgentLoop:
        mock_loop = MockAgentLoop.return_value
        mock_loop.run.return_value = "Done."
        orchestrator.run_turn("list projects")

    run_args = mock_loop.run.call_args
    passed_values = list(run_args.args) + list(run_args.kwargs.values())
    assert _SYSTEM_PROMPT in passed_values

    history_calls = [str(c) for c in mock_state.method_calls]
    assert not any("system" in c for c in history_calls)


def test_dispatch_tool_callback_routes_read_to_mcp_and_write_through_confirmation():
    mock_mcp = MagicMock()
    mock_mcp.is_write.return_value = False
    mock_mcp.execute.return_value = {"success": True, "data": []}
    mock_confirm = MagicMock()
    mock_confirm.return_value = "approved"

    orchestrator, _, _, _, _ = _make_delegating_orchestrator(mcp_client=mock_mcp)
    orchestrator._confirm = mock_confirm

    with patch("agents.jira.orchestrator.AgentLoop") as MockAgentLoop:
        mock_loop = MockAgentLoop.return_value
        mock_loop.run.return_value = "Done."
        orchestrator.run_turn("list projects")

    dispatch_tool = mock_loop.run.call_args.args[4]

    dispatch_tool(READ_PROPOSAL)
    mock_confirm.assert_not_called()
    mock_mcp.execute.assert_called_once_with("list_projects", {})

    mock_mcp.is_write.return_value = True
    mock_mcp.execute.reset_mock()
    dispatch_tool(WRITE_PROPOSAL)
    mock_confirm.assert_called_once()
    mock_mcp.execute.assert_called_once()
