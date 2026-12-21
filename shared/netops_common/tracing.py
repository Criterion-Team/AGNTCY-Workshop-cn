"""Trace context and redaction shared by every hop (WP 14).

The Observe SDK wiring lands in WP 14. Until then this module fixes the
field names and the redaction rule so agents and MCP servers emit the same
shape from day one.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from fnmatch import fnmatch
from typing import Any

from .contract import load_contract

REDACTED = "***"


def trace_fields() -> list[str]:
    return list(load_contract()["observability"]["trace_fields"])


def new_context(pair_id: str, lab_id: str, agent_name: str) -> dict[str, str]:
    return {
        "trace_id": uuid.uuid4().hex,
        "session_id": uuid.uuid4().hex,
        "pair_id": pair_id,
        "lab_id": lab_id,
        "agent_name": agent_name,
    }


def to_a2a_metadata(ctx: Mapping[str, Any]) -> dict[str, Any]:
    """Only contract fields travel in A2A message metadata."""
    allowed = set(trace_fields())
    return {"netops.trace": {k: v for k, v in ctx.items() if k in allowed}}


def from_a2a_metadata(metadata: Mapping[str, Any] | None, agent_name: str) -> dict[str, Any]:
    ctx = dict((metadata or {}).get("netops.trace", {}))
    if "trace_id" not in ctx:
        raise ValueError("A2A message carried no trace_id; caller must propagate context")
    ctx["agent_name"] = agent_name
    return ctx


def _patterns() -> tuple[list[str], list[str]]:
    obs = load_contract()["observability"]
    return (
        [p.lower() for p in obs["redact_key_patterns"]],
        [p.lower() for p in obs["redact_value_patterns"]],
    )


def key_is_secret(key: Any, key_patterns: list[str] | None = None) -> bool:
    """True when a key, flat OTel attribute keys included, looks like a secret."""
    pats = key_patterns if key_patterns is not None else _patterns()[0]
    k = str(key).lower()
    return any(fnmatch(k, p) for p in pats)


def value_is_secret(value: Any, value_patterns: list[str] | None = None) -> bool:
    """True when a value carries a credential, whatever its key is called."""
    if not isinstance(value, str):
        return False
    pats = value_patterns if value_patterns is not None else _patterns()[1]
    v = value.lower()
    return any(p in v for p in pats)


def _walk(data: Any, key_patterns: list[str], value_patterns: list[str]) -> Any:
    if isinstance(data, Mapping):
        return {
            k: (
                REDACTED
                if key_is_secret(k, key_patterns)
                else _walk(v, key_patterns, value_patterns)
            )
            for k, v in data.items()
        }
    if isinstance(data, (list, tuple)):
        walked = [_walk(v, key_patterns, value_patterns) for v in data]
        return tuple(walked) if isinstance(data, tuple) else walked
    if isinstance(data, str) and value_is_secret(data, value_patterns):
        return REDACTED
    return data


def redact(data: Any) -> Any:
    """Mask secrets before anything leaves the process.

    Masks by key pattern (`*token*`, flat OTel keys included) and by value
    pattern (`Bearer `, `JSESSIONID=`). Walks maps, lists and tuples; tuples
    come back as tuples so OTel attribute pairs keep their shape.
    """
    key_patterns, value_patterns = _patterns()
    return _walk(data, key_patterns, value_patterns)
