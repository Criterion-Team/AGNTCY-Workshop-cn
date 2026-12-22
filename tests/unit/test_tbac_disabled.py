"""A disabled agent is not callable, whatever policy says (Phase 0)."""

from netops_common import check
from netops_common.contract import load_contract


def test_disabled_agent_is_denied_even_when_policy_allows_it():
    c = load_contract()
    c["agents"]["adk_stretch"]["enabled"] = False
    c["policy"]["allow"]["supervisor"].append("agent:adk_stretch")
    d = check("supervisor", "agent:adk_stretch", c)
    assert not d.allowed
    assert "disabled" in d.reason


def test_enabled_agent_is_still_allowed():
    c = load_contract()
    c["agents"]["adk_stretch"]["enabled"] = True
    c["policy"]["allow"]["supervisor"].append("agent:adk_stretch")
    assert check("supervisor", "agent:adk_stretch", c).allowed


def test_unknown_agent_target_is_denied():
    assert not check("supervisor", "agent:nosuchagent").allowed
