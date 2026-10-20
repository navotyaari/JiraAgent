import os

import yaml


def load_credentials(path: str) -> dict:
    expanded = os.path.expanduser(path)
    with open(expanded) as f:
        return yaml.safe_load(f)


def sanitize_error(message: str, creds: dict) -> str:
    for value in creds.values():
        message = message.replace(str(value), "[REDACTED]")
    return message


def to_issue_ref(issue) -> dict:
    assignee = issue.fields.assignee.displayName if issue.fields.assignee else None
    return {
        "issue_key": issue.key,
        "summary": issue.fields.summary,
        "status": issue.fields.status.name,
        "assignee": assignee,
    }
