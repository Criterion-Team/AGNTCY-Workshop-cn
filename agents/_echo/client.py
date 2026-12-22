"""Call the echo agent over SLIM.

  python -m agents._echo.client --pair pair01 --text hello

``--target-pair`` addresses a different pair's echo agent on purpose. That is
the cross-pair check: holding pair01's secret must not get you a reply from
pair02.

One process, one node. Every SLIMTransport in a process shares a single
connection, so a process that has opened one endpoint cannot open another.
Each pair therefore runs its own agent processes, which is what A1 already
requires.
"""

from __future__ import annotations

import argparse
import asyncio
import uuid

from a2a.types import Message, Part, Role, SendMessageRequest
from agntcy_app_sdk import AgntcyFactory, ClientConfig, SlimTransportConfig
from netops_common import env, slim

from .card import AGENT, echo_card


async def call(
    pair: str,
    text: str,
    target_pair: str | None = None,
    timeout: float = 15.0,
    check_endpoint: bool = True,
) -> str:
    """Send one message and return the reply text.

    ``pair`` is who the caller is, and therefore whose shared secret and node
    it uses. ``target_pair`` is whose echo agent it tries to reach.
    """
    target = target_pair or pair

    # The caller's own identity on the fabric, with its own secret. The
    # endpoint is always the caller's node, never the target's: reaching
    # another pair has to fail on the secret, not on the address.
    settings = slim.transport_kwargs(AGENT, pair, instance="cli")
    if check_endpoint:
        slim.check_endpoint(str(settings["endpoint"]), pair)
    config = ClientConfig(slim_config=SlimTransportConfig(**settings))

    factory = AgntcyFactory(f"netops-echo-client-{pair}")
    client = await factory.a2a(config).create(echo_card(target))

    request = SendMessageRequest(
        message=Message(
            message_id=uuid.uuid4().hex,
            role=Role.ROLE_USER,
            parts=[Part(text=text)],
        )
    )

    async def _first_reply() -> str:
        async for event in client.send_message(request):
            message = getattr(event, "message", None)
            if message is not None and message.parts:
                return "".join(part.text for part in message.parts if part.text)
        raise RuntimeError("the agent closed the stream without replying")

    try:
        return await asyncio.wait_for(_first_reply(), timeout=timeout)
    finally:
        await client.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", required=True, help="pairNN the caller belongs to")
    ap.add_argument("--target-pair", default=None, help="pairNN to call, defaults to --pair")
    ap.add_argument("--text", default="hello", help="text to echo")
    args = ap.parse_args()
    # See the note in server.py: nothing but this loads .env.
    env.load_env_file()
    print(asyncio.run(call(args.pair, args.text, args.target_pair)))


if __name__ == "__main__":
    main()
