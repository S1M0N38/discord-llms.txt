# discord-llms

A Discord bot that uses LLMs to help users with project documentation. Point it at `llms.txt` files and let users ask questions in Discord threads.

## Features

- **Thread-based conversations**: Each question starts a new thread for focused discussion
- **Smart document selection**: LLM automatically selects relevant documentation for each question
- **Multi-doc support**: Configure multiple documentation sources with summaries
- **OpenAI-compatible API support**: Use any OpenAI-compatible provider (OpenRouter, OpenAI, Anthropic, local LLMs, etc.)
- **Tool calling**: Uses LLM tool calling to intelligently select documentation

## How it works

1. User mentions the bot with a question: `@docs-bot How do I use tool calling?`
1. Bot creates a new thread for the conversation
1. LLM analyzes the question and selects relevant documentation using tool calling
1. Bot fetches the selected `llms.txt` files
1. LLM answers the question using the documentation context
1. Follow-up questions in the thread continue the conversation

## Installation

```bash
# Using uv (recommended)
uv pip install discord-llms

# Or from source
git clone https://github.com/S1M0N38/discord-llms.txt
cd discord-llms.txt
uv sync
```

## Configuration

Create your configuration file from the example:

```bash
cp config/config.example.yaml config/config.yaml
```

Then edit `config/config.yaml` with your credentials:

```yaml
bot:
  name: docs-helper
  token: YOUR_DISCORD_BOT_TOKEN_HERE  # Get from Discord Developer Portal

docs:
  - anthropic-sdk:
      summary: |
        The Anthropic SDK documentation. Covers installation, authentication,
        making API calls, streaming responses, tool use, and error handling.
      url: https://raw.githubusercontent.com/anthropics/anthropic-sdk-python/main/llms.txt

  - pydantic:
      summary: |
        Pydantic documentation for data validation using Python type hints.
      url: https://raw.githubusercontent.com/pydantic/pydantic/main/llms.txt

model:
  base_url: https://openrouter.ai/api/v1  # Any OpenAI-compatible API endpoint
  name: anthropic/claude-sonnet-4          # Provider-specific model name
  api_key: YOUR_API_KEY_HERE               # Get from your API provider
  max_tokens: 4096
  temperature: 0.7
```

**Note**: Config files in `config/*.yaml` are automatically gitignored to protect your secrets. See `config/config.example.yaml` for comprehensive comments and examples of different API providers (OpenAI, Anthropic, local LLMs, etc.).

## Usage

```bash
# Run with default config file (config/config.yaml)
discord-llms

# Or specify a custom config file
discord-llms --config path/to/your-config.yaml
```

## Discord Bot Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
1. Create a new application
1. Go to "Bot" section and create a bot
1. Enable "Message Content Intent" under Privileged Gateway Intents
1. Copy the bot token and add it to `config/config.yaml` under `bot.token`
1. Go to "OAuth2" > "URL Generator"
1. Select scopes: `bot`
1. Select permissions: `Send Messages`, `Create Public Threads`, `Send Messages in Threads`, `Read Message History`
1. Use the generated URL to invite the bot to your server

## Development

```bash
# Install all dependencies
make install

# Run quality checks
make all

# Run tests
make test
```
