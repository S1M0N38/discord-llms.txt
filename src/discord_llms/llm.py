"""LLM client for OpenRouter API with tool calling support."""

import json
from dataclasses import dataclass
from typing import Any

import httpx

from discord_llms.config import Config, DocConfig
from discord_llms.types import ChatMessage

SELECT_DOCS_TOOL = {
    "type": "function",
    "function": {
        "name": "select_docs",
        "description": "Select which documentation sources are relevant to answer the user's question",
        "parameters": {
            "type": "object",
            "properties": {
                "docs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of documentation names to include in the context",
                }
            },
            "required": ["docs"],
        },
    },
}


@dataclass
class LLMResponse:
    """Response from the LLM."""

    content: str
    thinking: str | None = None
    tool_call: dict[str, Any] | None = None


class LLMClient:
    """Client for interacting with the LLM via OpenRouter API."""

    def __init__(self, config: Config) -> None:
        self.config: Config = config
        self.http_client: httpx.AsyncClient = httpx.AsyncClient(timeout=120.0)

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.http_client.aclose()

    def _build_docs_context(self) -> str:
        """Build the documentation context for the system prompt."""
        parts: list[str] = ["Here are some docs that user can ask about:\n"]
        for i, doc in enumerate(self.config.docs, 1):
            parts.append(f"""<docs-{i}>
  <docs-name>{doc.name}</docs-name>
  <docs-summary>{doc.summary}</docs-summary>
</docs-{i}>""")
        return "\n".join(parts)

    def _get_system_prompt_for_doc_selection(self) -> str:
        """Get the system prompt for document selection."""
        docs_context = self._build_docs_context()
        return f"""You are a helpful documentation assistant. Your job is to help users find answers in project documentation.

{docs_context}

When a user asks a question:
1. Think about which documentation sources would be most relevant to answer their question
2. Use the select_docs tool to select the relevant documentation sources
3. You may select multiple docs if the question spans multiple topics

Always use the select_docs tool to indicate which documentation to load."""

    def _get_system_prompt_for_answering(self, docs_content: dict[str, str]) -> str:
        """Get the system prompt for answering with loaded docs."""
        docs_parts: list[str] = []
        for name, content in docs_content.items():
            docs_parts.append(f"""<documentation name="{name}">
{content}
</documentation>""")

        docs_str = "\n\n".join(docs_parts)

        return f"""You are a helpful documentation assistant. Answer the user's question based on the documentation provided below.

{docs_str}

Guidelines:
- Be concise and helpful
- Reference specific parts of the documentation when relevant
- If the documentation doesn't contain the answer, say so clearly
- Use code examples from the docs when appropriate"""

    async def _call_api(
        self,
        messages: list[ChatMessage],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Make a call to the OpenRouter API."""
        payload: dict[str, Any] = {
            "model": self.config.model.name,
            "messages": messages,
            "max_tokens": self.config.model.max_tokens,
            "temperature": self.config.model.temperature,
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        response = await self.http_client.post(
            f"{self.config.model.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.config.model.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        response.raise_for_status()
        return response.json()

    async def select_docs(self, user_question: str) -> list[str]:
        """Use the LLM to select relevant docs for the user's question."""
        messages: list[ChatMessage] = [
            {"role": "system", "content": self._get_system_prompt_for_doc_selection()},
            {"role": "user", "content": user_question},
        ]

        result = await self._call_api(messages, tools=[SELECT_DOCS_TOOL])

        choice = result.get("choices", [{}])[0]
        message = choice.get("message", {})

        # Check for tool calls
        tool_calls = message.get("tool_calls", [])
        for tool_call in tool_calls:
            if tool_call.get("function", {}).get("name") == "select_docs":
                args: dict[str, Any] = json.loads(tool_call["function"]["arguments"])
                return args.get("docs", [])

        # Fallback: return all docs if no tool call
        return [doc.name for doc in self.config.docs]

    async def answer_question(
        self,
        messages: list[ChatMessage],
        docs_content: dict[str, str],
    ) -> LLMResponse:
        """Answer a question with the loaded documentation context."""
        system_prompt = self._get_system_prompt_for_answering(docs_content)

        api_messages: list[ChatMessage] = [
            {"role": "system", "content": system_prompt},
            *messages,
        ]

        result = await self._call_api(api_messages)

        choice = result.get("choices", [{}])[0]
        message = choice.get("message", {})
        content = message.get("content", "")

        return LLMResponse(content=content)

    def get_doc_by_name(self, name: str) -> DocConfig | None:
        """Get a document config by name."""
        for doc in self.config.docs:
            if doc.name.lower() == name.lower():
                return doc
        return None

    async def fetch_doc_content(self, doc: DocConfig) -> str:
        """Fetch the content of a document from its URL."""
        try:
            response = await self.http_client.get(doc.url)
            response.raise_for_status()
            return response.text
        except httpx.HTTPError as e:
            return f"Error fetching documentation: {e}"
