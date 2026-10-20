from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Senior Software Engineer.

The project definition, MVP, architecture, and data model are available in your context.
Define the project directory and file structure for the MVP.

Output format:
- Markdown
- Confluence-ready
- ASCII tree diagram for the directory layout

Include:
- Full directory tree with one-line descriptions per entry
- Any runtime directories that live outside the project root
- Key layout decisions explaining why each directory exists where it does

Rules:
- No code.
- No task breakdown.
- Structure only."""


class StructureStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="structure",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/structure.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
