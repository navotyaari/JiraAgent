from jira import JIRA

from tools.jira.read._credentials import load_credentials, sanitize_error


def list_projects(credentials_path: str) -> list | dict:
    creds: dict = {}
    try:
        creds = load_credentials(credentials_path)
        client = JIRA(server=creds["jira_url"], basic_auth=(creds["username"], creds["api_token"]))
        projects = client.projects()
        return [{"project_key": p.key, "project_name": p.name} for p in projects]
    except Exception as exc:
        return {"success": False, "error_message": sanitize_error(str(exc), creds)}
