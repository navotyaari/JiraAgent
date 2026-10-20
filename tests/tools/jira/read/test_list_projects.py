from unittest.mock import MagicMock, patch

from tools.jira.read.list_projects import list_projects


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}


def _make_project(key: str, name: str) -> MagicMock:
    project = MagicMock()
    project.key = key
    project.name = name
    return project


def test_returns_list_of_project_dicts():
    projects = [_make_project("PROJ", "My Project"), _make_project("OPS", "Operations")]

    with patch("tools.jira.read.list_projects.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.list_projects.JIRA") as mock_jira_class:
            mock_jira_class.return_value.projects.return_value = projects
            result = list_projects(CREDENTIALS_PATH)

    assert result == [
        {"project_key": "PROJ", "project_name": "My Project"},
        {"project_key": "OPS", "project_name": "Operations"},
    ]


def test_api_error_returns_failure_dict():
    with patch("tools.jira.read.list_projects.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.read.list_projects.JIRA") as mock_jira_class:
            mock_jira_class.return_value.projects.side_effect = Exception("connection refused")
            result = list_projects(CREDENTIALS_PATH)

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert len(result["error_message"]) > 0
    assert CREDENTIALS_PATH not in result["error_message"]
