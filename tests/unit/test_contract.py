import copy

import pytest
from check_contract import gate1_errors, structural_errors
from netops_common.contract import load_contract


@pytest.fixture
def contract():
    return copy.deepcopy(load_contract())


def test_contract_is_structurally_valid(contract):
    assert structural_errors(contract) == []


def test_gate1_reports_open_items_until_frozen(contract):
    assert gate1_errors(contract), "Gate 1 should be blocked while decisions are open"


def test_gate1_passes_when_resolved(contract):
    contract["decisions_pending"] = []
    contract["frozen"] = True
    contract["oasf"]["domain"] = "network_operations"
    contract["policy"]["tbac_name"] = "Tool-Based Access Control"
    for spec in contract["agents"].values():
        spec["oasf_skills"] = ["resolved"]
        spec["a2a_skills"] = [s if s != "TODO" else "resolved" for s in spec["a2a_skills"]]
    assert gate1_errors(contract) == []


def test_detects_inventory_granted_stage_change(contract):
    contract["policy"]["allow"]["inventory"].append("tool:change_staging.stage_change")
    errs = structural_errors(contract)
    assert any("SAFETY" in e for e in errs)


def test_detects_human_only_tool_granted(contract):
    """Defence in depth: even if a human-only tool reappeared on MCP, granting
    it to an agent stays an error."""
    contract["mcp_servers"]["change_staging"]["tools"]["approve_change"] = {
        "params": {"request_id": "str", "approver": "str"},
        "returns": "{request_id, status: approved, audit_id}",
        "human_only": True,
    }
    contract["policy"]["allow"]["remediation"].append("tool:change_staging.approve_change")
    contract["agents"]["remediation"]["calls_tools"].append("change_staging.approve_change")
    assert any("human-only" in e for e in structural_errors(contract))


def test_detects_call_without_policy(contract):
    contract["agents"]["supervisor"]["calls_agents"].append("inventory")
    contract["policy"]["allow"]["supervisor"].remove("agent:inventory")
    assert any("policy does not allow" in e for e in structural_errors(contract))


def test_detects_unequal_wp_split(contract):
    contract["owners"]["vasan"].append(contract["owners"]["engineer_a"].pop())
    errs = structural_errors(contract)
    assert any("expected 7" in e for e in errs)


def test_write_credentials_on_staging_rejected(contract):
    contract["mcp_servers"]["change_staging"]["credentials_env"] = ["VMANAGE_PASSWORD"]
    assert any("no SD-WAN credentials" in e for e in structural_errors(contract))
