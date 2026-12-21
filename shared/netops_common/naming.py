"""SLIM naming: criterion/netops[-pairNN]/<agent>[/<instance>].

Every agent, A2A card and test builds names here so a mismatch between a
card and the SLIM route cannot happen by typo.
"""

from __future__ import annotations

import re

from .contract import agent_names, load_contract

_PAIR_RE = re.compile(r"^pair\d{2}$")
_INSTANCE_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def pair_id(n: int) -> str:
    c = load_contract()
    total = c["environment"]["pairs"] + c["environment"]["spare_pairs"]
    if not 1 <= n <= total:
        raise ValueError(f"pair number {n} outside 1..{total}")
    return c["environment"]["pair_id_format"].format(n=n)


def slim_name(agent: str, pair: str | None = None, instance: str | None = None) -> str:
    c = load_contract()
    if agent not in agent_names(c, include_disabled=True):
        raise ValueError(f"unknown agent '{agent}', not in interfaces/contract.yaml")
    org, ns = c["slim"]["org"], c["slim"]["namespace"]
    if c["slim"]["per_pair_namespace"]:
        if pair is None:
            raise ValueError("pair is required when slim.per_pair_namespace is true")
        if not _PAIR_RE.match(pair):
            raise ValueError(f"bad pair id '{pair}', expected pairNN")
        ns = f"{ns}-{pair}"
    name = f"{org}/{ns}/{agent}"
    if instance is None:
        return name
    if not _INSTANCE_RE.match(instance):
        raise ValueError(f"bad instance '{instance}', expected lowercase alphanumeric or dashes")
    return f"{name}/{instance}"


def parse_slim_name(name: str) -> dict[str, str | None]:
    """org/namespace/agent, with an optional fourth instance part."""
    parts = name.split("/")
    if len(parts) not in (3, 4):
        raise ValueError(f"SLIM name must have 3 or 4 parts: {name}")
    org, ns, agent = parts[:3]
    instance = parts[3] if len(parts) == 4 else None
    pair = ns.split("-", 1)[1] if "-" in ns else None
    return {"org": org, "namespace": ns, "agent": agent, "pair": pair, "instance": instance}
