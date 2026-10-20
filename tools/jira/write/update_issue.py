from jira import JIRA

from tools.jira._credentials import load_credentials, sanitize_error


def update_issue(credentials_path: str, issue_key: str, fields: dict) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        client.issue(issue_key).update(fields=fields)
        return {"success": True, "data": {"issue_key": issue_key}}
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
