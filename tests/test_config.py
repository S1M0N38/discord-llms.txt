"""Tests for configuration loading."""

import os
import tempfile
from pathlib import Path

from discord_llms.config import load_config


def test_load_config():
    """Test loading configuration from YAML."""
    config_content = """
bot:
  name: test-bot
  token: test-token

docs:
  - test-doc:
      summary: Test documentation summary
      url: https://example.com/docs.txt

model:
  name: test-model
  api_key: test-key
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(config_content)
        f.flush()

        config = load_config(Path(f.name))

        assert config.bot.name == "test-bot"
        assert config.bot.token == "test-token"
        assert len(config.docs) == 1
        assert config.docs[0].name == "test-doc"
        assert config.docs[0].summary == "Test documentation summary"
        assert config.docs[0].url == "https://example.com/docs.txt"
        assert config.model.name == "test-model"
        assert config.model.api_key == "test-key"
        assert config.model.base_url == "https://openrouter.ai/api/v1"

    os.unlink(f.name)
