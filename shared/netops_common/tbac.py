"""Deny-by-default access check, enforced in code before every delegation
or tool call. The model cannot skip it because it never sees it.

Lab 5 replaces the in-memory table with the Identity service policy, but the
call sites stay the same: `check(caller, target)` before acting.
"""

from __future__ import annotations

from dataclasses import dataclass

from .contract import load_contract


@dataclass(frozen=True)
class Decision:
    allowed: bool
    caller: str
    target: str
    reason: str


class AccessDenied(PermissionError):
    def __init__(self, decision: Decision):
        super().__init__(decision.reason)
        self.decision = decision


def check(caller: str, target: str, contract: dict | None = None) -> Decision:
    """target is 'agent:<name>' or 'tool:<server>.<tool>'."""
    c = contract or load_contract()
    policy = c["policy"]
    if not target.startswith(("agent:", "tool:")):
        return Decision(False, caller, target, f"malformed target '{target}'")

    if target.startswith("agent:"):
        name = target[6:]
        spec = c["agents"].get(name)
        if spec is None:
            return Decision(False, caller, target, f"unknown agent '{name}'")
        if not spec.get("enabled", True):
            return Decision(False, caller, target, f"agent '{name}' is disabled in the contract")

    if target.startswith("tool:"):
        server, _, tool = target[5:].partition(".")
        spec = c["mcp_servers"].get(server, {}).get("tools", {}).get(tool)
        if spec and spec.get("human_only"):
            return Decision(False, caller, target, f"{target} is human-only; no agent may call it")

    allowed = target in policy.get("allow", {}).get(caller, [])
    if allowed:
        return Decision(True, caller, target, "allowed by policy")
    return Decision(False, caller, target, f"{caller} is not allowed to call {target} (default {policy['default']})")


def enforce(caller: str, target: str, contract: dict | None = None) -> Decision:
    d = check(caller, target, contract)
    if not d.allowed:
        raise AccessDenied(d)
    return d
