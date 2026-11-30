from unittest.mock import MagicMock, patch

from tools.jira.read.search_issues import search_issues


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


def test_returns_list_of_matching_issue_refs(credentials_path, fake_credentials):
    issues = [
        _make_issue("PROJ-1", "Fix login bug", "To Do", "Fake Name"),
        _make_issue("PROJ-2", "Login page crashes", "In Progress", None),
    ]

    with patch("tools.jira.read.search_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.search_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = issues
            result = search_issues(credentials_path, "login bug")

    assert result == [
        {"issue_key": "PROJ-1", "summary": "Fix login bug", "status": "To Do", "assignee": "Fake Name"},
        {"issue_key": "PROJ-2", "summary": "Login page crashes", "status": "In Progress", "assignee": None},
    ]


def test_no_matches_returns_empty_list(credentials_path, fake_credentials):
    with patch("tools.jira.read.search_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.search_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = []
            result = search_issues(credentials_path, "nonexistent query")

    assert result == []


def test_scoped_search_includes_project_key_in_query(credentials_path, fake_credentials):
    with patch("tools.jira.read.search_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.search_issues.JIRA") as mock_jira_class:
            mock_client = mock_jira_class.return_value
            mock_client.search_issues.return_value = []
            search_issues(credentials_path, "login bug", project_key="PROJ")

    jql = mock_client.search_issues.call_args.args[0]
    assert "PROJ" in jql


def test_api_error_returns_failure_dict(credentials_path, fake_credentials):
    with patch("tools.jira.read.search_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.search_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.side_effect = Exception("rate limited")
            result = search_issues(credentials_path, "login bug")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert credentials_path not in result["error_message"]


def test_invalid_project_key_returns_failure_dict(credentials_path, fake_credentials):
    result = search_issues(credentials_path, "login bug", project_key='PROJ"')

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert len(result["error_message"]) > 0


def test_valid_project_key_does_not_raise(credentials_path, fake_credentials):
    with patch("tools.jira.read.search_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.search_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = []
            result = search_issues(credentials_path, "login bug", project_key="PROJ")

    assert isinstance(result, list)


def test_query_with_double_quotes_escapes_them_in_jql(credentials_path, fake_credentials):
    with patch("tools.jira.read.search_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.search_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = []
            search_issues(credentials_path, 'find "timeout" issues')

    jql = mock_jira_class.return_value.search_issues.call_args.args[0]
    assert '\\"timeout\\"' in jql
