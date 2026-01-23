"""Shared type definitions for discord-llms."""

from typing import Literal, TypedDict


class ChatMessage(TypedDict):
    """A chat message in the conversation."""

    role: Literal["system", "user", "assistant"]
    content: str


class ThreadContext(TypedDict):
    """Context for an active conversation thread."""

    docs: dict[str, str]
    messages: list[ChatMessage]


type TextSegment = tuple[Literal["text"], str]
type CodeSegment = tuple[Literal["code"], str, str]
type MessageSegment = TextSegment | CodeSegment
