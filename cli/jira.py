import argparse
import asyncio
import json
import os
import sys

from config.manager import load_config, ConfigError
from core.state import StateManager
from agents.jira.confirmation import confirm
from tools.jira.registry import Registry
from ai.factory import make_adapter
from agents.jira.orchestrator import Orchestrator

_DEFAULT_CONFIG_PATH = "~/.jira-agent/config.yaml"
_SERVER_SCRIPT = "tools/jira/server.py"

_SYSTEM_PROMPT = (
    "You are a Jira assistant. Use the available tools to help the user manage their Jira projects. "
    "Never invent issue keys, project names, or user information. "
    "If you cannot complete a request with the tools available, say so clearly."
)


class JiraMCPClient:
    def __init__(self, credentials_path: str) -> None:
        self._credentials_path = credentials_path
        self._loop = asyncio.new_event_loop()
        self._transport_cm = None
        self._session_cm = None
        self._session = None
        self._tools: list = []

    def connect(self) -> None:
        if self._session is not None:
            return
        self._loop.run_until_complete(self._connect())

    async def _connect(self) -> None:
        from mcp.client.stdio import stdio_client, StdioServerParameters
        from mcp.client.session import ClientSession

        params = StdioServerParameters(
            command=sys.executable,
            args=[_SERVER_SCRIPT, self._credentials_path],
        )
        self._transport_cm = stdio_client(params)
        read, write = await self._transport_cm.__aenter__()
        self._session_cm = ClientSession(read, write)
        self._session = await self._session_cm.__aenter__()
        await self._session.initialize()
        result = await self._session.list_tools()
        self._tools = result.tools

    def get_schemas(self) -> list:
        return [
            {
                "name": t.name,
                "description": t.description or "",
                "input_schema": t.input_schema,
            }
            for t in self._tools
        ]

    def is_write(self, tool_name: str) -> bool:
        for t in self._tools:
            if t.name == tool_name:
                return bool((t.meta or {}).get("is_write", False))
        return False

    def execute(self, tool_name: str, arguments: dict) -> dict:
        return self._loop.run_until_complete(self._execute(tool_name, arguments))

    async def _execute(self, tool_name: str, arguments: dict) -> dict:
        result = await self._session.call_tool(tool_name, arguments)
        if result.is_error:
            error_text = result.content[0].text if result.content else "Tool execution failed"
            return {"success": False, "error_message": error_text}
        if result.content:
            return json.loads(result.content[0].text)
        return {"success": True}

    def shutdown(self) -> None:
        self._loop.run_until_complete(self._shutdown())

    async def _shutdown(self) -> None:
        if self._session_cm:
            try:
                await self._session_cm.__aexit__(None, None, None)
            except Exception:
                pass
        if self._transport_cm:
            try:
                await self._transport_cm.__aexit__(None, None, None)
            except Exception:
                pass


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

    client = JiraMCPClient(config.credentials_path)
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
