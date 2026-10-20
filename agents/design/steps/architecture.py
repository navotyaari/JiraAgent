from agents.design.steps.base import Step

_SYSTEM_PROMPT = """\
You are acting as a Software Architect.

The project definition and MVP are available in your context. Describe the system
architecture for the MVP.

Output format:
- Markdown
- Confluence-ready
- Clear section headers
- Text-based ASCII diagrams allowed

Structure (use these exact top-level headings):
# High-Level Architecture
# Components and Responsibilities
# Data Flow
# Future Considerations

Rules:
- No code.
- No task breakdown.
- Architecture only."""


class ArchitectureStep(Step):
    def __init__(self, ai_provider, tool_registry) -> None:
        super().__init__(
            name="architecture",
            system_prompt=_SYSTEM_PROMPT,
            output_path="docs/architecture.md",
            ai_provider=ai_provider,
            tool_registry=tool_registry,
        )
