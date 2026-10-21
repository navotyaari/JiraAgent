import sys

from mcp.server.mcpserver import MCPServer

from tools.jira.read.list_projects import list_projects as _list_projects
from tools.jira.read.list_issues import list_issues as _list_issues
from tools.jira.read.get_issue import get_issue as _get_issue
from tools.jira.read.search_issues import search_issues as _search_issues
from tools.jira.write.create_issue import create_issue as _create_issue
from tools.jira.write.update_issue import update_issue as _update_issue
from tools.jira.write.transition_issue import transition_issue as _transition_issue
from tools.jira.write.add_comment import add_comment as _add_comment
from tools.jira.write.assign_issue import assign_issue as _assign_issue
from tools.jira.write.link_issues import link_issues as _link_issues


def create_server(credentials_path: str) -> MCPServer:
    server = MCPServer("jira")

    @server.tool(
        description="List all Jira projects accessible to the agent.",
        meta={"is_write": False},
    )
    def list_projects() -> list:
        return _list_projects(credentials_path)

    @server.tool(
        description="List open issues in a Jira project.",
        meta={"is_write": False},
    )
    def list_issues(project_key: str) -> list:
        return _list_issues(credentials_path, project_key=project_key)

    @server.tool(
        description="Fetch details of a single Jira issue by key.",
        meta={"is_write": False},
    )
    def get_issue(issue_key: str) -> dict:
        return _get_issue(credentials_path, issue_key=issue_key)

    @server.tool(
        description="Search Jira issues by text query, optionally scoped to a project.",
        meta={"is_write": False},
    )
    def search_issues(query: str, project_key: str | None = None) -> list:
        return _search_issues(credentials_path, query=query, project_key=project_key)

    @server.tool(
        description="Create a new Jira issue.",
        meta={"is_write": True},
    )
    def create_issue(
        project_key: str,
        summary: str,
        description: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
    ) -> dict:
        return _create_issue(
            credentials_path,
            project_key=project_key,
            summary=summary,
            description=description,
            priority=priority,
            assignee=assignee,
        )

    @server.tool(
        description="Update fields on an existing Jira issue.",
        meta={"is_write": True},
    )
    def update_issue(issue_key: str, fields: dict) -> dict:
        return _update_issue(credentials_path, issue_key=issue_key, fields=fields)

    @server.tool(
        description="Transition a Jira issue to a new status.",
        meta={"is_write": True},
    )
    def transition_issue(issue_key: str, target_status: str) -> dict:
        return _transition_issue(credentials_path, issue_key=issue_key, target_status=target_status)

    @server.tool(
        description="Add a comment to a Jira issue.",
        meta={"is_write": True},
    )
    def add_comment(issue_key: str, comment_body: str) -> dict:
        return _add_comment(credentials_path, issue_key=issue_key, comment_body=comment_body)

    @server.tool(
        description="Assign a Jira issue to a user by display name or account ID.",
        meta={"is_write": True},
    )
    def assign_issue(issue_key: str, assignee: str) -> dict:
        return _assign_issue(credentials_path, issue_key=issue_key, assignee=assignee)

    @server.tool(
        description="Create a link between two Jira issues.",
        meta={"is_write": True},
    )
    def link_issues(source_issue_key: str, target_issue_key: str, link_type: str) -> dict:
        return _link_issues(
            credentials_path,
            source_issue_key=source_issue_key,
            target_issue_key=target_issue_key,
            link_type=link_type,
        )

    return server


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m tools.jira.server <credentials_path>", file=sys.stderr)
        sys.exit(1)
    create_server(sys.argv[1]).run(transport="stdio")
