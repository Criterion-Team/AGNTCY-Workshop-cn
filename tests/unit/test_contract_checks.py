"""Checks added in Phase 0: version drift, dead policy grants, MCP ownership,
and the rule that no MCP tool may be human-only (approval lives in the CLI).
"""

import copy

import pytest
from check_contract import structural_errors
from netops_common.contract import load_contract


@pytest.fixture
def contract():
    return copy.deepcopy(load_contract())


@pytest.fixture
def versions(contract):
    return {"a2a": {"protocol": contract["protocols"]["a2a_version"]}}


def test_a2a_drift_between_contract_and_versions_is_an_error(contract, versions):
    versions["a2a"]["protocol"] = "0.3.0"
    contract["protocols"]["a2a_version"] = "1.0"
    assert any("a2a" in e.lower() for e in structural_errors(contract, versions))


def test_matching_a2a_version_is_not_an_error(contract, versions):
    assert not any("a2a" in e.lower() for e in structural_errors(contract, versions))


def test_policy_grant_with_no_matching_call_is_flagged(contract, versions):
    contract["policy"]["allow"]["inventory"].append("agent:compliance")
    assert any("no matching call" in e for e in structural_errors(contract, versions))


def test_mcp_server_wp_without_an_owner_is_flagged(contract, versions):
    contract["mcp_servers"]["sdwan_inventory"]["wp"] = 99
    assert any("sdwan_inventory" in e and "owner" in e for e in structural_errors(contract, versions))


def test_a_human_only_mcp_tool_is_rejected(contract, versions):
    contract["mcp_servers"]["change_staging"]["tools"]["approve_change"] = {
        "params": {"request_id": "str", "approver": "str"},
        "returns": "{request_id, status: approved, audit_id}",
        "human_only": True,
    }
    errs = structural_errors(contract, versions)
    assert any("human-only" in e and "approve_change" in e for e in errs)


def test_live_contract_declares_the_approval_cli(contract):
    cli = contract["approval_cli"]
    assert cli["credential_env"] == "APPROVER_TOKEN"
    assert set(cli["operations"]) == {"approve_change", "reject_change"}


def test_live_contract_has_no_approval_tools_on_mcp(contract):
    tools = contract["mcp_servers"]["change_staging"]["tools"]
    assert "approve_change" not in tools
    assert "reject_change" not in tools


def test_a_lab_with_a_stray_key_is_rejected(contract, versions):
    """An unquoted comma in a YAML flow mapping silently becomes a null key
    and truncates the name: {name: Trace, inject and restore, mode: hands-on}
    parses as name 'Trace' plus a key 'inject and restore'. The checker must
    catch that, because the truncated name reaches participant content."""
    contract["labs"]["lab6"] = {"name": "Trace", "inject and restore": None, "mode": "hands-on"}
    errs = structural_errors(contract, versions)
    assert any("lab6" in e and "key" in e.lower() for e in errs)


def test_a_lab_with_an_empty_name_is_rejected(contract, versions):
    contract["labs"]["lab3"] = {"name": "", "mode": "hands-on"}
    errs = structural_errors(contract, versions)
    assert any("lab3" in e for e in errs)


def test_live_contract_lab_names_are_intact(contract):
    """Guards the real values, not just the shape."""
    for lab, spec in contract["labs"].items():
        assert set(spec) == {"name", "mode"}, f"{lab} has stray keys: {sorted(set(spec))}"
        assert spec["name"].strip(), f"{lab} has an empty name"
