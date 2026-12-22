"""Per-pair SLIM transport settings (WP 2, decisions A1 and A2).

Deliberately free of any App SDK import, so unit tests stay fast and the
rules here are testable without a node. Agents turn these kwargs into the
SDK's ``SlimTransportConfig``:

    from agntcy_app_sdk import SlimTransportConfig
    from netops_common import slim

    cfg = SlimTransportConfig(**slim.transport_kwargs("inventory", "pair01"))

What isolates one pair from another:

- One node per pair (A1). Namespaces are naming, not isolation.
- A per-pair MLS shared secret (A2). This is a client-side setting; the node
  config at slim-v3.4.6 carries only basic or JWT auth per endpoint and has
  no per-tenant concept. A pair holding the wrong secret cannot join another
  pair's session even if it can reach the node.
"""

from __future__ import annotations

import os
import re

from .contract import load_contract
from .naming import slim_name

_PAIR_RE = re.compile(r"^pair\d{2}$")

# Shipped by the App SDK as a demo value. Never valid here.
SDK_PLACEHOLDER_SECRET = "slim-mls-secret-REPLACE_WITH_RANDOM_32PLUS_CHARS"


class SlimConfigError(RuntimeError):
    """A SLIM setting is missing or would be unsafe to use."""


def _check_pair(pair: str) -> None:
    if not _PAIR_RE.match(pair):
        raise ValueError(f"bad pair id '{pair}', expected pairNN")


def endpoint_env_name(pair: str) -> str:
    _check_pair(pair)
    return load_contract()["slim"]["endpoint_env_format"].format(PAIR=pair.upper())


def endpoint(pair: str) -> str:
    """The SLIM data plane this pair talks to.

    Most specific wins: ``SLIM_ENDPOINT_PAIRNN``, then ``SLIM_ENDPOINT``,
    then the contract's format. The per-pair form is how all seven nodes are
    reached from one host, each on its own published port; the global form is
    for working against a single node.
    """
    slim_cfg = load_contract()["slim"]
    per_pair = os.environ.get(endpoint_env_name(pair))
    if per_pair:
        return per_pair
    shared = os.environ.get(slim_cfg["endpoint_env"])
    if shared:
        return shared
    return slim_cfg["endpoint_format"].format(pair=pair)


def secret_env_name(pair: str) -> str:
    _check_pair(pair)
    return load_contract()["slim"]["shared_secret_env_format"].format(PAIR=pair.upper())


def shared_secret(pair: str) -> str:
    """This pair's MLS shared secret, from the environment.

    Never defaulted. A missing secret is an error, because falling back to a
    shared default would silently put every pair in one trust domain.
    """
    slim_cfg = load_contract()["slim"]
    name = secret_env_name(pair)
    value = os.environ.get(name)
    if not value:
        raise SlimConfigError(
            f"{name} is not set. Each pair needs its own MLS shared secret; "
            "there is no default. Set it in .env or the secret store."
        )
    minimum = slim_cfg["shared_secret_min_length"]
    if len(value) < minimum:
        raise SlimConfigError(
            f"{name} is {len(value)} characters. SLIM needs at least {minimum} "
            "for an MLS shared secret."
        )
    if value == SDK_PLACEHOLDER_SECRET:
        raise SlimConfigError(
            f"{name} is the App SDK's public placeholder secret. It is in the "
            "published package, so it isolates nothing. Generate a real one."
        )
    return value


def transport_kwargs(
    agent: str,
    pair: str,
    instance: str | None = None,
    tls_insecure: bool = True,
) -> dict[str, object]:
    """Settings for one agent's SLIM transport, ready for SlimTransportConfig.

    Every key is a field of that dataclass. ``tls_insecure`` defaults to true
    because nodes are reachable only on the compose network and pair traffic
    is already end-to-end encrypted by MLS. It flips when decision 5 closes
    and the hosted deployment terminates TLS.
    """
    return {
        "name": slim_name(agent, pair, instance),
        "endpoint": endpoint(pair),
        "shared_secret_identity": shared_secret(pair),
        "tls_insecure": tls_insecure,
    }
