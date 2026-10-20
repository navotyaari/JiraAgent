from unittest.mock import MagicMock, patch, mock_open

from config.manager import Config
from ai.claude import ClaudeAdapter
from agents.design.steps.start import StartStep
from agents.design.steps.mvp import MvpStep
from agents.design.steps.architecture import ArchitectureStep
from agents.design.steps.data_model import DataModelStep
from agents.design.steps.structure import StructureStep
from agents.design.steps.tasks import TasksStep
from agents.design.steps.cursor_prompts import CursorPromptsStep
from agents.design.pipeline import Pipeline
from agents.design.task_creator import TaskCreator


CREDENTIALS_PATH = "~/.jira-agent/credentials"

FAKE_CONFIG = Config(
    jira_base_url="https://fake.atlassian.net",
    credentials_path=CREDENTIALS_PATH,
    ai_provider="claude",
    ai_model="claude-sonnet-4-6",
    default_project_key="PROJ",
)


def _sdk_text_response(text: str):
    block = MagicMock()
    block.type = "text"
    block.text = text
    resp = MagicMock()
    resp.content = [block]
    return resp


def _sdk_create_file_response(tool_call_id: str, path: str, content: str):
    block = MagicMock()
    block.type = "tool_use"
    block.id = tool_call_id
    block.name = "create_file"
    block.input = {"path": path, "content": content}
    resp = MagicMock()
    resp.content = [block]
    return resp


def test_pipeline_runs_start_step_and_advances_then_task_creator_creates_issues(tmp_path):
    tasks_md = tmp_path / "tasks.md"
    tasks_md.write_text(
        "### TS-01: Set up project structure\n\n"
        "**Description:** Create the initial directory layout and configuration files.\n\n"
        "**Acceptance Criteria:**\n- pyproject.toml exists\n\n"
        "**Dependencies:** None\n"
    )

    file_registry = MagicMock()
    file_registry.get_schemas.return_value = []
    file_registry.dispatch.return_value = {"success": True, "data": {"path": "docs/out.md"}}

    # 8 SDK responses: 1 text + 1 create_file for StartStep, then 1 create_file each for 6 remaining steps
    sdk_responses = [
        _sdk_text_response("Can you tell me more about the project?"),
        _sdk_create_file_response("tc-001", "docs/project-definition.md", "# Project Definition\n\nContent."),
        _sdk_create_file_response("tc-002", "docs/mvp.md", "# MVP"),
        _sdk_create_file_response("tc-003", "docs/architecture.md", "# Architecture"),
        _sdk_create_file_response("tc-004", "docs/data-model.md", "# Data Model"),
        _sdk_create_file_response("tc-005", "docs/structure.md", "# Structure"),
        _sdk_create_file_response("tc-006", "docs/tasks.md", "# Tasks"),
        _sdk_create_file_response("tc-007", "docs/cursor-prompts.md", "# Cursor Prompts"),
    ]

    with patch("ai.claude.anthropic.Anthropic") as mock_anthropic_class:
        mock_sdk_client = mock_anthropic_class.return_value
        mock_sdk_client.messages.create.side_effect = sdk_responses

        ai_provider = ClaudeAdapter(FAKE_CONFIG)
        steps = [
            StartStep(ai_provider, file_registry),
            MvpStep(ai_provider, file_registry),
            ArchitectureStep(ai_provider, file_registry),
            DataModelStep(ai_provider, file_registry),
            StructureStep(ai_provider, file_registry),
            TasksStep(ai_provider, file_registry),
            CursorPromptsStep(ai_provider, file_registry),
        ]
        pipeline = Pipeline(steps)

        with patch("builtins.open", mock_open(read_data="# step output")):
            # Turn 1 — StartStep returns a clarification question
            response1 = pipeline.run_turn("I want to build a Jira agent")
            assert isinstance(response1, str)
            assert len(response1) > 0

            # Turn 2 — StartStep receives create_file tool call and completes
            pipeline.run_turn("It should use natural language and integrate with Jira")

            assert steps[0].is_complete()
            assert not pipeline.is_complete()

            # Turns 3–8 — remaining six steps each complete in one turn
            for i in range(1, 7):
                pipeline.run_turn(f"Generate step {i}")

    assert pipeline.is_complete()

    # create_file was dispatched once per step (7 total)
    assert file_registry.dispatch.call_count == 7
    first_call_args = file_registry.dispatch.call_args_list[0].args[0]
    assert first_call_args["tool_name"] == "create_file"
    assert first_call_args["arguments"]["content"]

    # Task creation — no real Jira or file writes
    mock_issue_result = {"success": True, "data": {"issue_key": "PROJ-201"}}
    with patch("agents.design.task_creator.create_issue", return_value=mock_issue_result) as mock_create:
        with patch("builtins.input", return_value="y"):
            creator = TaskCreator("PROJ", CREDENTIALS_PATH)
            created_keys = creator.run(str(tasks_md))

    assert "PROJ-201" in created_keys
    mock_create.assert_called_once_with(
        CREDENTIALS_PATH,
        project_key="PROJ",
        summary="Set up project structure",
        description="Create the initial directory layout and configuration files.",
    )
