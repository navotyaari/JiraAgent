from pydantic import BaseModel, ValidationError
import yaml


class ConfigError(Exception):
    pass


class Config(BaseModel):
    jira_base_url: str
    credentials_path: str
    ai_provider: str
    ai_model: str
    default_project_key: str | None = None

    model_config = {"extra": "ignore"}


def parse_config(data: dict) -> Config:
    try:
        return Config(**data)
    except ValidationError as exc:
        missing = [e["loc"][0] for e in exc.errors() if e["type"] == "missing"]
        if missing:
            raise ConfigError(f"Missing required config field: {missing[0]}") from exc
        raise ConfigError(str(exc)) from exc


def load_config(path: str) -> Config:
    with open(path) as f:
        data = yaml.safe_load(f)
    return parse_config(data)
