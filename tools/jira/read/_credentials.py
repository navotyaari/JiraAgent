import re

from tools.jira._credentials import load_credentials, sanitize_error

_PROJECT_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")


def validate_project_key(project_key: str) -> None:
    if not _PROJECT_KEY_RE.match(project_key):
        raise ValueError(
            f"Invalid project key '{project_key}'. "
            "Project keys must start with a letter and contain only uppercase letters, digits, and underscores."
        )


def to_issue_ref(issue) -> dict:
    assignee = issue.fields.assignee.displayName if issue.fields.assignee else None
    return {
        "issue_key": issue.key,
        "summary": issue.fields.summary,
        "status": issue.fields.status.name,
        "assignee": assignee,
    }


__all__ = ["load_credentials", "sanitize_error", "to_issue_ref", "validate_project_key"]
