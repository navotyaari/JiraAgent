from tools.files.create_file import create_file
from tools.files.edit_file import edit_file


_SCHEMAS = [
    {
        "name": "create_file",
        "description": "Create or overwrite a file at the given path with the provided content.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file to create or overwrite"},
                "content": {"type": "string", "description": "Full content to write to the file"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "edit_file",
        "description": "Replace the first occurrence of old_string with new_string in the file at path.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file to edit"},
                "old_string": {"type": "string", "description": "Exact string to find and replace"},
                "new_string": {"type": "string", "description": "Replacement string"},
            },
            "required": ["path", "old_string", "new_string"],
        },
    },
]

_TOOLS = {
    "create_file": create_file,
    "edit_file": edit_file,
}


class FileRegistry:
    def get_schemas(self) -> list:
        return list(_SCHEMAS)

    def dispatch(self, tool_call: dict) -> dict:
        tool_name = tool_call["tool_name"]
        arguments = tool_call.get("arguments", {})
        if tool_name not in _TOOLS:
            return {"success": False, "error_message": f"Unknown tool: {tool_name}"}
        return _TOOLS[tool_name](**arguments)
