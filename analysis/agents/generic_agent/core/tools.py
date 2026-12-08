"""Typed Tool, ToolResult, and ToolRegistry abstractions for SModel agents."""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

# generic_agent/core/tools.py → parents[4] is the repo root (…/panMP_whales).
REPO_ROOT = Path(__file__).resolve().parents[4]


@dataclass
class ToolResult:
    """Structured result returned by every agent tool."""

    tool: str
    ok: bool
    returncode: int = 0
    command: list[str] = field(default_factory=list)
    data: dict[str, Any] = field(default_factory=dict)
    stdout_tail: str = ""
    stderr_tail: str = ""
    elapsed_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "ok": self.ok,
            "returncode": self.returncode,
            "command": self.command,
            "data": self.data,
            "stdout_tail": self.stdout_tail,
            "stderr_tail": self.stderr_tail,
            "elapsed_s": round(self.elapsed_s, 3),
        }


@dataclass
class Tool:
    """A single callable tool with a JSON Schema for LLM tool-calling."""

    name: str
    description: str
    input_schema: dict[str, Any]
    fn: Callable[[dict[str, Any]], ToolResult]
    build_cmd: Callable[[dict[str, Any]], list[str]] | None = None

    def to_anthropic_tool(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }

    def to_openai_tool(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.input_schema,
            },
        }


class ToolRegistry:
    """Registry of named tools with schema export and validated dispatch."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        self._tools.pop(name, None)

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"Unknown tool: {name!r}. Available: {sorted(self._tools)}")
        return self._tools[name]

    def names(self) -> list[str]:
        return sorted(self._tools)

    def anthropic_schemas(self) -> list[dict[str, Any]]:
        return [self._tools[n].to_anthropic_tool() for n in self.names()]

    def openai_schemas(self) -> list[dict[str, Any]]:
        return [self._tools[n].to_openai_tool() for n in self.names()]

    def call(self, name: str, params: dict[str, Any] | None = None) -> ToolResult:
        tool = self.get(name)
        params = dict(params or {})
        required = tool.input_schema.get("required", [])
        missing = [k for k in required if k not in params or params[k] is None]
        if missing:
            return ToolResult(
                tool=name,
                ok=False,
                returncode=2,
                stderr_tail=f"Missing required parameters: {missing}",
            )
        return tool.fn(params)


def run_cli(
    tool_name: str,
    cmd: list[str],
    *,
    cwd: Path | None = None,
    timeout_s: float | None = None,
    parse_output: Callable[[str, str], dict[str, Any]] | None = None,
    tail_chars: int = 2000,
) -> ToolResult:
    """Run a CLI command safely (no shell=True) and return a structured ToolResult."""
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd or REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        elapsed = time.monotonic() - t0
        data = parse_output(proc.stdout, proc.stderr) if parse_output else {}
        return ToolResult(
            tool=tool_name,
            ok=(proc.returncode == 0),
            returncode=proc.returncode,
            command=cmd,
            data=data,
            stdout_tail=proc.stdout[-tail_chars:],
            stderr_tail=proc.stderr[-tail_chars:],
            elapsed_s=elapsed,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.monotonic() - t0
        return ToolResult(
            tool=tool_name,
            ok=False,
            returncode=124,
            command=cmd,
            stderr_tail=f"Timed out after {timeout_s}s: {exc}",
            elapsed_s=elapsed,
        )
    except OSError as exc:
        elapsed = time.monotonic() - t0
        return ToolResult(
            tool=tool_name,
            ok=False,
            returncode=127,
            command=cmd,
            stderr_tail=str(exc),
            elapsed_s=elapsed,
        )
