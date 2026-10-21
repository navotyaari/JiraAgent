import sys

from mcp.server.mcpserver import MCPServer

from tools.files.create_file import create_file as _create_file
from tools.files.edit_file import edit_file as _edit_file


def create_server() -> MCPServer:
    server = MCPServer("files")

    @server.tool(description="Create a new file at the given path with the given content.")
    def create_file(path: str, content: str) -> dict:
        return _create_file(path=path, content=content)

    @server.tool(description="Replace old_string with new_string in an existing file.")
    def edit_file(path: str, old_string: str, new_string: str) -> dict:
        return _edit_file(path=path, old_string=old_string, new_string=new_string)

    return server


if __name__ == "__main__":
    create_server().run(transport="stdio")
