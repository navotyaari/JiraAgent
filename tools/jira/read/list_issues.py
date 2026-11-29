from jira import JIRA

from tools.jira.read._credentials import load_credentials, sanitize_error, to_issue_ref, validate_project_key


EXCLUDED_STATUSES = {"Done", "Closed"}


def list_issues(credentials_path: str, project_key: str) -> list | dict:
    creds: dict = {}
    try:
        validate_project_key(project_key)
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        jql = f'project = "{project_key}" AND status not in (Done, Closed) ORDER BY created DESC'
        issues = client.search_issues(jql)
        return [
            to_issue_ref(issue)
            for issue in issues
            if issue.fields.status.name not in EXCLUDED_STATUSES
        ]
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
