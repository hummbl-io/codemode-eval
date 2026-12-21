"""Token-budget analysis for code-orchestration vs schema-dump tool calling.

Quantifies the core Code Mode claim: describing tools as JSON schemas grows
linearly with tool count, while a single "write code" tool (plus on-demand
search/describe) is a near-constant baseline.
"""

from __future__ import annotations

import json
import sys
from typing import Any

CHARS_PER_TOKEN = 4
CODEMODE_FIXED_TOKENS = 1000  # search + execute constant baseline


def estimate_tokens(text: str) -> int:
    """Crude deterministic token estimate (~4 chars/token)."""
    return max(1, (len(text) + CHARS_PER_TOKEN - 1) // CHARS_PER_TOKEN)


def schema_dump_tokens(tools: list[dict[str, Any]]) -> int:
    """Token cost of dumping every tool's JSON schema into context."""
    return estimate_tokens(
        json.dumps(tools, allow_nan=False, sort_keys=True, separators=(",", ":"))
    )


def codemode_tokens() -> int:
    """Token cost of the code-orchestration approach (fixed baseline)."""
    return CODEMODE_FIXED_TOKENS


def reduction_ratio(
    dump_tokens: int, code_tokens: int = CODEMODE_FIXED_TOKENS
) -> float:
    """Fraction of tokens saved by code orchestration over schema dump."""
    if dump_tokens <= 0:
        return 0.0
    return (dump_tokens - code_tokens) / dump_tokens


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def load_tools(path: str) -> list[dict[str, Any]]:
    """Read a JSON array of objects from a file or standard input."""
    if path == "-":
        # Do not inherit the terminal locale or surrogateescape for JSON input.
        raw = sys.stdin.buffer.read().decode("utf-8")
        tools = json.loads(raw, object_pairs_hook=_unique_fields)
    else:
        with open(path, encoding="utf-8") as fh:
            tools = json.load(fh, object_pairs_hook=_unique_fields)
    if not isinstance(tools, list) or not all(isinstance(t, dict) for t in tools):
        raise ValueError("expected a JSON array of objects")
    return tools
