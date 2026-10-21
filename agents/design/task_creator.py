import re

from tools.jira.write.create_issue import create_issue


class TaskCreator:
    def __init__(self, project_key: str, credentials_path: str, *, jira_mcp_client=None) -> None:
        self._project_key = project_key
        self._credentials_path = credentials_path
        self._jira_mcp_client = jira_mcp_client

    @staticmethod
    def parse(tasks_md_path: str) -> list:
        with open(tasks_md_path) as f:
            lines = f.read().splitlines()

        tasks = []
        i = 0
        while i < len(lines):
            task_match = re.match(r"^### (TS-\d+): (.+)$", lines[i])
            if task_match:
                task_id = task_match.group(1)
                title = task_match.group(2).strip()
                description = _extract_description(lines, i + 1)
                tasks.append({"id": task_id, "title": title, "description": description})
            i += 1

        return tasks

    def run(self, tasks_md_path: str) -> list:
        tasks = self.parse(tasks_md_path)

        if not tasks:
            print("No tasks found in file.")
            return []

        created_keys = []
        for task in tasks:
            print(f"\n{task['id']}: {task['title']}\n  {task['description']}")
            answer = input(f"Create this task? [y/n]: ").strip().lower()

            if answer != "y":
                continue

            if self._jira_mcp_client is not None:
                result = self._jira_mcp_client.execute("create_issue", {
                    "project_key": self._project_key,
                    "summary": task["title"],
                    "description": task["description"],
                })
            else:
                result = create_issue(
                    self._credentials_path,
                    project_key=self._project_key,
                    summary=task["title"],
                    description=task["description"],
                )

            if result.get("success"):
                print(f"  Created: {result['data']['issue_key']}")
                created_keys.append(result["data"]["issue_key"])
            else:
                print(f"  Failed: {result.get('error_message', 'unknown error')}")

        return created_keys


def _extract_description(lines: list, start: int) -> str:
    for line in lines[start:]:
        if line.startswith("### ") or line.startswith("## "):
            break
        desc_match = re.match(r"^\*\*Description:\*\* (.+)$", line)
        if desc_match:
            return desc_match.group(1).strip()
    return ""
