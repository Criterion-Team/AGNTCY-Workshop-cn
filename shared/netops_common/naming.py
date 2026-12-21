"""SLIM naming: criterion/netops[-pairNN]/<agent>[-<instance>].

A SLIM routable name has exactly three parts. The transport splits it with
``split("/", 2)``, so a fourth part would end up inside ``local_name`` and
would not be read as an instance. A second copy of an agent therefore rides
in the local part as ``<agent>-<instance>``. Confirmed against
agntcy-app-sdk 0.7.0 and slim-v3.4.6 on Dec 21, 2026.

Every agent, A2A card and test builds names here so a mismatch between a
card and the SLIM route cannot happen by typo.
"""

from __future__ import annotations

import re

from .contract import agent_names, load_contract

_PAIR_RE = re.compile(r"^pair\d{2}$")
_INSTANCE_RE = re.compile(r"^[a-z0-9]+$")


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
    local = agent
    if instance is not None:
        if not _INSTANCE_RE.match(instance):
            raise ValueError(f"bad instance '{instance}', expected lowercase alphanumeric")
        local = f"{agent}-{instance}"
    return f"{org}/{ns}/{local}"


def parse_slim_name(name: str) -> dict[str, str | None]:
    """Split a routable name back into its parts.

    The local part may carry an instance as ``<agent>-<instance>``. It is
    only read that way when the prefix is an agent the contract knows, so an
    agent whose own name contains a dash is never mis-split.
    """
    parts = name.split("/")
    if len(parts) == 4:
        raise ValueError(
            f"SLIM routes on three parts, got four: {name}. An instance belongs "
            "in the local part as '<agent>-<instance>'."
        )
    if len(parts) != 3:
        raise ValueError(f"SLIM name must have 3 parts: {name}")
    org, ns, local = parts
    pair = ns.split("-", 1)[1] if "-" in ns else None

    agent, instance = local, None
    if local not in agent_names(include_disabled=True) and "-" in local:
        head, _, tail = local.rpartition("-")
        if head in agent_names(include_disabled=True):
            agent, instance = head, tail

    return {"org": org, "namespace": ns, "agent": agent, "pair": pair, "instance": instance}
