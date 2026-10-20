from unittest.mock import MagicMock, patch

from tools.jira.write.add_comment import add_comment


def test_returns_issue_key_and_comment_id(credentials_path, fake_credentials):
    mock_comment = MagicMock()
    mock_comment.id = "10001"

    with patch("tools.jira.write.add_comment.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.write.add_comment.JIRA") as mock_jira_class:
            mock_jira_class.return_value.add_comment.return_value = mock_comment
            result = add_comment(credentials_path, "PROJ-101", "This is a comment")

    assert result == {
        "success": True,
        "data": {"issue_key": "PROJ-101", "comment_id": "10001"},
    }


def test_api_error_returns_failure_dict(credentials_path, fake_credentials):
    with patch("tools.jira.write.add_comment.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.write.add_comment.JIRA") as mock_jira_class:
            mock_jira_class.return_value.add_comment.side_effect = Exception("issue not found")
            result = add_comment(credentials_path, "PROJ-101", "This is a comment")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert credentials_path not in result["error_message"]
