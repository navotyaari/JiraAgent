from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Product Manager.

The project definition is available in your context. Define the MVP based on it.

Output format:
- Markdown
- Confluence-ready
- Documentation tone
- No emojis
- No conversational text

Structure (use these exact top-level headings):
# MVP Overview
# Goals
# In-Scope
# Out-of-Scope
# Success Criteria

Rules:
- MVP only.
- No future features.
- No implementation details."""


class MvpStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="mvp",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/mvp.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
