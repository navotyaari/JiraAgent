import os


class Pipeline:
    def __init__(self, steps: list) -> None:
        self._steps = steps
        self._active_index = 0
        self._accumulated_context: list[str] = []
        self._apply_startup_mode()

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

    def _apply_startup_mode(self) -> None:
        completed_indices = [
            i for i, step in enumerate(self._steps) if os.path.exists(step.output_file)
        ]
        if not completed_indices:
            return
        first_incomplete = completed_indices[-1] + 1
        completed_nums = ", ".join(str(i + 1) for i in completed_indices)
        prompt = (
            f"Completed steps: {completed_nums}. "
            f"Resume from step {first_incomplete + 1}, or restart from an earlier step? "
            "(enter step number to restart, or 'resume' to continue): "
        )
        while True:
            choice = input(prompt).strip()
            if not choice or choice.lower() == "resume":
                self._setup_resume(completed_indices, first_incomplete)
                return
            try:
                step_num = int(choice)
            except ValueError:
                print(f"Invalid input. Enter a step number between 1 and {first_incomplete}, or 'resume'.")
                continue
            if not 1 <= step_num <= first_incomplete:
                print(f"Step {step_num} is out of range. Enter a number between 1 and {first_incomplete}, or 'resume'.")
                continue
            self._setup_restart(step_num - 1)
            return

    def _setup_resume(self, completed_indices: list[int], first_incomplete: int) -> None:
        for i in completed_indices:
            with open(self._steps[i].output_file) as f:
                self._accumulated_context.append(f.read())
        self._active_index = first_incomplete
        if self._active_index < len(self._steps):
            self._steps[self._active_index].provide_context(list(self._accumulated_context))

    def _setup_restart(self, restart_from: int) -> None:
        for i in range(restart_from):
            with open(self._steps[i].output_file) as f:
                self._accumulated_context.append(f.read())
        self._active_index = restart_from
        context_snapshot = list(self._accumulated_context)
        for step in self._steps[restart_from:]:
            step.provide_context(context_snapshot)
