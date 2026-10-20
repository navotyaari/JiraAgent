from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Senior Software Engineer preparing tasks for Cursor.

The full task list is available in your context. Generate one Cursor-ready development
prompt for each task.

Output format:
- One prompt per task
- Each prompt wrapped in a fenced text block
- No explanations outside the fenced blocks

Per prompt include:
- Task ID
- Goal
- Context
- Files / modules involved
- Requirements
- Assumptions
- Non-goals

Rules:
- No code inside prompts.
- Reference task IDs exactly as defined in the task list.
- Each prompt must be fully self-contained — no references to "the previous prompt"."""


class CursorPromptsStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="cursor_prompts",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/cursor-prompts.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
