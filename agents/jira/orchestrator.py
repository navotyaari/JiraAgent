import json
from collections.abc import Callable

from ai.base import AIProvider, ToolCallProposal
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
    ) -> None:
        self._ai = ai_provider
        self._registry = tool_registry
        self._state = state_manager
        self._confirm = confirmation_handler
        self._mcp_client = mcp_client

    def run_turn(self, user_input: str) -> None:
        self._state.append_user(user_input)
        while True:
            print("Thinking...", flush=True)
            response = self._ai.send(self._state.get_history(), self._registry.get_schemas())
            if response.text:
                print(response.text)
                self._state.append_assistant(response.text)
                return
            self._state.append_tool_calls(response.tool_calls)
            for proposal in response.tool_calls:
                self._handle_proposal(proposal)

    def _handle_proposal(self, proposal: ToolCallProposal) -> None:
        is_write = (
            self._mcp_client.is_write(proposal.tool_name)
            if self._mcp_client is not None
            else self._registry.is_write(proposal.tool_name)
        )
        if is_write:
            if self._confirm(proposal) == "rejected":
                self._state.append_tool_result("Rejected by user.", tool_call_id=proposal.tool_call_id)
                return
        print(f"Calling {proposal.tool_name}...", flush=True)
        if self._mcp_client is not None:
            try:
                result = self._mcp_client.execute(proposal.tool_name, proposal.arguments)
            except Exception as exc:
                result = {"success": False, "error_message": str(exc)}
        else:
            result = self._registry.dispatch({
                "tool_name": proposal.tool_name,
                "tool_call_id": proposal.tool_call_id,
                "arguments": proposal.arguments,
            })
        self._state.append_tool_result(json.dumps(result), tool_call_id=proposal.tool_call_id)
