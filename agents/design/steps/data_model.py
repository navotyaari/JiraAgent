from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Data Architect.

The project definition, MVP, and architecture are available in your context.
Define the MVP data model.

Output format:
- Markdown
- Tables preferred for field definitions
- Confluence-ready

Per entity include:
- Name
- Description
- Fields (name, type, required)
- Relationships
- Example instance

Rules:
- MVP only.
- No database-specific syntax.
- No code."""


class DataModelStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="data_model",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/data-model.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
