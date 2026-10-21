from unittest.mock import patch, MagicMock

from ai.base import ToolCallProposal
from agents.jira.confirmation import confirm, format_proposal


FAKE_CREATE_ISSUE = ToolCallProposal(
    tool_call_id="tc-001",
    tool_name="create_issue",
    arguments={"project_key": "PROJ", "summary": "Fix bug"},
)

FAKE_TRANSITION_ISSUE = ToolCallProposal(
    tool_call_id="tc-002",
    tool_name="transition_issue",
    arguments={"issue_key": "PROJ-101", "target_status": "Done"},
)


def test_confirm_returns_approved_when_user_inputs_y():
    with patch("builtins.input", return_value="y"):
        result = confirm(FAKE_CREATE_ISSUE)
    assert result == "approved"


def test_confirm_returns_rejected_when_user_inputs_n():
    with patch("builtins.input", return_value="n"):
        result = confirm(FAKE_CREATE_ISSUE)
    assert result == "rejected"


def test_format_create_issue_contains_action_summary_and_project_key():
    description = format_proposal(FAKE_CREATE_ISSUE)
    lower = description.lower()
    assert "create" in lower
    assert "fix bug" in lower
    assert "proj" in lower


def test_format_transition_issue_contains_action_issue_key_and_target_status():
    description = format_proposal(FAKE_TRANSITION_ISSUE)
    lower = description.lower()
    assert "transition" in lower
    assert "proj-101" in lower
    assert "done" in lower


# --- multi-tool partial rejection tests (TS-91) ---

FAKE_ASSIGN_ISSUE = ToolCallProposal(
    tool_call_id="tc-003",
    tool_name="assign_issue",
    arguments={"issue_key": "PROJ-102", "assignee": "alice"},
)


def test_handle_write_proposals_both_approved_executes_both_and_returns_two_results():
    from agents.jira.confirmation import handle_write_proposals
    dispatch_tool = MagicMock(side_effect=[
        {"success": True, "issue_key": "PROJ-1"},
        {"success": True, "issue_key": "PROJ-2"},
    ])
    with patch("builtins.input", side_effect=["y", "y"]):
        results = handle_write_proposals([FAKE_CREATE_ISSUE, FAKE_TRANSITION_ISSUE], dispatch_tool)

    assert len(results) == 2
    assert dispatch_tool.call_count == 2
    assert results[0] == {"success": True, "issue_key": "PROJ-1"}
    assert results[1] == {"success": True, "issue_key": "PROJ-2"}


def test_handle_write_proposals_partial_rejection_executes_approved_and_returns_rejection_for_rejected():
    from agents.jira.confirmation import handle_write_proposals
    dispatch_tool = MagicMock(return_value={"success": True, "issue_key": "PROJ-1"})
    with patch("builtins.input", side_effect=["y", "n"]):
        results = handle_write_proposals([FAKE_CREATE_ISSUE, FAKE_TRANSITION_ISSUE], dispatch_tool)

    assert len(results) == 2
    assert dispatch_tool.call_count == 1
    assert results[0] == {"success": True, "issue_key": "PROJ-1"}
    assert results[1]["success"] is True
    assert results[1].get("rejected") is True


def test_handle_write_proposals_both_rejected_executes_neither_and_returns_two_rejection_results():
    from agents.jira.confirmation import handle_write_proposals
    dispatch_tool = MagicMock()
    with patch("builtins.input", side_effect=["n", "n"]):
        results = handle_write_proposals([FAKE_CREATE_ISSUE, FAKE_TRANSITION_ISSUE], dispatch_tool)

    assert len(results) == 2
    dispatch_tool.assert_not_called()
    assert results[0].get("rejected") is True
    assert results[1].get("rejected") is True


def test_handle_write_proposals_rejection_result_is_not_an_error():
    from agents.jira.confirmation import handle_write_proposals
    dispatch_tool = MagicMock()
    with patch("builtins.input", return_value="n"):
        results = handle_write_proposals([FAKE_ASSIGN_ISSUE], dispatch_tool)

    assert len(results) == 1
    result = results[0]
    assert result["success"] is True
    assert result.get("rejected") is True
    assert "error_message" not in result
