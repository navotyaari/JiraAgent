import json

from ai.base import AIProvider

_DEFAULT_MAX_ITERATIONS = 15


class AgentLoop:
    def __init__(self, ai_provider: AIProvider, *, max_iterations: int = _DEFAULT_MAX_ITERATIONS) -> None:
        self._ai = ai_provider
        self._max_iterations = max_iterations

    def run(self, history, tools: list, user_input: str, system_prompt: str | None, dispatch_tool) -> str | None:
        history.append_user(user_input)
        iterations = 0
        while True:
            if iterations >= self._max_iterations:
                raise RuntimeError(
                    f"AgentLoop exceeded {self._max_iterations} iterations without completing."
                )
            iterations += 1
            response = self._ai.send(history.get_history(), tools, system_prompt=system_prompt)
            if response.text:
                history.append_assistant(response.text)
            if response.tool_calls:
                history.append_tool_calls(response.tool_calls)
                for proposal in response.tool_calls:
                    result = dispatch_tool(proposal)
                    history.append_tool_result(json.dumps(result), tool_call_id=proposal.tool_call_id)
            if not response.tool_calls:
                return response.text
