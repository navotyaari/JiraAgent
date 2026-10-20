from jira import JIRA

from tools.jira._credentials import load_credentials, sanitize_error


def assign_issue(credentials_path: str, issue_key: str, assignee: str) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        users = client.search_users(query=assignee)
        account_id = users[0].accountId if users else assignee
        client.assign_issue(issue_key, account_id)
        return {"success": True, "data": {"issue_key": issue_key, "assignee": account_id}}
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
