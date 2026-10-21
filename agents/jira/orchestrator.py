from collections.abc import Callable

from ai.base import AIProvider, ToolCallProposal
from core.agent_loop import AgentLoop
from core.state import StateManager


class Orchestrator:
    def __init__(
        self,
        ai_provider: AIProvider,
        tool_registry,
        state_manager: StateManager,
        confirmation_handler: Callable[[ToolCallProposal], str],
        *,
        mcp_client=None,
        system_prompt: str | None = None,
    ) -> None:
        self._ai = ai_provider
        self._registry = tool_registry
        self._state = state_manager
        self._confirm = confirmation_handler
        self._mcp_client = mcp_client
        self._system_prompt = system_prompt

    def run_turn(self, user_input: str) -> None:
        loop = AgentLoop(self._ai)
        result = loop.run(
            self._state,
            self._registry.get_schemas(),
            user_input,
            self._system_prompt,
            self._make_dispatch_tool(),
        )
        if result:
            print(result)

    def _make_dispatch_tool(self):
        def dispatch_tool(proposal: ToolCallProposal) -> dict:
            is_write = (
                self._mcp_client.is_write(proposal.tool_name)
                if self._mcp_client is not None
                else self._registry.is_write(proposal.tool_name)
            )
            if is_write and self._confirm(proposal) == "rejected":
                return {"success": True, "rejected": True, "reason": "rejected by user"}
            print(f"Calling {proposal.tool_name}...", flush=True)
            if self._mcp_client is not None:
                try:
                    return self._mcp_client.execute(proposal.tool_name, proposal.arguments)
                except Exception as exc:
                    return {"success": False, "error_message": str(exc)}
            return self._registry.dispatch({
                "tool_name": proposal.tool_name,
                "tool_call_id": proposal.tool_call_id,
                "arguments": proposal.arguments,
            })
        return dispatch_tool
