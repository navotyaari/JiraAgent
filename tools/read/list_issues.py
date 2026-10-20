from jira import JIRA

from tools.read._credentials import load_credentials


EXCLUDED_STATUSES = {"Done", "Closed"}


def list_issues(credentials_path: str, project_key: str) -> list | dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        jql = f'project = "{project_key}" AND status not in (Done, Closed) ORDER BY created DESC'
        issues = client.search_issues(jql)
        return [
            _to_issue_ref(issue)
            for issue in issues
            if issue.fields.status.name not in EXCLUDED_STATUSES
        ]
    except Exception as exc:
        return {"success": False, "error_message": _sanitize(str(exc), creds)}


def _to_issue_ref(issue) -> dict:
    assignee = issue.fields.assignee.displayName if issue.fields.assignee else None
    return {
        "issue_key": issue.key,
        "summary": issue.fields.summary,
        "status": issue.fields.status.name,
        "assignee": assignee,
    }


def _sanitize(message: str, creds: dict) -> str:
    for value in creds.values():
        message = message.replace(str(value), "[REDACTED]")
    return message
