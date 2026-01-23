"""CLI entry point for discord-llms."""

import argparse
import asyncio
import sys
from pathlib import Path

from discord_llms.bot import run_bot
from discord_llms.config import load_config


def main() -> None:
    """Main entry point for the discord-llms CLI."""
    parser = argparse.ArgumentParser(
        prog="discord-llms",
        description="Discord bot that uses LLMs to help users with documentation",
    )
    parser.add_argument(
        "config",
        type=Path,
        help="Path to the YAML configuration file",
    )

    args = parser.parse_args()

    if not args.config.exists():
        print(f"Error: Config file not found: {args.config}", file=sys.stderr)
        sys.exit(1)

    config = load_config(args.config)
    asyncio.run(run_bot(config))
