class Pipeline:
    def __init__(self, steps: list) -> None:
        self._steps = steps
        self._active_index = 0
        self._accumulated_context: list[str] = []

    def is_complete(self) -> bool:
        return self._active_index >= len(self._steps)

    def run_turn(self, user_input: str) -> str:
        if self.is_complete():
            return "Pipeline is complete. All steps have finished."

        active_step = self._steps[self._active_index]
        result = active_step.run_turn(user_input)

        if active_step.is_complete():
            with open(active_step.output_file) as f:
                content = f.read()
            self._accumulated_context.append(content)
            self._active_index += 1

            if self._active_index < len(self._steps):
                self._steps[self._active_index].provide_context(list(self._accumulated_context))

        return result or ""
