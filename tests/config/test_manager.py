import pytest
import yaml

from config.manager import Config, ConfigError, load_config, parse_config


VALID_DATA = {
    "jira_base_url": "https://example.atlassian.net",
    "default_project_key": "PROJ",
    "credentials_path": "~/.jira-agent/credentials",
    "ai_provider": "claude",
    "ai_model": "claude-sonnet-4-6",
}


def test_happy_path_returns_config_with_all_fields():
    config = parse_config(VALID_DATA)

    assert isinstance(config, Config)
    assert config.jira_base_url == "https://example.atlassian.net"
    assert config.default_project_key == "PROJ"
    assert config.credentials_path == "~/.jira-agent/credentials"
    assert config.ai_provider == "claude"
    assert config.ai_model == "claude-sonnet-4-6"


def test_missing_jira_base_url_raises_config_error():
    data = {k: v for k, v in VALID_DATA.items() if k != "jira_base_url"}

    with pytest.raises(ConfigError) as exc_info:
        parse_config(data)

    assert "jira_base_url" in str(exc_info.value)


def test_missing_credentials_path_raises_config_error():
    data = {k: v for k, v in VALID_DATA.items() if k != "credentials_path"}

    with pytest.raises(ConfigError) as exc_info:
        parse_config(data)

    assert "credentials_path" in str(exc_info.value)


def test_missing_optional_field_returns_config_with_none():
    data = {k: v for k, v in VALID_DATA.items() if k != "default_project_key"}

    config = parse_config(data)

    assert config.default_project_key is None


def test_unknown_fields_are_ignored():
    data = {**VALID_DATA, "unknown_field": "some_value", "another_extra": 42}

    config = parse_config(data)

    assert isinstance(config, Config)
    assert config.jira_base_url == VALID_DATA["jira_base_url"]


def test_load_config_reads_yaml_file_and_returns_config(tmp_path):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(yaml.dump(VALID_DATA))

    config = load_config(str(config_file))

    assert isinstance(config, Config)
    assert config.jira_base_url == VALID_DATA["jira_base_url"]
