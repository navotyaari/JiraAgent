import argparse
import os
import sys

from config.manager import load_config, ConfigError
from core.state import StateManager
from agents.jira.confirmation import confirm
from tools.jira.registry import Registry
from ai.factory import make_adapter
from ai.mcp_client import MCPClient
from agents.jira.orchestrator import Orchestrator

_DEFAULT_CONFIG_PATH = "~/.jira-agent/config.yaml"
_SERVER_SCRIPT = "tools/jira/server.py"

_SYSTEM_PROMPT = (
    "You are a Jira assistant. Use the available tools to help the user manage their Jira projects. "
    "Never invent issue keys, project names, or user information. "
    "If you cannot complete a request with the tools available, say so clearly."
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Jira AI agent")
    parser.add_argument("--config", default=_DEFAULT_CONFIG_PATH)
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

    client = MCPClient(_SERVER_SCRIPT, [config.credentials_path])
    try:
        client.connect()
    except Exception as exc:
        print(f"Failed to start Jira MCP server: {exc}")
        sys.exit(1)

    try:
        state = StateManager()
        registry = Registry(config.credentials_path)
        adapter = make_adapter(config, _SYSTEM_PROMPT, mcp_connection=client)
        orchestrator = Orchestrator(adapter, registry, state, confirm, mcp_client=client)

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
    finally:
        client.shutdown()


if __name__ == "__main__":
    main()
