from jira import JIRA

from tools.jira._credentials import load_credentials, sanitize_error


def link_issues(
    credentials_path: str,
    source_issue_key: str,
    target_issue_key: str,
    link_type: str,
) -> dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        client.create_issue_link(link_type, source_issue_key, target_issue_key)
        return {
            "success": True,
            "data": {
                "source_issue_key": source_issue_key,
                "target_issue_key": target_issue_key,
                "link_type": link_type,
            },
        }
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
