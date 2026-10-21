import asyncio
import json
import sys


class MCPClient:
    def __init__(self, script_path: str, extra_args: list[str] | None = None) -> None:
        self._script_path = script_path
        self._extra_args = extra_args or []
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
            args=[self._script_path] + self._extra_args,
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
