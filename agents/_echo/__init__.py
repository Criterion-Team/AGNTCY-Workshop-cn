"""The echo agent: smallest possible A2A agent on SLIM (WP 2).

Template for every agent in this repo. Copy this folder, keep the shape:

- ``card.py``     builds the A2A card from the contract, never by hand
- ``executor.py`` the agent's logic, an a2a-sdk AgentExecutor
- ``server.py``   serves the card over SLIM through the App SDK
- ``client.py``   calls it over SLIM

Names come from ``netops_common.slim.transport_kwargs()``, so a card and a
SLIM route cannot drift apart by typo (rule 3).
"""

from .card import echo_card
from .executor import EchoExecutor

__all__ = ["EchoExecutor", "echo_card"]
