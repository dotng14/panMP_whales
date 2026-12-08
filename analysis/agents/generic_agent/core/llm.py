"""Provider-agnostic LLM adapters for tool-calling agents."""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: Any = None
    stop_reason: str = ""


class LLMAdapter(ABC):
    @abstractmethod
    def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        system: str | None = None,
    ) -> LLMResponse:
        """Return either assistant text or one/more tool calls."""


class MockLLMAdapter(LLMAdapter):
    """Scripted responses for deterministic tests.

    ``script`` is a list of responses. Each item is either:
    - ``{"content": "..."}``
    - ``{"tool_calls": [{"name": "...", "arguments": {...}}]}``
    """

    def __init__(self, script: list[dict[str, Any]] | None = None) -> None:
        self.script = list(script or [])
        self.calls: list[dict[str, Any]] = []
        self._i = 0

    def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        system: str | None = None,
    ) -> LLMResponse:
        self.calls.append({"messages": messages, "tools": tools, "system": system})
        if self._i >= len(self.script):
            return LLMResponse(content="finish: no more scripted steps", stop_reason="end_turn")
        step = self.script[self._i]
        self._i += 1
        if "tool_calls" in step:
            calls = []
            for j, tc in enumerate(step["tool_calls"]):
                calls.append(
                    ToolCall(
                        id=str(tc.get("id") or f"mock_{self._i}_{j}"),
                        name=str(tc["name"]),
                        arguments=dict(tc.get("arguments") or {}),
                    )
                )
            return LLMResponse(content=step.get("content"), tool_calls=calls, raw=step, stop_reason="tool_use")
        return LLMResponse(content=str(step.get("content") or ""), raw=step, stop_reason="end_turn")


# 5-minute ephemeral cache. A 1-hour TTL needs a newer API version and costs
# twice the base input price on a write; this prefix is small, so a miss is cheap.
_CACHE_CONTROL = {"type": "ephemeral"}


def _with_cache_breakpoint(message: dict[str, Any]) -> dict[str, Any]:
    """Copy one message and mark its last block as a cache breakpoint."""
    content = message.get("content")
    if isinstance(content, str):
        return {
            **message,
            "content": [
                {"type": "text", "text": content, "cache_control": dict(_CACHE_CONTROL)}
            ],
        }
    if isinstance(content, list) and content and isinstance(content[-1], dict):
        blocks = [dict(block) if isinstance(block, dict) else block for block in content]
        blocks[-1] = {**blocks[-1], "cache_control": dict(_CACHE_CONTROL)}
        return {**message, "content": blocks}
    return dict(message)


def cache_stable_prefix(
    system: str | None,
    tools: list[dict[str, Any]],
    messages: list[dict[str, Any]],
) -> tuple[Any, list[dict[str, Any]], list[dict[str, Any]]]:
    """Cache tools, the system prompt, and the first message.

    That prefix does not change when later tool results are compacted. Caching
    the whole transcript would miss every step, and a cache write of the edited
    transcript costs more than sending the shortened one uncached. Haiku 4.5
    only caches a prefix of at least 4096 tokens; a shorter prefix is billed as
    ordinary input.
    """
    cached_tools = [dict(tool) for tool in tools]
    cached_messages = list(messages)
    if cached_messages:
        cached_messages[0] = _with_cache_breakpoint(cached_messages[0])
        return system, cached_tools, cached_messages
    if system:
        cached_system: Any = [
            {"type": "text", "text": system, "cache_control": dict(_CACHE_CONTROL)}
        ]
        return cached_system, cached_tools, cached_messages
    if cached_tools:
        cached_tools[-1]["cache_control"] = dict(_CACHE_CONTROL)
    return system, cached_tools, cached_messages


class AnthropicAdapter(LLMAdapter):
    """Anthropic Messages API via stdlib urllib (avoids broken httpx2 decompress in some envs)."""

    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        self.model = model or os.environ.get("AGENT_MODEL", "claude-sonnet-4-5-20250929")
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        self.api_url = os.environ.get("ANTHROPIC_API_URL", "https://api.anthropic.com/v1/messages")
        self.api_version = os.environ.get("ANTHROPIC_VERSION", "2023-06-01")

    def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        system: str | None = None,
    ) -> LLMResponse:
        import urllib.error
        import urllib.request

        cached_system, cached_tools, cached_messages = cache_stable_prefix(
            system, tools, messages
        )
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": cached_messages,
        }
        if cached_tools:
            payload["tools"] = cached_tools
        if cached_system:
            payload["system"] = cached_system
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.api_url,
            data=body,
            method="POST",
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": self.api_version,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Anthropic HTTP {exc.code}: {detail[:1000]}") from exc

        content_text_parts: list[str] = []
        tool_calls: list[ToolCall] = []
        for block in raw.get("content") or []:
            btype = block.get("type")
            if btype == "text":
                content_text_parts.append(str(block.get("text") or ""))
            elif btype == "tool_use":
                tool_calls.append(
                    ToolCall(
                        id=str(block.get("id") or ""),
                        name=str(block.get("name") or ""),
                        arguments=dict(block.get("input") or {}),
                    )
                )
        return LLMResponse(
            content="\n".join(content_text_parts) if content_text_parts else None,
            tool_calls=tool_calls,
            raw=raw,
            stop_reason=str(raw.get("stop_reason") or ""),
        )


class OpenAIAdapter(LLMAdapter):
    def __init__(self, model: str | None = None, api_key: str | None = None) -> None:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise ImportError(
                "Install the agent extras: pip install -e '.[agent]' (needs the openai package)."
            ) from exc
        self.model = model or os.environ.get("AGENT_MODEL", "gpt-4.1")
        self.client = OpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY"))

    def complete_with_tools(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        *,
        system: str | None = None,
    ) -> LLMResponse:
        oai_messages = list(messages)
        if system:
            oai_messages = [{"role": "system", "content": system}, *oai_messages]
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=oai_messages,
            tools=tools,
        )
        msg = resp.choices[0].message
        tool_calls: list[ToolCall] = []
        for tc in msg.tool_calls or []:
            args = tc.function.arguments
            if isinstance(args, str):
                args = json.loads(args or "{}")
            tool_calls.append(ToolCall(id=tc.id, name=tc.function.name, arguments=dict(args or {})))
        return LLMResponse(
            content=msg.content,
            tool_calls=tool_calls,
            raw=resp,
            stop_reason=str(resp.choices[0].finish_reason or ""),
        )


def make_llm_adapter(provider: str | None = None, model: str | None = None) -> LLMAdapter:
    provider = (provider or os.environ.get("AGENT_PROVIDER") or "anthropic").lower()
    if provider == "anthropic":
        return AnthropicAdapter(model=model)
    if provider == "openai":
        return OpenAIAdapter(model=model)
    if provider == "mock":
        return MockLLMAdapter()
    raise ValueError(f"Unknown AGENT_PROVIDER / provider: {provider!r}")
