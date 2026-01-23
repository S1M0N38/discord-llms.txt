"""Configuration loading and validation."""

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel


class BotConfig(BaseModel):
    """Discord bot configuration."""

    name: str
    token: str
    channels: list[int]  # Empty list = all channels allowed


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


def load_config(path: Path) -> Config:
    """Load configuration from a YAML file."""
    with path.open() as f:
        data: dict[str, Any] = yaml.safe_load(f)

    # Transform docs list format from YAML
    docs: list[DocConfig] = []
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
