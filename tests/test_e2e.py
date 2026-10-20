from unittest.mock import MagicMock, patch

from config.manager import Config
from core.state import StateManager
from agents.jira.confirmation import confirm
from tools.jira.registry import Registry
from ai.claude import ClaudeAdapter
from agents.jira.orchestrator import Orchestrator


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}

FAKE_CONFIG = Config(
    jira_base_url="https://fake.atlassian.net",
    credentials_path=CREDENTIALS_PATH,
    ai_provider="claude",
    ai_model="claude-3-5-sonnet-20241022",
)

SYSTEM_PROMPT = "You are a Jira assistant. Use tools to answer. Never invent data."


def _sdk_tool_response(tool_call_id, tool_name, arguments):
    block = MagicMock()
    block.type = "tool_use"
    block.id = tool_call_id
    block.name = tool_name
    block.input = arguments
    response = MagicMock()
    response.content = [block]
    return response


def _sdk_text_response(text):
    block = MagicMock()
    block.type = "text"
    block.text = text
    response = MagicMock()
    response.content = [block]
    return response


def _jira_issue(key, summary, status="In Progress"):
    issue = MagicMock()
    issue.key = key
    issue.fields.summary = summary
    issue.fields.status.name = status
    issue.fields.assignee = None
    return issue


def test_full_turn_lists_issues_then_creates_one():
    sdk_response_1 = _sdk_tool_response("tc-001", "list_issues", {"project_key": "PROJ"})
    sdk_response_2 = _sdk_tool_response(
        "tc-002", "create_issue", {"project_key": "PROJ", "summary": "New issue"}
    )
    sdk_response_3 = _sdk_text_response("Done. Created PROJ-201.")

    mock_created_issue = MagicMock()
    mock_created_issue.key = "PROJ-201"

    with (
        patch("tools.jira.registry.load_credentials", return_value=FAKE_CREDENTIALS),
        patch("tools.jira.registry.JIRA"),
        patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class,
        patch("tools.jira.read.list_issues.load_credentials", return_value=FAKE_CREDENTIALS),
        patch("tools.jira.read.list_issues.JIRA") as mock_list_jira_class,
        patch("tools.jira.write.create_issue.load_credentials", return_value=FAKE_CREDENTIALS),
        patch("tools.jira.write.create_issue.JIRA") as mock_create_jira_class,
        patch("builtins.input", return_value="y"),
    ):
        mock_sdk_client = mock_anthropic_class.return_value
        mock_sdk_client.messages.create.side_effect = [
            sdk_response_1,
            sdk_response_2,
            sdk_response_3,
        ]

        mock_list_client = mock_list_jira_class.return_value
        mock_list_client.search_issues.return_value = [
            _jira_issue("PROJ-100", "Existing bug"),
            _jira_issue("PROJ-99", "Another task"),
        ]

        mock_create_client = mock_create_jira_class.return_value
        mock_create_client.create_issue.return_value = mock_created_issue

        state = StateManager()
        registry = Registry(CREDENTIALS_PATH)
        adapter = ClaudeAdapter(FAKE_CONFIG, system_prompt=SYSTEM_PROMPT)
        orchestrator = Orchestrator(adapter, registry, state, confirm)

        orchestrator.run_turn("List issues in PROJ and create a new one")

    assert mock_list_client.search_issues.call_count == 1
    assert mock_create_client.create_issue.call_count == 1

    history = state.get_history()
    roles = [msg["role"] for msg in history]
    assert roles == ["user", "tool_result", "tool_result", "assistant"]

    history_text = str(history)
    assert FAKE_CREDENTIALS["api_token"] not in history_text
    assert FAKE_CREDENTIALS["username"] not in history_text
