from config.manager import Config
from ai.base import AIProvider
from ai.claude import ClaudeAdapter
from ai.gemini import GeminiAdapter

_PROVIDERS: dict[str, type[AIProvider]] = {
    "claude": ClaudeAdapter,
    "gemini": GeminiAdapter,
}


def make_adapter(config: Config, system_prompt: str | None = None, mcp_connection=None) -> AIProvider:
    provider_class = _PROVIDERS.get(config.ai_provider)
    if provider_class is None:
        raise ValueError(
            f"Unknown ai_provider '{config.ai_provider}'. "
            f"Valid options: {list(_PROVIDERS)}"
        )
    return provider_class(config, system_prompt=system_prompt, mcp_connection=mcp_connection)
