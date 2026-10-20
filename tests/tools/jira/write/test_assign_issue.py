from unittest.mock import MagicMock, patch

from tools.jira.write.assign_issue import assign_issue


def test_assigns_by_account_id_when_no_user_found(credentials_path, fake_credentials):
    with patch("tools.jira.write.assign_issue.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.write.assign_issue.JIRA") as mock_jira_class:
            mock_client = mock_jira_class.return_value
            mock_client.search_users.return_value = []
            result = assign_issue(credentials_path, "PROJ-101", "user-account-id-123")

    assert result == {
        "success": True,
        "data": {"issue_key": "PROJ-101", "assignee": "user-account-id-123"},
    }


def test_resolves_display_name_to_account_id(credentials_path, fake_credentials):
    mock_user = MagicMock()
    mock_user.accountId = "user-account-id-123"
    mock_user.displayName = "Alice Smith"

    with patch("tools.jira.write.assign_issue.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.write.assign_issue.JIRA") as mock_jira_class:
            mock_client = mock_jira_class.return_value
            mock_client.search_users.return_value = [mock_user]
            result = assign_issue(credentials_path, "PROJ-101", "Alice Smith")

    assert result["success"] is True
    assert result["data"]["issue_key"] == "PROJ-101"
    assert result["data"]["assignee"] == "user-account-id-123"


def test_api_error_returns_failure_dict(credentials_path, fake_credentials):
    with patch("tools.jira.write.assign_issue.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.write.assign_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_users.side_effect = Exception("search failed")
            result = assign_issue(credentials_path, "PROJ-101", "Alice Smith")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert credentials_path not in result["error_message"]
