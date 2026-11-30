from jira import JIRA

from tools.jira.read._credentials import load_credentials, sanitize_error, to_issue_ref, validate_project_key


def search_issues(credentials_path: str, query: str, project_key: str | None = None) -> list | dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        jql = _build_jql(query, project_key)
        issues = client.search_issues(jql)
        return [to_issue_ref(issue) for issue in issues]
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}


def _build_jql(query: str, project_key: str | None) -> str:
    escaped = query.replace('"', '\\"')
    text_clause = f'text ~ "{escaped}"'
    if project_key:
        validate_project_key(project_key)
        return f'project = "{project_key}" AND {text_clause}'
    return text_clause
