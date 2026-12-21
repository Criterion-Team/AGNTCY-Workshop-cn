"""Load the interface contract so code never hard-codes shared names."""

from __future__ import annotations

import copy
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = REPO_ROOT / "interfaces" / "contract.yaml"


@lru_cache(maxsize=4)
def _read_contract(path: str) -> dict[str, Any]:
    with Path(path).open() as fh:
        return yaml.safe_load(fh)


def load_contract(path: str | os.PathLike | None = None) -> dict[str, Any]:
    """Parsed contract. Always a fresh deep copy, so a caller cannot change
    policy for the rest of the process."""
    p = Path(path or os.environ.get("NETOPS_CONTRACT", DEFAULT_PATH))
    return copy.deepcopy(_read_contract(str(p)))


def agent_names(contract: dict[str, Any] | None = None, include_disabled: bool = False) -> list[str]:
    c = contract or load_contract()
    return [
        name
        for name, spec in c["agents"].items()
        if include_disabled or spec.get("enabled", True)
    ]


def tool_ids(contract: dict[str, Any] | None = None) -> list[str]:
    """Fully qualified tool IDs, e.g. sdwan_inventory.get_devices."""
    c = contract or load_contract()
    return [
        f"{server}.{tool}"
        for server, spec in c["mcp_servers"].items()
        for tool in spec["tools"]
    ]
