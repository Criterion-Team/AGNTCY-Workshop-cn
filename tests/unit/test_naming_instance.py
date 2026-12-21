"""SLIM names may carry a fourth instance part: org/namespace/agent[/instance] (Phase 0)."""

import pytest
from netops_common import parse_slim_name, slim_name


def test_parse_accepts_an_instance_part():
    parsed = parse_slim_name("criterion/netops-pair03/inventory/i2")
    assert parsed == {
        "org": "criterion",
        "namespace": "netops-pair03",
        "agent": "inventory",
        "pair": "pair03",
        "instance": "i2",
    }


def test_parse_without_instance_reports_none():
    assert parse_slim_name("criterion/netops-pair03/inventory")["instance"] is None


def test_slim_name_builds_an_instance_name():
    assert slim_name("inventory", "pair03", instance="i2") == "criterion/netops-pair03/inventory/i2"


def test_slim_name_round_trip_with_instance():
    name = slim_name("remediation", "pair02", instance="b")
    assert parse_slim_name(name)["instance"] == "b"
    assert parse_slim_name(name)["agent"] == "remediation"


def test_too_many_parts_is_rejected():
    with pytest.raises(ValueError):
        parse_slim_name("criterion/netops-pair03/inventory/i2/extra")


def test_too_few_parts_is_rejected():
    with pytest.raises(ValueError):
        parse_slim_name("criterion/inventory")
