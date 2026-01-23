"""Configuration loading and validation."""

import os
import re
from pathlib import Path

import yaml
from pydantic import BaseModel, field_validator

# Pattern for detecting unexpanded environment variables
ENV_VAR_PATTERN = re.compile(r"\$\{[^}]+\}")


def _validate_no_unexpanded_vars(value: str, field_name: str) -> str:
    """Validate that a value doesn't contain unexpanded environment variables.

    Args:
        value: The value to validate
        field_name: The name of the field being validated (for error message)

    Returns:
        The validated value

    Raises:
        ValueError: If the value contains unexpanded environment variables
    """
    if ENV_VAR_PATTERN.search(value):
        msg = (
            f"{field_name} contains unexpanded environment variable: {value}. "
            "Please ensure the environment variable is set."
        )
        raise ValueError(msg)
    return value


def expand_env_vars(value: str) -> str:
    """Expand environment variables in a string."""

    def replace(match: re.Match[str]) -> str:
        # Extract the environment variable name (group 1 from the pattern)
        env_var = match.group(1)
        return os.environ.get(env_var, match.group(0))

    return re.sub(r"\$\{([^}]+)\}", replace, value)


class BotConfig(BaseModel):
    """Discord bot configuration."""

    name: str
    token: str

    @field_validator("token")
    @classmethod
    def validate_token(cls, v: str) -> str:
        """Validate that token doesn't contain unexpanded environment variables."""
        return _validate_no_unexpanded_vars(v, "Discord bot token")


class DocConfig(BaseModel):
    """Documentation configuration."""

    name: str
    summary: str
    url: str


class ModelConfig(BaseModel):
    """LLM model configuration."""

    base_url: str = "https://openrouter.ai/api/v1"
    name: str
    api_key: str
    max_tokens: int = 4096
    temperature: float = 0.7

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """Validate that api_key doesn't contain unexpanded environment variables."""
        return _validate_no_unexpanded_vars(v, "API key")


class Config(BaseModel):
    """Main configuration."""

    bot: BotConfig
    docs: list[DocConfig]
    model: ModelConfig


def _expand_env_in_dict(d: dict) -> dict:
    """Recursively expand environment variables in dict values."""
    result = {}
    for key, value in d.items():
        if isinstance(value, str):
            result[key] = expand_env_vars(value)
        elif isinstance(value, dict):
            result[key] = _expand_env_in_dict(value)
        elif isinstance(value, list):
            result[key] = [
                _expand_env_in_dict(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            result[key] = value
    return result


def load_config(path: Path) -> Config:
    """Load configuration from a YAML file."""
    with path.open() as f:
        data = yaml.safe_load(f)

    # Expand environment variables
    data = _expand_env_in_dict(data)

    # Transform docs list format from YAML
    docs = []
    for doc in data.get("docs", []):
        if isinstance(doc, dict):
            for name, details in doc.items():
                if isinstance(details, dict):
                    docs.append(
                        DocConfig(
                            name=name,
                            summary=details.get("summary", ""),
                            url=details.get("url", ""),
                        )
                    )
                else:
                    docs.append(DocConfig(name=name, summary=str(details), url=""))

    return Config(
        bot=BotConfig(**data.get("bot", {})),
        docs=docs,
        model=ModelConfig(**data.get("model", {})),
    )
