"""A caller must not be able to change policy for the whole process (Phase 0)."""

from netops_common.contract import load_contract


def test_load_contract_returns_a_fresh_copy_each_call():
    first = load_contract()
    first["policy"]["default"] = "allow"
    first["policy"]["allow"]["intruder"] = ["agent:inventory"]
    second = load_contract()
    assert second["policy"]["default"] == "deny"
    assert "intruder" not in second["policy"]["allow"]


def test_mutating_a_nested_list_does_not_leak():
    first = load_contract()
    first["policy"]["allow"]["inventory"].append("tool:change_staging.stage_change")
    second = load_contract()
    assert "tool:change_staging.stage_change" not in second["policy"]["allow"]["inventory"]
