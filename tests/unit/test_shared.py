import pytest
from netops_common import AccessDenied, check, enforce, pair_id, parse_slim_name, slim_name, tracing


def test_pair_ids():
    assert pair_id(1) == "pair01"
    assert pair_id(7) == "pair07"  # 6 pairs + 1 spare
    with pytest.raises(ValueError):
        pair_id(8)


def test_slim_name_per_pair():
    assert slim_name("inventory", "pair03") == "criterion/netops-pair03/inventory"


def test_slim_name_rejects_unknown_agent_and_missing_pair():
    with pytest.raises(ValueError):
        slim_name("invntory", "pair01")
    with pytest.raises(ValueError):
        slim_name("inventory")


def test_slim_name_round_trip():
    parsed = parse_slim_name(slim_name("remediation", "pair02"))
    assert parsed == {
        "org": "criterion",
        "namespace": "netops-pair02",
        "agent": "remediation",
        "pair": "pair02",
        "instance": None,
    }


def test_supervisor_may_delegate_to_inventory():
    assert check("supervisor", "agent:inventory").allowed


def test_inventory_cannot_stage_change():
    with pytest.raises(AccessDenied) as exc:
        enforce("inventory", "tool:change_staging.stage_change")
    assert "not allowed" in str(exc.value)


def test_remediation_can_stage_but_not_approve():
    assert check("remediation", "tool:change_staging.stage_change").allowed
    # A6: approve and reject are not MCP tools, so there is nothing to call.
    d = check("remediation", "tool:change_staging.approve_change")
    assert not d.allowed and "not allowed" in d.reason


def test_default_deny_for_unknown_caller():
    assert not check("intruder", "agent:inventory").allowed


def test_trace_context_round_trip():
    ctx = tracing.new_context("pair01", "lab4", "supervisor")
    ctx["not_a_contract_field"] = "dropped"
    meta = tracing.to_a2a_metadata(ctx)
    assert "not_a_contract_field" not in meta["netops.trace"]
    received = tracing.from_a2a_metadata(meta, "inventory")
    assert received["trace_id"] == ctx["trace_id"]
    assert received["agent_name"] == "inventory"


def test_missing_trace_is_an_error():
    with pytest.raises(ValueError):
        tracing.from_a2a_metadata({}, "inventory")


def test_redaction_masks_secrets_recursively():
    event = {"headers": {"Authorization": "Bearer x", "X-XSRF-TOKEN": "t"}, "rows": [{"VMANAGE_PASSWORD": "p", "ok": 1}]}
    out = tracing.redact(event)
    assert out["headers"]["Authorization"] == tracing.REDACTED
    assert out["headers"]["X-XSRF-TOKEN"] == tracing.REDACTED
    assert out["rows"][0] == {"VMANAGE_PASSWORD": tracing.REDACTED, "ok": 1}
