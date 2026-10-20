from unittest.mock import patch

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
