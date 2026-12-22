"""Redaction must catch secrets by key pattern and by value pattern, in every
shape an exported event takes: nested maps, lists, tuples and flat OTel keys (Phase 0, A8).
"""

import pytest
from netops_common import tracing

KEY_CASES = [
    "authorization",
    "Authorization",
    "http.request.header.authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "Cookie",
    "x-xsrf-token",
    "token",
    "LLM_API_TOKEN",
    "VMANAGE_PASSWORD",
    "password",
    "client_secret",
    "SPLUNK_HEC_TOKEN",
    "api_key",
    "LLM_API_KEY",
]


@pytest.mark.parametrize("key", KEY_CASES)
def test_secret_looking_keys_are_masked(key):
    assert tracing.redact({key: "sensitive"})[key] == tracing.REDACTED


@pytest.mark.parametrize("key", ["site_id", "system_ip", "host_name", "uptime", "trace_id", "pair_id"])
def test_ordinary_keys_are_kept(key):
    assert tracing.redact({key: "value"})[key] == "value"


def test_bearer_token_in_a_value_is_masked_whatever_the_key():
    assert tracing.redact({"note": "Bearer abc.def"})["note"] == tracing.REDACTED


def test_session_cookie_in_a_value_is_masked_whatever_the_key():
    assert tracing.redact({"note": "JSESSIONID=0123456789"})["note"] == tracing.REDACTED


def test_value_pattern_matches_inside_a_longer_string():
    out = tracing.redact({"curl": "curl -H 'Authorization: Bearer xyz' https://vmanage"})
    assert out["curl"] == tracing.REDACTED


def test_nested_lists_are_walked():
    event = {"rows": [[{"api_key": "k"}], [{"ok": 1}]]}
    out = tracing.redact(event)
    assert out["rows"][0][0]["api_key"] == tracing.REDACTED
    assert out["rows"][1][0]["ok"] == 1


def test_otel_attribute_tuples_are_walked_and_stay_tuples():
    attrs = (("http.request.header.authorization", "Bearer x"), ("site_id", "100"))
    out = tracing.redact(attrs)
    assert isinstance(out, tuple)
    assert out[0] == ("http.request.header.authorization", tracing.REDACTED)
    assert out[1] == ("site_id", "100")


def test_tuple_values_inside_a_mapping_are_walked():
    out = tracing.redact({"headers": ("Bearer x", "plain")})
    assert out["headers"] == (tracing.REDACTED, "plain")


def test_non_string_values_survive():
    out = tracing.redact({"transitions": 3, "up": True, "none": None})
    assert out == {"transitions": 3, "up": True, "none": None}


def test_a_bare_secret_string_is_masked():
    assert tracing.redact("Bearer abc") == tracing.REDACTED
