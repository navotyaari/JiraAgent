import pytest

from config.manager import Config


@pytest.fixture
def credentials_path():
    return "~/.jira-agent/credentials"


@pytest.fixture
def fake_credentials():
    return {
        "jira_url": "https://fake.atlassian.net",
        "username": "fake@example.com",
        "api_token": "fake-token-123",
    }


@pytest.fixture
def fake_config(credentials_path):
    return Config(
        jira_base_url="https://fake.atlassian.net",
        credentials_path=credentials_path,
        ai_provider="claude",
        ai_model="claude-sonnet-4-6",
        default_project_key="PROJ",
    )
