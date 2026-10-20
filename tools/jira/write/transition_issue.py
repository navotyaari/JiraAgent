from jira import JIRA

from tools.jira._credentials import load_credentials, sanitize_error


def transition_issue(credentials_path: str, issue_key: str, target_status: str) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        transitions = client.transitions(issue_key)
        match = next(
            (t for t in transitions if t.name.lower() == target_status.lower()),
            None,
        )
        if match is None:
            return {
                "success": False,
                "error_message": f"Transition '{target_status}' not available for {issue_key}",
            }
        client.transition_issue(issue_key, match.id)
        return {"success": True, "data": {"issue_key": issue_key, "new_status": target_status}}
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
