from unittest.mock import MagicMock, patch

import pytest

from tools.jira.registry import Registry, ToolEntry, _TOOLS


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


def _make_registry(fake_credentials: dict, credentials_path: str) -> Registry:
    return Registry(credentials_path)


def test_registry_init_requires_no_live_connection(credentials_path):
    registry = Registry(credentials_path)
    assert registry._credentials_path == credentials_path


def test_get_schemas_contains_all_ten_tools(credentials_path, fake_credentials):
    registry = _make_registry(fake_credentials, credentials_path)
    schemas = registry.get_schemas()
    registered_names = [s["name"] for s in schemas]

    for name in ALL_TOOL_NAMES:
        assert name in registered_names


def test_is_write_returns_false_for_read_tool(credentials_path, fake_credentials):
    registry = _make_registry(fake_credentials, credentials_path)
    assert registry.is_write("list_projects") is False


def test_is_write_returns_true_for_write_tool(credentials_path, fake_credentials):
    registry = _make_registry(fake_credentials, credentials_path)
    assert registry.is_write("create_issue") is True


def test_dispatch_read_tool_returns_tool_result_with_success(credentials_path, fake_credentials):
    tool_call = {
        "tool_call_id": "tc-001",
        "tool_name": "list_projects",
        "arguments": {},
        "is_write": False,
        "status": "approved",
    }
    mock_script_result = [{"project_key": "PROJ", "project_name": "My Project"}]
    mock_fn = MagicMock(return_value=mock_script_result)
    patched_entry = ToolEntry(fn=mock_fn, is_write=False, schema=_TOOLS["list_projects"].schema)

    registry = _make_registry(fake_credentials, credentials_path)
    with patch.dict("tools.jira.registry._TOOLS", {"list_projects": patched_entry}):
        result = registry.dispatch(tool_call)

    mock_fn.assert_called_once()
    assert result["tool_call_id"] == "tc-001"
    assert result["tool_name"] == "list_projects"
    assert result["success"] is True
    assert result["data"] == mock_script_result


def test_dispatch_write_tool_returns_tool_result_with_success(credentials_path, fake_credentials):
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
    mock_fn = MagicMock(return_value=mock_script_result)
    patched_entry = ToolEntry(fn=mock_fn, is_write=True, schema=_TOOLS["create_issue"].schema)

    registry = _make_registry(fake_credentials, credentials_path)
    with patch.dict("tools.jira.registry._TOOLS", {"create_issue": patched_entry}):
        result = registry.dispatch(tool_call)

    mock_fn.assert_called_once()
    assert result["tool_call_id"] == "tc-002"
    assert result["tool_name"] == "create_issue"
    assert result["success"] is True
    assert result["data"] == mock_script_result["data"]


def test_dispatch_unknown_tool_returns_failure_tool_result(credentials_path, fake_credentials):
    tool_call = {
        "tool_call_id": "tc-003",
        "tool_name": "nonexistent_tool",
        "arguments": {},
        "is_write": False,
        "status": "approved",
    }

    registry = _make_registry(fake_credentials, credentials_path)
    result = registry.dispatch(tool_call)

    assert result["tool_call_id"] == "tc-003"
    assert result["tool_name"] == "nonexistent_tool"
    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert "nonexistent_tool" in result["error_message"]
