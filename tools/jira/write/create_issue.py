from jira import JIRA

from tools.jira._credentials import load_credentials, sanitize_error


def create_issue(
    credentials_path: str,
    project_key: str,
    summary: str,
    description: str | None = None,
    priority: str | None = None,
    assignee: str | None = None,
) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        fields: dict = {
            "project": {"key": project_key},
            "summary": summary,
            "issuetype": {"name": "Task"},
        }
        if description is not None:
            fields["description"] = description
        if priority is not None:
            fields["priority"] = {"name": priority}
        if assignee is not None:
            fields["assignee"] = {"accountId": assignee}
        issue = client.create_issue(fields=fields)
        url = f"{creds['jira_url']}/browse/{issue.key}"
        return {"success": True, "data": {"issue_key": issue.key, "url": url}}
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
