import argparse
import os
import sys

from config.manager import load_config, Config, ConfigError
from core.state import StateManager
from agents.jira.confirmation import confirm
from tools.jira.registry import Registry
from ai.claude import ClaudeAdapter
from ai.gemini import GeminiAdapter
from agents.jira.orchestrator import Orchestrator

_CONFIG_PATH = "~/.jira-agent/config.yaml"

_SYSTEM_PROMPT = (
    "You are a Jira assistant. Use the available tools to help the user manage their Jira projects. "
    "Never invent issue keys, project names, or user information. "
    "If you cannot complete a request with the tools available, say so clearly."
)


def _make_adapter(config: Config, system_prompt: str):
    if config.ai_provider == "gemini":
        return GeminiAdapter(config, system_prompt=system_prompt)
    return ClaudeAdapter(config, system_prompt=system_prompt)


def main() -> None:
    try:
        config = load_config(_CONFIG_PATH)
    except ConfigError as exc:
        print(f"Configuration error: {exc}")
        sys.exit(1)
    except FileNotFoundError:
        print(f"Config file not found: {os.path.expanduser(_CONFIG_PATH)}")
        sys.exit(1)

    state = StateManager()
    registry = Registry(config.credentials_path)
    adapter = _make_adapter(config, _SYSTEM_PROMPT)
    orchestrator = Orchestrator(adapter, registry, state, confirm)

    print("Jira agent ready. Type 'exit' to quit.")

    try:
        while True:
            user_input = input("> ").strip()
            if user_input.lower() == "exit":
                print("Goodbye.")
                return
            if not user_input:
                continue
            try:
                orchestrator.run_turn(user_input)
            except Exception as exc:
                print(f"Error: {exc}")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
