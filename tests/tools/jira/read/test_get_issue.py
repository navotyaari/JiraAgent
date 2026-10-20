from unittest.mock import MagicMock, patch

from jira import JIRAError

from tools.jira.read.get_issue import get_issue


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}


def _make_issue(key: str, summary: str, status: str, assignee: str | None) -> MagicMock:
    issue = MagicMock()
    issue.key = key
    issue.fields.summary = summary
    issue.fields.status.name = status
    if assignee is None:
        issue.fields.assignee = None
    else:
        issue.fields.assignee.displayName = assignee
    return issue


def test_returns_issue_ref_dict():
    mock_issue = _make_issue("PROJ-101", "Fix login bug", "To Do", "Fake Name")

    with patch("tools.jira.read.get_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.get_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.issue.return_value = mock_issue
            result = get_issue(CREDENTIALS_PATH, "PROJ-101")

    assert result == {
        "issue_key": "PROJ-101",
        "summary": "Fix login bug",
        "status": "To Do",
        "assignee": "Fake Name",
    }


def test_not_found_returns_failure_dict():
    with patch("tools.jira.read.get_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.get_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.issue.side_effect = JIRAError(status_code=404, text="Issue does not exist")
            result = get_issue(CREDENTIALS_PATH, "PROJ-999")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]


def test_generic_api_error_returns_failure_dict():
    with patch("tools.jira.read.get_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.get_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.issue.side_effect = Exception("internal server error")
            result = get_issue(CREDENTIALS_PATH, "PROJ-101")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]
