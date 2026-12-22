"""The echo agent's A2A card, built from the contract."""

from __future__ import annotations

from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from agntcy_app_sdk import InterfaceTransport
from netops_common.contract import load_contract
from netops_common.naming import slim_name

AGENT = "_echo"


def echo_card(pair: str, instance: str | None = None) -> AgentCard:
    """Card for this pair's echo agent.

    The skill ids come from the contract's ``a2a_skills``, so the card and
    the contract cannot disagree. a2a-sdk 1.2.3 models the card as a
    protobuf message, not a pydantic model.
    """
    spec = load_contract()["agents"][AGENT]
    name = slim_name(AGENT, pair, instance)
    return AgentCard(
        name=name,
        description=spec["role"],
        # Both sides must agree on how to reach the agent. The server adds
        # this when it serves the card; the client builds the card itself,
        # so it has to be here or transport negotiation finds nothing in
        # common and fails with "No compatible transports".
        supported_interfaces=[
            AgentInterface(
                url=f"slim://{name}",
                protocol_binding=InterfaceTransport.SLIM_PATTERNS,
                protocol_version=load_contract()["protocols"]["a2a_version"],
            )
        ],
        version=load_contract()["contract_version"],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False, push_notifications=False),
        skills=[
            AgentSkill(
                id=skill,
                name=skill,
                description="Returns the caller's text unchanged, with the agent's SLIM name.",
                tags=["transport-test"],
            )
            for skill in spec["a2a_skills"]
        ],
    )
