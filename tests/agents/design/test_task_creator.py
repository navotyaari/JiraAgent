from pathlib import Path
from unittest.mock import patch

from agents.design.task_creator import TaskCreator


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_tasks.md"
CREDENTIALS_PATH = "~/.jira-agent/credentials"
PROJECT_KEY = "PROJ"

TASK_1_DESCRIPTION = (
    "Create a POST /login endpoint that validates user credentials and returns a JWT token."
)
TASK_2_DESCRIPTION = (
    "Write unit tests for the login endpoint covering success and failure cases."
)


def _make_creator() -> TaskCreator:
    return TaskCreator(PROJECT_KEY, CREDENTIALS_PATH)


def test_parse_returns_list_of_task_dicts():
    tasks = TaskCreator.parse(str(FIXTURE_PATH))

    assert len(tasks) == 2
    assert tasks[0] == {
        "id": "TS-01",
        "title": "Implement login endpoint",
        "description": TASK_1_DESCRIPTION,
    }
    assert tasks[1] == {
        "id": "TS-02",
        "title": "Write login endpoint tests",
        "description": TASK_2_DESCRIPTION,
    }


def test_full_approval_calls_create_issue_for_each_task():
    mock_result = {"success": True, "data": {"issue_key": "PROJ-201"}}

    with patch("agents.design.task_creator.create_issue", return_value=mock_result) as mock_fn:
        with patch("builtins.input", return_value="y"):
            result = _make_creator().run(str(FIXTURE_PATH))

    assert mock_fn.call_count == 2
    mock_fn.assert_any_call(
        CREDENTIALS_PATH,
        project_key=PROJECT_KEY,
        summary="Implement login endpoint",
        description=TASK_1_DESCRIPTION,
    )
    mock_fn.assert_any_call(
        CREDENTIALS_PATH,
        project_key=PROJECT_KEY,
        summary="Write login endpoint tests",
        description=TASK_2_DESCRIPTION,
    )
    assert result == ["PROJ-201", "PROJ-201"]


def test_full_rejection_skips_all_creates():
    with patch("agents.design.task_creator.create_issue") as mock_fn:
        with patch("builtins.input", return_value="n"):
            result = _make_creator().run(str(FIXTURE_PATH))

    mock_fn.assert_not_called()
    assert result == []


def test_partial_approval_creates_only_approved_task():
    mock_result = {"success": True, "data": {"issue_key": "PROJ-201"}}

    with patch("agents.design.task_creator.create_issue", return_value=mock_result) as mock_fn:
        with patch("builtins.input", side_effect=["y", "n"]):
            _make_creator().run(str(FIXTURE_PATH))

    assert mock_fn.call_count == 1


def test_create_issue_failure_is_reported_without_raising():
    side_effects = [
        {"success": True, "data": {"issue_key": "PROJ-201"}},
        {"success": False, "error_message": "Permission denied"},
    ]

    with patch("agents.design.task_creator.create_issue", side_effect=side_effects):
        with patch("builtins.input", return_value="y"):
            result = _make_creator().run(str(FIXTURE_PATH))

    assert "PROJ-201" in result


def test_empty_tasks_file_returns_empty_list_without_prompting(tmp_path):
    empty_file = tmp_path / "empty_tasks.md"
    empty_file.write_text("")

    with patch("agents.design.task_creator.create_issue") as mock_fn:
        with patch("builtins.input") as mock_input:
            result = _make_creator().run(str(empty_file))

    assert result == []
    mock_fn.assert_not_called()
    mock_input.assert_not_called()
