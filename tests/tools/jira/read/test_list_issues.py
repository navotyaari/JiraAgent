from unittest.mock import MagicMock, patch

from tools.jira.read.list_issues import list_issues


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


def test_returns_list_of_issue_ref_dicts():
    issues = [
        _make_issue("PROJ-1", "Fix login bug", "To Do", "Fake Name"),
        _make_issue("PROJ-2", "Update API docs", "In Progress", "Alice"),
        _make_issue("PROJ-3", "Add rate limiting", "In Progress", None),
    ]

    with patch("tools.jira.read.list_issues.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.list_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = issues
            result = list_issues(CREDENTIALS_PATH, "PROJ")

    assert result == [
        {"issue_key": "PROJ-1", "summary": "Fix login bug", "status": "To Do", "assignee": "Fake Name"},
        {"issue_key": "PROJ-2", "summary": "Update API docs", "status": "In Progress", "assignee": "Alice"},
        {"issue_key": "PROJ-3", "summary": "Add rate limiting", "status": "In Progress", "assignee": None},
    ]


def test_done_issues_are_excluded():
    issues = [
        _make_issue("PROJ-1", "Fix login bug", "To Do", "Fake Name"),
        _make_issue("PROJ-2", "Old closed task", "Done", "Alice"),
        _make_issue("PROJ-3", "Another closed task", "Closed", None),
    ]

    with patch("tools.jira.read.list_issues.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.list_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = issues
            result = list_issues(CREDENTIALS_PATH, "PROJ")

    assert len(result) == 1
    assert result[0]["issue_key"] == "PROJ-1"


def test_api_error_returns_failure_dict():
    with patch("tools.jira.read.list_issues.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.list_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.side_effect = Exception("timeout")
            result = list_issues(CREDENTIALS_PATH, "PROJ")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]
