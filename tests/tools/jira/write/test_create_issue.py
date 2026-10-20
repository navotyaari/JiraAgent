from unittest.mock import MagicMock, patch

from tools.jira.write.create_issue import create_issue


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}


def test_returns_issue_key_and_url():
    mock_issue = MagicMock()
    mock_issue.key = "PROJ-201"

    with patch("tools.jira.write.create_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.create_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.create_issue.return_value = mock_issue
            result = create_issue(CREDENTIALS_PATH, project_key="PROJ", summary="Fix login bug")

    assert result == {
        "success": True,
        "data": {
            "issue_key": "PROJ-201",
            "url": "https://fake.atlassian.net/browse/PROJ-201",
        },
    }


def test_api_error_returns_failure_dict():
    with patch("tools.jira.write.create_issue.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.create_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.create_issue.side_effect = Exception("permission denied")
            result = create_issue(CREDENTIALS_PATH, project_key="PROJ", summary="Fix login bug")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]
