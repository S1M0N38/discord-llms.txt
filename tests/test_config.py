"""Tests for configuration loading."""

import os
import tempfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from discord_llms.config import expand_env_vars, load_config


def test_expand_env_vars():
    """Test environment variable expansion."""
    os.environ["TEST_VAR"] = "test_value"
    assert expand_env_vars("${TEST_VAR}") == "test_value"
    assert expand_env_vars("prefix_${TEST_VAR}_suffix") == "prefix_test_value_suffix"
    assert expand_env_vars("${NONEXISTENT_VAR}") == "${NONEXISTENT_VAR}"
    del os.environ["TEST_VAR"]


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


def test_load_config_with_env_vars():
    """Test loading configuration with environment variables."""
    os.environ["TEST_TOKEN"] = "env-token"
    os.environ["TEST_API_KEY"] = "env-api-key"

    config_content = """
bot:
  name: test-bot
  token: ${TEST_TOKEN}

docs:
  - test-doc:
      summary: Test summary
      url: https://example.com/docs.txt

model:
  name: test-model
  api_key: ${TEST_API_KEY}
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(config_content)
        f.flush()

        config = load_config(Path(f.name))

        assert config.bot.token == "env-token"
        assert config.model.api_key == "env-api-key"

    os.unlink(f.name)
    del os.environ["TEST_TOKEN"]
    del os.environ["TEST_API_KEY"]


def test_load_config_with_unexpanded_bot_token():
    """Test that unexpanded bot token raises a validation error."""
    config_content = """
bot:
  name: test-bot
  token: ${MISSING_TOKEN}

docs:
  - test-doc:
      summary: Test summary
      url: https://example.com/docs.txt

model:
  name: test-model
  api_key: test-key
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(config_content)
        f.flush()

        with pytest.raises(ValidationError) as exc_info:
            load_config(Path(f.name))

        error_msg = str(exc_info.value)
        assert "unexpanded environment variable" in error_msg.lower()
        assert "${MISSING_TOKEN}" in error_msg

    os.unlink(f.name)


def test_load_config_with_unexpanded_api_key():
    """Test that unexpanded API key raises a validation error."""
    config_content = """
bot:
  name: test-bot
  token: test-token

docs:
  - test-doc:
      summary: Test summary
      url: https://example.com/docs.txt

model:
  name: test-model
  api_key: ${MISSING_API_KEY}
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(config_content)
        f.flush()

        with pytest.raises(ValidationError) as exc_info:
            load_config(Path(f.name))

        error_msg = str(exc_info.value)
        assert "unexpanded environment variable" in error_msg.lower()
        assert "${MISSING_API_KEY}" in error_msg

    os.unlink(f.name)


def test_load_config_with_multiple_unexpanded_vars():
    """Test that multiple unexpanded vars are caught."""
    config_content = """
bot:
  name: test-bot
  token: ${MISSING_TOKEN}

docs:
  - test-doc:
      summary: Test summary
      url: https://example.com/docs.txt

model:
  name: test-model
  api_key: ${MISSING_API_KEY}
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(config_content)
        f.flush()

        with pytest.raises(ValidationError) as exc_info:
            load_config(Path(f.name))

        # Should catch the first validation error (bot.token)
        error_msg = str(exc_info.value)
        assert "unexpanded environment variable" in error_msg.lower()

    os.unlink(f.name)


def test_load_config_with_unexpanded_var_in_middle():
    """Test that unexpanded vars anywhere in value are detected."""
    config_content = """
bot:
  name: test-bot
  token: prefix-${MISSING_TOKEN}-suffix

docs:
  - test-doc:
      summary: Test summary
      url: https://example.com/docs.txt

model:
  name: test-model
  api_key: test-key
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        f.write(config_content)
        f.flush()

        with pytest.raises(ValidationError) as exc_info:
            load_config(Path(f.name))

        error_msg = str(exc_info.value)
        assert "unexpanded environment variable" in error_msg.lower()
        assert "prefix-${MISSING_TOKEN}-suffix" in error_msg

    os.unlink(f.name)
