"""A SLIM routable name has three parts. A second copy of an agent rides in
the local part as <agent>-<instance>, because the transport splits the name
with maxsplit 2 and would otherwise swallow a fourth part into local_name.
Confirmed against agntcy-app-sdk 0.7.0 and slim-v3.4.6 (WP 2).
"""

import pytest
from netops_common import parse_slim_name, slim_name


def test_parse_recovers_an_instance_from_the_local_part():
    parsed = parse_slim_name("criterion/netops-pair03/inventory-i2")
    assert parsed == {
        "org": "criterion",
        "namespace": "netops-pair03",
        "agent": "inventory",
        "pair": "pair03",
        "instance": "i2",
    }


def test_a_four_part_name_is_refused_because_slim_cannot_route_it():
    with pytest.raises(ValueError) as exc:
        parse_slim_name("criterion/netops-pair03/inventory/i2")
    assert "three parts" in str(exc.value)


def test_an_agent_name_is_never_mis_split_into_an_instance():
    """Only a prefix the contract knows is read as an agent."""
    parsed = parse_slim_name("criterion/netops-pair03/not-an-agent")
    assert parsed["agent"] == "not-an-agent"
    assert parsed["instance"] is None


def test_parse_without_instance_reports_none():
    assert parse_slim_name("criterion/netops-pair03/inventory")["instance"] is None


def test_slim_name_builds_a_routable_instance_name():
    name = slim_name("inventory", "pair03", instance="i2")
    assert name == "criterion/netops-pair03/inventory-i2"
    assert name.count("/") == 2


def test_slim_name_round_trip_with_instance():
    name = slim_name("remediation", "pair02", instance="b")
    assert parse_slim_name(name)["instance"] == "b"
    assert parse_slim_name(name)["agent"] == "remediation"


def test_too_many_parts_is_rejected():
    with pytest.raises(ValueError):
        parse_slim_name("criterion/netops-pair03/inventory/i2/extra")


def test_instance_must_be_alphanumeric():
    with pytest.raises(ValueError):
        slim_name("inventory", "pair03", instance="bad instance")


def test_too_few_parts_is_rejected():
    with pytest.raises(ValueError):
        parse_slim_name("criterion/inventory")
