from unittest.mock import patch

import pytest

from tools.jira.registry import Registry


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CREDENTIALS = {
    "jira_url": "https://fake.atlassian.net",
    "username": "fake@example.com",
    "api_token": "fake-token-123",
}

ALL_TOOL_NAMES = [
    "list_projects",
    "list_issues",
    "get_issue",
    "search_issues",
    "create_issue",
    "update_issue",
    "transition_issue",
    "add_comment",
    "assign_issue",
    "link_issues",
]


def _make_registry() -> Registry:
    with patch("tools.jira.registry.load_credentials", return_value=FAKE_CREDENTIALS):
        with patch("tools.jira.registry.JIRA"):
            return Registry(CREDENTIALS_PATH)


def test_get_schemas_contains_all_ten_tools():
    registry = _make_registry()
    schemas = registry.get_schemas()
    registered_names = [s["name"] for s in schemas]

    for name in ALL_TOOL_NAMES:
        assert name in registered_names


def test_is_write_returns_false_for_read_tool():
    registry = _make_registry()
    assert registry.is_write("list_projects") is False


def test_is_write_returns_true_for_write_tool():
    registry = _make_registry()
    assert registry.is_write("create_issue") is True


def test_dispatch_read_tool_returns_tool_result_with_success():
    tool_call = {
        "tool_call_id": "tc-001",
        "tool_name": "list_projects",
        "arguments": {},
        "is_write": False,
        "status": "approved",
    }
    mock_script_result = [{"project_key": "PROJ", "project_name": "My Project"}]

    registry = _make_registry()
    with patch("tools.jira.registry.list_projects", return_value=mock_script_result) as mock_fn:
        result = registry.dispatch(tool_call)

    mock_fn.assert_called_once()
    assert result["tool_call_id"] == "tc-001"
    assert result["tool_name"] == "list_projects"
    assert result["success"] is True
    assert result["data"] == mock_script_result


def test_dispatch_write_tool_returns_tool_result_with_success():
    tool_call = {
        "tool_call_id": "tc-002",
        "tool_name": "create_issue",
        "arguments": {"project_key": "PROJ", "summary": "Fix login bug"},
        "is_write": True,
        "status": "approved",
    }
    mock_script_result = {
        "success": True,
        "data": {"issue_key": "PROJ-201", "url": "https://fake.atlassian.net/browse/PROJ-201"},
    }

    registry = _make_registry()
    with patch("tools.jira.registry.create_issue", return_value=mock_script_result) as mock_fn:
        result = registry.dispatch(tool_call)

    mock_fn.assert_called_once()
    assert result["tool_call_id"] == "tc-002"
    assert result["tool_name"] == "create_issue"
    assert result["success"] is True
    assert result["data"] == mock_script_result["data"]


def test_dispatch_unknown_tool_returns_failure_tool_result():
    tool_call = {
        "tool_call_id": "tc-003",
        "tool_name": "nonexistent_tool",
        "arguments": {},
        "is_write": False,
        "status": "approved",
    }

    registry = _make_registry()
    result = registry.dispatch(tool_call)

    assert result["tool_call_id"] == "tc-003"
    assert result["tool_name"] == "nonexistent_tool"
    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert "nonexistent_tool" in result["error_message"]
