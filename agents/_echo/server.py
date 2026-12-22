"""Serve the echo agent over SLIM.

  python -m agents._echo.server --pair pair01

Every agent in this repo starts from this file. What matters in it:

- the transport settings come from ``netops_common.slim``, not from literals;
- the A2A topic is the agent's SLIM name, so the card and the route match;
- MLS is on by default in the App SDK session manager, and the per-pair
  shared secret is what stops another pair joining the session (A2);
- ``main`` loads ``.env`` and ``serve`` checks the endpoint before it claims
  to be listening, so a wrong endpoint fails in a second with the fix in the
  message instead of retrying at WARN level forever.
"""

from __future__ import annotations

import argparse
import asyncio

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from agntcy_app_sdk import A2AServerConfig, AgntcyFactory
from netops_common import env, slim

from .card import AGENT, echo_card
from .executor import EchoExecutor


async def serve(
    pair: str,
    instance: str | None = None,
    keep_alive: bool = True,
    check_endpoint: bool = True,
) -> None:
    settings = slim.transport_kwargs(AGENT, pair, instance)
    name = str(settings["name"])
    endpoint = str(settings["endpoint"])

    # Before the transport, not after: the SLIM client treats an unreachable
    # endpoint as transient and retries it forever, so without this the agent
    # prints "listening" and never serves anything.
    if check_endpoint:
        slim.check_endpoint(endpoint, pair)

    factory = AgntcyFactory(f"netops-echo-{pair}")
    transport = factory.create_transport("SLIM", **settings)

    card = echo_card(pair, instance)
    handler = DefaultRequestHandler(
        agent_executor=EchoExecutor(name),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )

    session = factory.create_app_session()
    container = (
        session.add(A2AServerConfig(agent_card=card, request_handler=handler))
        .with_transport(transport)
        .with_topic(name)
        .build()
    )
    print(f"echo agent listening as {name} on {endpoint}", flush=True)
    await container.run(keep_alive=keep_alive)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", required=True, help="pairNN")
    ap.add_argument("--instance", default=None, help="optional second copy, e.g. b")
    args = ap.parse_args()
    # Secrets and endpoints live in .env (rule 7). Nothing else reads it, so
    # an agent started from a shell has to load it itself. Real environment
    # variables win, which leaves compose and CI in charge where they set one.
    env.load_env_file()
    asyncio.run(serve(args.pair, args.instance))


if __name__ == "__main__":
    main()
