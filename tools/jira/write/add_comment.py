from jira import JIRA

from tools.jira._credentials import load_credentials, sanitize_error


def add_comment(credentials_path: str, issue_key: str, comment_body: str) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        comment = client.add_comment(issue_key, comment_body)
        return {"success": True, "data": {"issue_key": issue_key, "comment_id": str(comment.id)}}
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
