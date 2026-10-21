from tools.files.server import create_server

_ALL_TOOLS = {"create_file", "edit_file"}


def test_tool_registration():
    server = create_server()
    tools = server._tool_manager.list_tools()
    assert len(tools) == 2
    assert {t.name for t in tools} == _ALL_TOOLS


def test_create_file_schema():
    server = create_server()
    tool = server._tool_manager.get_tool("create_file")
    params = tool.parameters
    assert "path" in params["properties"]
    assert "content" in params["properties"]
    assert set(params.get("required", [])) == {"path", "content"}


def test_edit_file_schema():
    server = create_server()
    tool = server._tool_manager.get_tool("edit_file")
    params = tool.parameters
    assert "path" in params["properties"]
    assert "old_string" in params["properties"]
    assert "new_string" in params["properties"]
    assert set(params.get("required", [])) == {"path", "old_string", "new_string"}


def test_create_file_handler_writes_file(tmp_path):
    server = create_server()
    tool = server._tool_manager.get_tool("create_file")
    target = tmp_path / "output.md"

    result = tool.fn(path=str(target), content="# Hello World")

    assert target.exists()
    assert target.read_text(encoding="utf-8") == "# Hello World"
    assert result["success"] is True


def test_edit_file_handler_updates_file(tmp_path):
    server = create_server()
    tool = server._tool_manager.get_tool("edit_file")
    target = tmp_path / "output.md"
    target.write_text("# Hello World", encoding="utf-8")

    result = tool.fn(path=str(target), old_string="Hello World", new_string="Updated")

    assert target.read_text(encoding="utf-8") == "# Updated"
    assert result["success"] is True
