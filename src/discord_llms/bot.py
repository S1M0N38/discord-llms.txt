"""Discord bot implementation."""

import logging

import discord

from discord_llms.config import Config
from discord_llms.llm import LLMClient

logger = logging.getLogger("discord_llms")


class DocsBot(discord.Client):
    """Discord bot for documentation assistance."""

    def __init__(self, config: Config) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        super().__init__(intents=intents)

        self.config = config
        self.llm = LLMClient(config)
        # Track active threads and their conversation history
        # thread_id -> {"docs": dict[str, str], "messages": list[dict]}
        self.thread_contexts: dict[int, dict] = {}

    async def close(self) -> None:
        """Close the bot and cleanup resources."""
        await self.llm.close()
        await super().close()

    async def on_ready(self) -> None:
        """Called when the bot is ready."""
        if self.user:
            logger.info(f"Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"Loaded {len(self.config.docs)} documentation sources")

    async def on_message(self, message: discord.Message) -> None:
        """Handle incoming messages."""
        # Ignore messages from the bot itself
        if message.author == self.user:
            return

        # Check if this is a thread we're tracking
        if isinstance(message.channel, discord.Thread):
            if message.channel.id in self.thread_contexts:
                await self._handle_thread_message(message)
                return

        # Channel filtering for mentions
        # If channels list is specified and non-empty, check if current channel is allowed
        if (
            self.config.bot.channels
            and message.channel.id not in self.config.bot.channels
        ):
            # Silently ignore - bot is not configured for this channel
            return

        # Check if the bot is mentioned in a non-thread channel
        if self.user in message.mentions:
            await self._handle_mention(message)

    async def _handle_mention(self, message: discord.Message) -> None:
        """Handle when the bot is mentioned in a channel."""
        # Remove the mention from the message content
        content = message.content
        for mention in message.mentions:
            content = content.replace(f"<@{mention.id}>", "").strip()
            content = content.replace(f"<@!{mention.id}>", "").strip()

        if not content:
            await message.reply(
                "Please include a question! Mention me with your question about the documentation."
            )
            return

        # Create a thread for this conversation
        thread = await message.create_thread(
            name=f"Q: {content[:50]}..." if len(content) > 50 else f"Q: {content}",
            auto_archive_duration=60,
        )

        # Send initial thinking message
        thinking_msg = await thread.send("Let me find the relevant documentation...")

        # Use LLM to select relevant docs
        selected_doc_names = await self.llm.select_docs(content)

        # Fetch the selected docs
        docs_content: dict[str, str] = {}
        for doc_name in selected_doc_names:
            doc = self.llm.get_doc_by_name(doc_name)
            if doc:
                doc_content = await self.llm.fetch_doc_content(doc)
                docs_content[doc_name] = doc_content

        if not docs_content:
            await thinking_msg.edit(
                content="I couldn't find any relevant documentation for your question. "
                "Please try rephrasing or ask about a different topic."
            )
            return

        # Update thinking message
        doc_list = ", ".join(docs_content.keys())
        await thinking_msg.edit(
            content=f"Found relevant docs: **{doc_list}**\n\nGenerating answer..."
        )

        # Initialize thread context
        self.thread_contexts[thread.id] = {
            "docs": docs_content,
            "messages": [{"role": "user", "content": content}],
        }

        # Get answer from LLM
        response = await self.llm.answer_question(
            messages=[{"role": "user", "content": content}],
            docs_content=docs_content,
        )

        # Store assistant response in history
        self.thread_contexts[thread.id]["messages"].append(
            {"role": "assistant", "content": response.content}
        )

        # Send the response (split if too long)
        await self._send_long_message(thread, response.content)

        # Delete the thinking message
        await thinking_msg.delete()

    async def _handle_thread_message(self, message: discord.Message) -> None:
        """Handle a message in an active thread."""
        thread = message.channel
        context = self.thread_contexts.get(thread.id)

        if not context:
            return

        content = message.content

        # Add user message to history
        context["messages"].append({"role": "user", "content": content})

        # Send typing indicator
        async with thread.typing():
            # Get answer from LLM with full conversation history
            response = await self.llm.answer_question(
                messages=context["messages"],
                docs_content=context["docs"],
            )

        # Store assistant response in history
        context["messages"].append({"role": "assistant", "content": response.content})

        # Send the response
        await self._send_long_message(thread, response.content)

    async def _send_long_message(
        self, channel: discord.abc.Messageable, content: str
    ) -> None:
        """Send a message, splitting if it exceeds Discord's limit."""
        max_length = 2000

        if len(content) <= max_length:
            await channel.send(content)
            return

        # Split by paragraphs first, then by sentences if needed
        chunks = []
        current_chunk = ""

        paragraphs = content.split("\n\n")
        for para in paragraphs:
            if len(current_chunk) + len(para) + 2 <= max_length:
                if current_chunk:
                    current_chunk += "\n\n" + para
                else:
                    current_chunk = para
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                # Handle paragraph longer than max_length
                if len(para) > max_length:
                    words = para.split(" ")
                    current_chunk = ""
                    for word in words:
                        if len(current_chunk) + len(word) + 1 <= max_length:
                            if current_chunk:
                                current_chunk += " " + word
                            else:
                                current_chunk = word
                        else:
                            if current_chunk:
                                chunks.append(current_chunk)
                            current_chunk = word
                else:
                    current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        for chunk in chunks:
            await channel.send(chunk)


async def run_bot(config: Config) -> None:
    """Run the Discord bot."""
    bot = DocsBot(config)
    try:
        await bot.start(config.bot.token)
    finally:
        await bot.close()
