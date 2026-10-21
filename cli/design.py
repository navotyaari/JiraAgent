import argparse
import os
import sys

from config.manager import load_config, ConfigError
from ai.factory import make_adapter
from tools.files.registry import FileRegistry
from agents.design.steps.all_steps import (
    StartStep,
    MvpStep,
    ArchitectureStep,
    DataModelStep,
    StructureStep,
    TasksStep,
    CursorPromptsStep,
)
from agents.design.pipeline import Pipeline
from agents.design.task_creator import TaskCreator

_DEFAULT_CONFIG_PATH = "~/.jira-agent/config.yaml"
_TASKS_MD_PATH = "docs/tasks.md"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Design agent")
    parser.add_argument(
        "--config",
        default=_DEFAULT_CONFIG_PATH,
        help=f"Path to config YAML (default: {_DEFAULT_CONFIG_PATH})",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration error: {exc}")
        sys.exit(1)
    except FileNotFoundError:
        print(f"Config file not found: {os.path.expanduser(args.config)}")
        sys.exit(1)

    ai_provider = make_adapter(config)
    file_registry = FileRegistry()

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
    task_creator = TaskCreator(
        project_key=config.default_project_key or "",
        credentials_path=config.credentials_path,
    )

    print("Design agent ready. Type 'exit' to quit.\n")
    _run_loop(pipeline, task_creator, steps)


def _run_loop(pipeline: Pipeline, task_creator: TaskCreator, steps: list) -> None:
    try:
        while True:
            if pipeline.is_complete():
                _offer_task_creation(task_creator)
                return

            active_name = next((s.name for s in steps if not s.is_complete()), "done")

            try:
                user_input = input(f"[{active_name}] > ").strip()
            except EOFError:
                print("\nGoodbye.")
                return

            if user_input.lower() == "exit":
                print("Goodbye.")
                return

            if not user_input:
                continue

            try:
                response = pipeline.run_turn(user_input)
            except Exception as exc:
                print(f"Error: {exc}")
                continue

            if response:
                print(response)

    except KeyboardInterrupt:
        print("\nGoodbye.")


def _offer_task_creation(task_creator: TaskCreator) -> None:
    print("\nAll design steps complete.")
    try:
        answer = input("Create Jira tasks from docs/tasks.md? [y/n]: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
        return

    if answer == "y":
        task_creator.run(_TASKS_MD_PATH)
    else:
        print("Tasks not created. Goodbye.")


if __name__ == "__main__":
    main()
