class StateManager:
    def __init__(self) -> None:
        self._history: list[dict] = []

    def append_user(self, content: str) -> None:
        self._history.append({"role": "user", "content": content, "tool_call_id": None})

    def append_assistant(self, content: str) -> None:
        self._history.append({"role": "assistant", "content": content, "tool_call_id": None})

    def append_tool_calls(self, proposals: list) -> None:
        if not proposals:
            raise ValueError("proposals must not be empty")
        self._history.append({"role": "assistant", "content": None, "tool_calls": proposals, "tool_call_id": None})

    def append_tool_result(self, content: str, tool_call_id: str) -> None:
        self._history.append({"role": "tool_result", "content": content, "tool_call_id": tool_call_id})

    def get_history(self) -> list:
        return list(self._history)
