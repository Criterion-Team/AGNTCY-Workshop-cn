#!/usr/bin/env python3
"""Validate interfaces/contract.yaml.

  python tools/check_contract.py            # structural checks (CI, every merge)
  python tools/check_contract.py --gate1    # also fail on TODOs, open decisions, not frozen

Exit code 0 = pass, 1 = errors.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))

from netops_common.contract import load_contract

REPO_ROOT = Path(__file__).resolve().parents[1]
VERSIONS_PATH = REPO_ROOT / "versions.yaml"
EXPECTED_WPS = set(range(1, 22))
WPS_PER_OWNER = 7


def load_versions(path: str | None = None) -> dict[str, Any]:
    with Path(path or VERSIONS_PATH).open() as fh:
        return yaml.safe_load(fh) or {}


def _walk(node: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, node


def structural_errors(c: dict[str, Any], versions: dict[str, Any] | None = None) -> list[str]:
    errs: list[str] = []
    if versions is None:
        versions = load_versions()
    agents = c["agents"]
    enabled = {n for n, s in agents.items() if s.get("enabled", True)}
    tools = {
        f"{srv}.{t}": spec
        for srv, s in c["mcp_servers"].items()
        for t, spec in s["tools"].items()
    }
    allow = c["policy"].get("allow", {})

    # Work package ownership: 21 WPs, 7 each, no overlap.
    seen: dict[int, str] = {}
    for owner, wps in c["owners"].items():
        if len(wps) != WPS_PER_OWNER:
            errs.append(f"owners.{owner} has {len(wps)} WPs, expected {WPS_PER_OWNER}")
        for wp in wps:
            if wp in seen:
                errs.append(f"WP {wp} owned by both {seen[wp]} and {owner}")
            seen[wp] = owner
    if set(seen) != EXPECTED_WPS:
        errs.append(f"WP coverage mismatch, missing {sorted(EXPECTED_WPS - set(seen))}")

    for name, spec in agents.items():
        if spec.get("wp") not in seen:
            errs.append(f"agents.{name}.wp {spec.get('wp')} has no owner")
        for target in spec.get("calls_agents", []):
            if target not in agents:
                errs.append(f"agents.{name} calls unknown agent '{target}'")
            elif name in enabled and f"agent:{target}" not in allow.get(name, []):
                errs.append(f"agents.{name} calls agent '{target}' but policy does not allow it")
        for target in spec.get("calls_tools", []):
            if target not in tools:
                errs.append(f"agents.{name} calls unknown tool '{target}'")
            elif f"tool:{target}" not in allow.get(name, []):
                errs.append(f"agents.{name} calls tool '{target}' but policy does not allow it")

    if c["policy"].get("default") != "deny":
        errs.append("policy.default must be 'deny'")
    for caller, targets in allow.items():
        if caller not in agents:
            errs.append(f"policy.allow has unknown caller '{caller}'")
        for t in targets:
            kind, _, ref = t.partition(":")
            if kind == "agent" and ref not in agents:
                errs.append(f"policy.allow.{caller} references unknown agent '{ref}'")
            elif kind == "tool":
                if ref not in tools:
                    errs.append(f"policy.allow.{caller} references unknown tool '{ref}'")
                elif tools[ref].get("human_only"):
                    errs.append(f"policy.allow.{caller} grants human-only tool '{ref}'")
            elif kind not in ("agent", "tool"):
                errs.append(f"policy.allow.{caller} has malformed target '{t}'")

    # A grant nobody uses is policy drift: either the call was dropped or the
    # grant was pasted in. Both need a human to look.
    for caller, targets in allow.items():
        spec = agents.get(caller, {})
        called = {f"agent:{t}" for t in spec.get("calls_agents", [])}
        called |= {f"tool:{t}" for t in spec.get("calls_tools", [])}
        for t in targets:
            if t not in called:
                errs.append(f"policy.allow.{caller} grants '{t}' with no matching call in agents.{caller}")

    for server, spec in c["mcp_servers"].items():
        if spec.get("wp") not in seen:
            errs.append(f"mcp_servers.{server}.wp {spec.get('wp')} has no owner")

    # A6: approval is a separate CLI. No MCP tool may be human-only, because a
    # tool an agent can see is a tool an agent can try to call.
    for ref, spec in tools.items():
        if spec.get("human_only"):
            errs.append(f"SAFETY: MCP tool '{ref}' is human-only; approval belongs in approval_cli, not on MCP")

    # Pins must not drift from the contract.
    declared = (versions.get("a2a") or {}).get("protocol")
    if declared is not None and str(declared) != str(c["protocols"]["a2a_version"]):
        errs.append(
            f"versions.yaml a2a.protocol '{declared}' does not match "
            f"protocols.a2a_version '{c['protocols']['a2a_version']}'"
        )

    # Safety invariants from the testing plan.
    if "tool:change_staging.stage_change" in allow.get("inventory", []):
        errs.append("SAFETY: inventory must not be allowed to call stage_change")
    if c["mcp_servers"]["sdwan_inventory"].get("access") != "read_only":
        errs.append("SAFETY: sdwan_inventory must be read_only")
    if c["mcp_servers"]["change_staging"].get("credentials_env"):
        errs.append("SAFETY: change_staging must hold no SD-WAN credentials")
    if "idempotent_on" not in tools.get("change_staging.stage_change", {}):
        errs.append("change_staging.stage_change must declare idempotent_on")
    cli = c.get("approval_cli") or {}
    if set(cli.get("operations") or {}) != {"approve_change", "reject_change"}:
        errs.append("SAFETY: approval_cli must define approve_change and reject_change")
    if not cli.get("credential_env"):
        errs.append("SAFETY: approval_cli must declare its own credential_env")
    if cli.get("writes_sdwan"):
        errs.append("SAFETY: approval_cli must not write to SD-WAN")

    expected_labs = {f"lab{i}" for i in range(1, 7)}
    if set(c["labs"]) != expected_labs:
        errs.append(f"labs must be exactly {sorted(expected_labs)}")
    # A lab carries name and mode, nothing else. An unquoted comma inside a
    # YAML flow mapping turns the rest of the name into a null key and
    # truncates the name, which then reaches participant content.
    for lab, spec in sorted(c["labs"].items()):
        stray = sorted(set(spec) - {"name", "mode"})
        if stray:
            errs.append(f"lab {lab} has stray key(s) {stray}: quote the name if it contains a comma")
        if not str(spec.get("name", "")).strip():
            errs.append(f"lab {lab} has an empty name")
    return errs


def gate1_errors(c: dict[str, Any]) -> list[str]:
    errs = [f"open decision {d['id']}: {d['topic']}" for d in c.get("decisions_pending") or []]
    errs += [f"unresolved TODO at {p}" for p, v in _walk(c) if v == "TODO"]
    if not c.get("frozen"):
        errs.append("contract not frozen (set frozen: true when Gate 1 closes)")
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gate1", action="store_true", help="fail on TODOs, open decisions and unfrozen contract")
    ap.add_argument("--contract", default=None)
    args = ap.parse_args(argv)

    c = load_contract(args.contract)
    errs = structural_errors(c)
    gate = gate1_errors(c) if args.gate1 else []

    for e in errs:
        print(f"ERROR  {e}")
    for e in gate:
        print(f"GATE1  {e}")
    if not errs and not gate:
        print(f"contract {c['contract_version']}: OK" + (" (Gate 1 ready)" if args.gate1 else ""))
    else:
        print(f"\n{len(errs)} structural error(s), {len(gate)} Gate 1 blocker(s)")
    return 1 if errs or gate else 0


if __name__ == "__main__":
    sys.exit(main())
