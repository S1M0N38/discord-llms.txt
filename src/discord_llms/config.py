"""Configuration loading and validation."""

import os
import re
from pathlib import Path

import yaml
from pydantic import BaseModel


def expand_env_vars(value: str) -> str:
    """Expand environment variables in a string."""
    pattern = re.compile(r"\$\{([^}]+)\}")

    def replace(match: re.Match[str]) -> str:
        env_var = match.group(1)
        return os.environ.get(env_var, match.group(0))

    return pattern.sub(replace, value)


class BotConfig(BaseModel):
    """Discord bot configuration."""

    name: str
    token: str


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
