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
import socket
from urllib.parse import urlsplit

from .contract import load_contract
from .naming import pair_id, slim_name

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


def all_pairs() -> list[str]:
    """Every pair id the contract defines, spare included."""
    c = load_contract()
    total = c["environment"]["pairs"] + c["environment"]["spare_pairs"]
    return [pair_id(n) for n in range(1, total + 1)]


def host_port(pair: str) -> int:
    """The port this pair's node is published on, for a caller on the host.

    Inside the compose network every node listens on its own hostname at the
    contract port. From the host they cannot all share one port, so compose
    publishes them in pair order starting at the contract port. pair01 is
    46357 and pair07 is 46363. This is the single source of that arithmetic:
    ``platform/compose.yaml`` is the other half and must agree.
    """
    _check_pair(pair)
    return load_contract()["slim"]["dataplane_port"] + int(pair.removeprefix("pair")) - 1


def host_endpoint(pair: str) -> str:
    """Where a process on the host reaches this pair's node."""
    return f"http://127.0.0.1:{host_port(pair)}"


def host_endpoint_env() -> dict[str, str]:
    """``SLIM_ENDPOINT_PAIRNN`` for every pair, pointed at the host ports.

    For a caller that runs agents on the host rather than in the compose
    network: the integration tests, and ``.env`` on a build machine.
    """
    return {endpoint_env_name(p): host_endpoint(p) for p in all_pairs()}


def check_endpoint(endpoint_url: str, pair: str, timeout: float = 3.0) -> None:
    """Fail now, with the fix, if this endpoint cannot be reached.

    Without this the SLIM client retries a bad endpoint forever at WARN
    level while the agent reports itself as listening. The two failures that
    actually happen both have one obvious cause and one obvious fix, so say
    them rather than leaving a developer to read transport logs.
    """
    split = urlsplit(endpoint_url)
    host, port = split.hostname, split.port or load_contract()["slim"]["dataplane_port"]
    if not host:
        raise SlimConfigError(f"cannot read a host out of SLIM endpoint '{endpoint_url}'")

    try:
        socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except OSError as exc:
        hint = ""
        if host.startswith("slim-pair"):
            hint = (
                f"\n'{host}' is the node's name on the compose network, which resolves only "
                f"from inside it. Running an agent on the host, set "
                f"{endpoint_env_name(pair)}={host_endpoint(pair)} in .env."
            )
        raise SlimConfigError(f"cannot resolve SLIM endpoint '{endpoint_url}': {exc}{hint}") from exc

    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except OSError as exc:
        raise SlimConfigError(
            f"nothing is answering on SLIM endpoint '{endpoint_url}': {exc}\n"
            f"Start the fabric with `make up`, then check it with `make slim-health`."
        ) from exc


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
