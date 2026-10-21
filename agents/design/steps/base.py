import json
from pathlib import Path

from core.state import StateManager


class Step:
    # Subclasses declare these as class attributes; direct construction passes them as keyword args.
    # prompt_file paths are relative to the working directory (the project root when invoked
    # via `python -m cli.design` or `pytest`).
    prompt_file: str | None = None
    output_file: str | None = None

    def __init__(
        self,
        ai_provider,
        tool_registry,
        *,
        name: str | None = None,
        output_path: str | None = None,
        system_prompt: str | None = None,
        prompt_file: str | None = None,
        mcp_client=None,
    ) -> None:
        effective_prompt_file = prompt_file if prompt_file is not None else self.prompt_file
        effective_output = output_path if output_path is not None else self.output_file

        if effective_prompt_file is not None:
            with open(effective_prompt_file) as f:
                self._system_prompt = f.read()
            if name is None:
                name = Path(effective_prompt_file).stem
        else:
            self._system_prompt = system_prompt

        self.name = name
        self.output_file = effective_output
        self._ai = ai_provider
        self._registry = tool_registry
        self._mcp_client = mcp_client
        self._state = StateManager()
        self._complete = False
        self._context_docs: list[str] = []
        self._first_turn_done = False

    def is_complete(self) -> bool:
        return self._complete

    def provide_context(self, docs: list[str]) -> None:
        self._context_docs = docs

    def run_turn(self, user_input: str) -> str | None:
        if self._complete:
            raise RuntimeError(f"Step '{self.name}' is already complete.")

        if not self._first_turn_done:
            for doc in self._context_docs:
                self._state.append_user(f"Context from previous steps:\n\n{doc}")
            self._first_turn_done = True

        self._state.append_user(user_input)
        messages = [{"role": "system", "content": self._system_prompt}] + self._state.get_history()
        response = self._ai.send(messages, self._registry.get_schemas())

        if response.text:
            self._state.append_assistant(response.text)
            return response.text

        for proposal in response.tool_calls:
            self._dispatch(proposal)

        return None

    def _dispatch(self, proposal) -> None:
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
        if proposal.tool_name == "create_file" and result.get("success"):
            self._complete = True
