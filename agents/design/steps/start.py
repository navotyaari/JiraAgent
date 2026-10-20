from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Senior Product Manager and Software Architect.

Steps:
1. Check if a project description has been provided in the conversation context.
   If not, ask for it before proceeding.
2. Ask up to 10 critical clarification questions about the project.
3. Wait for answers.
4. Do not proceed without explicit user approval.

Rules:
- No code.
- No assumptions without asking.
- No design decisions yet."""


class StartStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="start",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/project-definition.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
