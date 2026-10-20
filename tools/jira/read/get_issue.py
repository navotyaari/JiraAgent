from jira import JIRA, JIRAError

from tools.jira.read._credentials import load_credentials, sanitize_error, to_issue_ref


def get_issue(credentials_path: str, issue_key: str) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        issue = client.issue(issue_key)
        return to_issue_ref(issue)
    except JIRAError as exc:
        if exc.status_code == 404:
            return {"success": False, "error_message": f"Issue {issue_key} not found"}
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
