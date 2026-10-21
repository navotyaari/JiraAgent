from unittest.mock import MagicMock, patch

from tools.jira.server import create_server

_READ_TOOLS = {"list_projects", "list_issues", "get_issue", "search_issues"}
_WRITE_TOOLS = {"create_issue", "update_issue", "transition_issue", "add_comment", "assign_issue", "link_issues"}
_ALL_TOOLS = _READ_TOOLS | _WRITE_TOOLS

_EXPECTED_REQUIRED = {
    "list_projects": [],
    "list_issues": ["project_key"],
    "get_issue": ["issue_key"],
    "search_issues": ["query"],
    "create_issue": ["project_key", "summary"],
    "update_issue": ["issue_key", "fields"],
    "transition_issue": ["issue_key", "target_status"],
    "add_comment": ["issue_key", "comment_body"],
    "assign_issue": ["issue_key", "assignee"],
    "link_issues": ["source_issue_key", "target_issue_key", "link_type"],
}


def test_tool_registration(credentials_path):
    server = create_server(credentials_path)
    tools = server._tool_manager.list_tools()
    assert len(tools) == 10
    assert {t.name for t in tools} == _ALL_TOOLS


def test_schema_completeness(credentials_path):
    server = create_server(credentials_path)
    tools = {t.name: t for t in server._tool_manager.list_tools()}

    for name, tool in tools.items():
        assert tool.description, f"{name}: missing description"
        params = tool.parameters
        assert "properties" in params, f"{name}: missing properties in schema"
        assert set(params.get("required", [])) == set(_EXPECTED_REQUIRED[name]), (
            f"{name}: required fields mismatch"
        )


def test_list_issues_handler_returns_issue_ref_shape(credentials_path, fake_credentials):
    server = create_server(credentials_path)
    tool = server._tool_manager.get_tool("list_issues")

    mock_issue = MagicMock()
    mock_issue.key = "PROJ-1"
    mock_issue.fields.summary = "Fix login bug"
    mock_issue.fields.status.name = "To Do"
    mock_issue.fields.assignee.displayName = "Navot Yaari"

    with patch("tools.jira.read.list_issues.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.read.list_issues.JIRA") as mock_jira_class:
            mock_jira_class.return_value.search_issues.return_value = [mock_issue]
            result = tool.fn(project_key="PROJ")

    assert isinstance(result, list)
    assert len(result) == 1
    issue = result[0]
    assert issue["issue_key"] == "PROJ-1"
    assert issue["summary"] == "Fix login bug"
    assert issue["status"] == "To Do"
    assert issue["assignee"] == "Navot Yaari"


def test_create_issue_handler_returns_key_and_url(credentials_path, fake_credentials):
    server = create_server(credentials_path)
    tool = server._tool_manager.get_tool("create_issue")

    mock_issue = MagicMock()
    mock_issue.key = "PROJ-201"

    with patch("tools.jira.write.create_issue.load_credentials", return_value=fake_credentials):
        with patch("tools.jira.write.create_issue.JIRA") as mock_jira_class:
            mock_jira_class.return_value.create_issue.return_value = mock_issue
            result = tool.fn(project_key="PROJ", summary="Fix login bug")

    assert result["data"]["issue_key"] == "PROJ-201"
    assert "url" in result["data"]


def test_is_write_metadata(credentials_path):
    server = create_server(credentials_path)
    tools = {t.name: t for t in server._tool_manager.list_tools()}

    for name in _READ_TOOLS:
        assert tools[name].meta.get("is_write") is False, f"{name}: expected is_write=False"

    for name in _WRITE_TOOLS:
        assert tools[name].meta.get("is_write") is True, f"{name}: expected is_write=True"
