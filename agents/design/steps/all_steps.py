from agents.design.steps.base import Step


class StartStep(Step):
    prompt_file = "agents/design/steps/prompts/start.md"
    output_file = "docs/project-definition.md"


class MvpStep(Step):
    prompt_file = "agents/design/steps/prompts/mvp.md"
    output_file = "docs/mvp.md"


class ArchitectureStep(Step):
    prompt_file = "agents/design/steps/prompts/architecture.md"
    output_file = "docs/architecture.md"


class DataModelStep(Step):
    prompt_file = "agents/design/steps/prompts/data_model.md"
    output_file = "docs/data-model.md"


class StructureStep(Step):
    prompt_file = "agents/design/steps/prompts/structure.md"
    output_file = "docs/structure.md"


class TasksStep(Step):
    prompt_file = "agents/design/steps/prompts/tasks.md"
    output_file = "docs/tasks.md"


class CursorPromptsStep(Step):
    prompt_file = "agents/design/steps/prompts/cursor_prompts.md"
    output_file = "docs/cursor-prompts.md"
