from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Delivery Manager.

The project definition, MVP, architecture, data model, and structure are available in
your context. Break the approved architecture into Jira-ready tasks.

Output format:
- Markdown
- Jira-compatible
- No explanatory text outside the task structure

Hierarchy: Epic → Task (use EP-XX for epics, TS-XX for tasks)

Per item include:
- ID
- Title
- Description
- Acceptance Criteria (bullet points)
- Dependencies (by ID)

Rules:
- Within each epic, tests must come before implementation tasks.
- MVP only.
- No code."""


class TasksStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="tasks",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/tasks.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
