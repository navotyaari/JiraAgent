from unittest.mock import patch

from tools.jira.write.link_issues import link_issues


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}


def test_returns_both_keys_and_link_type():
    with patch("tools.jira.write.link_issues.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.link_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.create_issue_link.return_value = None
            result = link_issues(CREDENTIALS_PATH, "PROJ-101", "PROJ-102", "blocks")

    assert result == {
        "success": True,
        "data": {
            "source_issue_key": "PROJ-101",
            "target_issue_key": "PROJ-102",
            "link_type": "blocks",
        },
    }


def test_api_error_returns_failure_dict():
    with patch("tools.jira.write.link_issues.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.write.link_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.create_issue_link.side_effect = Exception("invalid link type")
            result = link_issues(CREDENTIALS_PATH, "PROJ-101", "PROJ-102", "blocks")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert CREDENTIALS_PATH not in result["error_message"]
