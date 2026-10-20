from tools.jira._credentials import load_credentials, sanitize_error


def to_issue_ref(issue) -> dict:
    assignee = issue.fields.assignee.displayName if issue.fields.assignee else None
    return {
        "issue_key": issue.key,
        "summary": issue.fields.summary,
        "status": issue.fields.status.name,
        "assignee": assignee,
    }


__all__ = ["load_credentials", "sanitize_error", "to_issue_ref"]
