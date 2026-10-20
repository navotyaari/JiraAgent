from unittest.mock import MagicMock, patch

from tools.jira.write.transition_issue import transition_issue


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}


def _make_transition(transition_id: str, name: str) -> MagicMock:
    transition = MagicMock()
    transition.id = transition_id
    transition.name = name
    return transition


def test_returns_issue_key_and_new_status():
    transitions = [
        _make_transition("11", "To Do"),
        _make_transition("21", "In Progress"),
        _make_transition("31", "Done"),
    ]

    with patch("tools.jira.write.transition_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.transition_issue.JIRA") as mock_jira_class:
            mock_client = mock_jira_class.return_value
            mock_client.transitions.return_value = transitions
            result = transition_issue(CREDENTIALS_PATH, "PROJ-101", "In Progress")

    assert result == {
        "success": True,
        "data": {"issue_key": "PROJ-101", "new_status": "In Progress"},
    }


def test_unavailable_transition_returns_failure_dict():
    transitions = [_make_transition("11", "To Do")]

    with patch("tools.jira.write.transition_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.transition_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.transitions.return_value = transitions
            result = transition_issue(CREDENTIALS_PATH, "PROJ-101", "Done")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)


def test_api_error_returns_failure_dict():
    with patch("tools.jira.write.transition_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.transition_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.transitions.side_effect = Exception("issue not found")
            result = transition_issue(CREDENTIALS_PATH, "PROJ-101", "Done")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]
