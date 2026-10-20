from unittest.mock import patch

from tools.jira.write.update_issue import update_issue


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}


def test_returns_issue_key_on_success():
    with patch("tools.jira.write.update_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.update_issue.JIRA") as mock_jira_class:
            mock_client = mock_jira_class.return_value
            mock_client.issue.return_value.update.return_value = None
            result = update_issue(CREDENTIALS_PATH, "PROJ-101", {"summary": "New summary"})

    assert result == {"success": True, "data": {"issue_key": "PROJ-101"}}


def test_only_provided_fields_are_sent_to_api():
    with patch("tools.jira.write.update_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.update_issue.JIRA") as mock_jira_class:
            mock_client = mock_jira_class.return_value
            mock_client.issue.return_value.update.return_value = None
            update_issue(CREDENTIALS_PATH, "PROJ-101", {"summary": "New summary"})

    mock_client.issue.return_value.update.assert_called_once_with(fields={"summary": "New summary"})


def test_api_error_returns_failure_dict():
    with patch("tools.jira.write.update_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.update_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.issue.return_value.update.side_effect = Exception("field not found")
            result = update_issue(CREDENTIALS_PATH, "PROJ-101", {"summary": "New summary"})

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]
