from collections.abc import Callable
from dataclasses import dataclass, asdict

from jira import JIRA

from tools.jira._credentials import load_credentials
from tools.jira.read.list_projects import list_projects
from tools.jira.read.list_issues import list_issues
from tools.jira.read.get_issue import get_issue
from tools.jira.read.search_issues import search_issues
from tools.jira.write.create_issue import create_issue
from tools.jira.write.update_issue import update_issue
from tools.jira.write.transition_issue import transition_issue
from tools.jira.write.add_comment import add_comment
from tools.jira.write.assign_issue import assign_issue
from tools.jira.write.link_issues import link_issues


@dataclass(frozen=True)
class InputSchema:
    properties: dict
    required: list[str]
    type: str = "object"


@dataclass(frozen=True)
class ToolSchema:
    name: str
    description: str
    input_schema: InputSchema


@dataclass(frozen=True)
class ToolEntry:
    fn: Callable
    is_write: bool
    schema: ToolSchema


_TOOLS: dict[str, ToolEntry] = {
    "list_projects": ToolEntry(
        fn=list_projects,
        is_write=False,
        schema=ToolSchema(
            name="list_projects",
            description="List all Jira projects accessible to the agent.",
            input_schema=InputSchema(properties={}, required=[]),
        ),
    ),
    "list_issues": ToolEntry(
        fn=list_issues,
        is_write=False,
        schema=ToolSchema(
            name="list_issues",
            description="List open issues in a Jira project.",
            input_schema=InputSchema(
                properties={"project_key": {"type": "string", "description": "Jira project key"}},
                required=["project_key"],
            ),
        ),
    ),
    "get_issue": ToolEntry(
        fn=get_issue,
        is_write=False,
        schema=ToolSchema(
            name="get_issue",
            description="Fetch details of a single Jira issue by key.",
            input_schema=InputSchema(
                properties={"issue_key": {"type": "string", "description": "Jira issue key, e.g. PROJ-101"}},
                required=["issue_key"],
            ),
        ),
    ),
    "search_issues": ToolEntry(
        fn=search_issues,
        is_write=False,
        schema=ToolSchema(
            name="search_issues",
            description="Search Jira issues by text query, optionally scoped to a project.",
            input_schema=InputSchema(
                properties={
                    "query": {"type": "string", "description": "Text to search for"},
                    "project_key": {"type": "string", "description": "Restrict search to this project key"},
                },
                required=["query"],
            ),
        ),
    ),
    "create_issue": ToolEntry(
        fn=create_issue,
        is_write=True,
        schema=ToolSchema(
            name="create_issue",
            description="Create a new Jira issue.",
            input_schema=InputSchema(
                properties={
                    "project_key": {"type": "string", "description": "Jira project key"},
                    "summary": {"type": "string", "description": "Issue title"},
                    "description": {"type": "string", "description": "Issue description"},
                    "priority": {"type": "string", "description": "Priority name, e.g. High"},
                    "assignee": {"type": "string", "description": "Assignee account ID"},
                },
                required=["project_key", "summary"],
            ),
        ),
    ),
    "update_issue": ToolEntry(
        fn=update_issue,
        is_write=True,
        schema=ToolSchema(
            name="update_issue",
            description="Update fields on an existing Jira issue.",
            input_schema=InputSchema(
                properties={
                    "issue_key": {"type": "string", "description": "Jira issue key"},
                    "fields": {"type": "object", "description": "Map of fields to update"},
                },
                required=["issue_key", "fields"],
            ),
        ),
    ),
    "transition_issue": ToolEntry(
        fn=transition_issue,
        is_write=True,
        schema=ToolSchema(
            name="transition_issue",
            description="Transition a Jira issue to a new status.",
            input_schema=InputSchema(
                properties={
                    "issue_key": {"type": "string", "description": "Jira issue key"},
                    "target_status": {"type": "string", "description": "Target status name, e.g. In Progress"},
                },
                required=["issue_key", "target_status"],
            ),
        ),
    ),
    "add_comment": ToolEntry(
        fn=add_comment,
        is_write=True,
        schema=ToolSchema(
            name="add_comment",
            description="Add a comment to a Jira issue.",
            input_schema=InputSchema(
                properties={
                    "issue_key": {"type": "string", "description": "Jira issue key"},
                    "comment_body": {"type": "string", "description": "Plain text comment"},
                },
                required=["issue_key", "comment_body"],
            ),
        ),
    ),
    "assign_issue": ToolEntry(
        fn=assign_issue,
        is_write=True,
        schema=ToolSchema(
            name="assign_issue",
            description="Assign a Jira issue to a user by display name or account ID.",
            input_schema=InputSchema(
                properties={
                    "issue_key": {"type": "string", "description": "Jira issue key"},
                    "assignee": {"type": "string", "description": "Display name or account ID of the assignee"},
                },
                required=["issue_key", "assignee"],
            ),
        ),
    ),
    "link_issues": ToolEntry(
        fn=link_issues,
        is_write=True,
        schema=ToolSchema(
            name="link_issues",
            description="Create a link between two Jira issues.",
            input_schema=InputSchema(
                properties={
                    "source_issue_key": {"type": "string", "description": "Source issue key"},
                    "target_issue_key": {"type": "string", "description": "Target issue key"},
                    "link_type": {"type": "string", "description": "Link type name, e.g. blocks"},
                },
                required=["source_issue_key", "target_issue_key", "link_type"],
            ),
        ),
    ),
}


class Registry:
    def __init__(self, credentials_path: str) -> None:
        self._credentials_path = credentials_path
        creds = load_credentials(credentials_path)
        self._client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))

    def get_schemas(self) -> list:
        return [asdict(entry.schema) for entry in _TOOLS.values()]

    def is_write(self, tool_name: str) -> bool:
        return _TOOLS[tool_name].is_write

    def dispatch(self, tool_call: dict) -> dict:
        tool_name = tool_call["tool_name"]
        tool_call_id = tool_call["tool_call_id"]

        if tool_name not in _TOOLS:
            return {
                "tool_call_id": tool_call_id,
                "tool_name": tool_name,
                "success": False,
                "error_message": f"Unknown tool: {tool_name}",
            }

        fn = globals()[tool_name]
        arguments = tool_call.get("arguments", {})
        script_result = fn(self._credentials_path, **arguments)
        return _to_tool_result(tool_call_id, tool_name, script_result)


def _to_tool_result(tool_call_id: str, tool_name: str, script_result) -> dict:
    if isinstance(script_result, list):
        return {"tool_call_id": tool_call_id, "tool_name": tool_name, "success": True, "data": script_result}
    if script_result.get("success") is False:
        return {
            "tool_call_id": tool_call_id,
            "tool_name": tool_name,
            "success": False,
            "error_message": script_result.get("error_message", ""),
        }
    return {"tool_call_id": tool_call_id, "tool_name": tool_name, "success": True, "data": script_result.get("data")}
