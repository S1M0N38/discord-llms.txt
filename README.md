# discord-llms

A Discord bot that uses LLMs to help users with project documentation. Point it at `llms.txt` files and let users ask questions in Discord threads.

## Features

- **Thread-based conversations**: Each question starts a new thread for focused discussion
- **Smart document selection**: LLM automatically selects relevant documentation for each question
- **Multi-doc support**: Configure multiple documentation sources with summaries
- **OpenRouter integration**: Use any LLM available on OpenRouter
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

Create a `config.yaml` file:

```yaml
bot:
  name: docs-helper
  token: your-discord-bot-token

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
  base_url: https://openrouter.ai/api/v1
  name: anthropic/claude-sonnet-4
  api_key: your-openrouter-api-key
  max_tokens: 4096
  temperature: 0.7
```

See `config.example.yaml` for a complete example.

## Usage

```bash
discord-llms config.yaml
```

## Discord Bot Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
1. Create a new application
1. Go to "Bot" section and create a bot
1. Enable "Message Content Intent" under Privileged Gateway Intents
1. Copy the bot token to your config
1. Go to "OAuth2" > "URL Generator"
1. Select scopes: `bot`
1. Select permissions: `Send Messages`, `Create Public Threads`, `Send Messages in Threads`, `Read Message History`
1. Use the generated URL to invite the bot to your server

## Environment Variables

You can use environment variable references in your config:

```yaml
bot:
  token: ${DISCORD_BOT_TOKEN}

model:
  api_key: ${OPENROUTER_API_KEY}
```

Then set the environment variables before running:

```bash
export DISCORD_BOT_TOKEN="your-token"
export OPENROUTER_API_KEY="your-key"
discord-llms config.yaml
```

## Development

```bash
# Install all dependencies
make install

# Run quality checks
make all

# Run tests
make test
```
