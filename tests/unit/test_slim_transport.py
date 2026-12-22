"""Per-pair SLIM transport settings (WP 2, A1 and A2).

These stay SDK-free and run on fixtures. The settings they build are handed
to the App SDK's SlimTransportConfig in agents/_echo. Live-node behaviour is
covered by the `slim` marked tests, not here.
"""

import pytest
from netops_common import slim, slim_name


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for key in list(__import__("os").environ):
        if key.startswith("SLIM_"):
            monkeypatch.delenv(key, raising=False)


SECRET_A = "pair01-secret-abcdefghijklmnopqrstuvwxyz"
SECRET_B = "pair02-secret-abcdefghijklmnopqrstuvwxyz"


def test_endpoint_follows_the_contract_format():
    assert slim.endpoint("pair03") == "http://slim-pair03:46357"


def test_endpoint_env_overrides_the_format(monkeypatch):
    monkeypatch.setenv("SLIM_ENDPOINT", "http://localhost:46357")
    assert slim.endpoint("pair03") == "http://localhost:46357"


def test_endpoint_rejects_a_bad_pair_id():
    with pytest.raises(ValueError):
        slim.endpoint("pair3")


def test_secret_comes_from_the_pair_env_var(monkeypatch):
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    assert slim.shared_secret("pair01") == SECRET_A


def test_each_pair_reads_its_own_secret(monkeypatch):
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR02", SECRET_B)
    assert slim.shared_secret("pair01") != slim.shared_secret("pair02")


def test_a_missing_secret_is_an_error_not_a_default(monkeypatch):
    with pytest.raises(slim.SlimConfigError) as exc:
        slim.shared_secret("pair01")
    assert "SLIM_SHARED_SECRET_PAIR01" in str(exc.value)


def test_a_short_secret_is_refused(monkeypatch):
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", "too-short")
    with pytest.raises(slim.SlimConfigError) as exc:
        slim.shared_secret("pair01")
    assert "32" in str(exc.value)


def test_the_sdk_placeholder_secret_is_refused(monkeypatch):
    monkeypatch.setenv(
        "SLIM_SHARED_SECRET_PAIR01", "slim-mls-secret-REPLACE_WITH_RANDOM_32PLUS_CHARS"
    )
    with pytest.raises(slim.SlimConfigError):
        slim.shared_secret("pair01")


def test_transport_kwargs_carry_name_endpoint_and_secret(monkeypatch):
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    kw = slim.transport_kwargs("inventory", "pair01")
    assert kw["name"] == "criterion/netops-pair01/inventory"
    assert kw["endpoint"] == "http://slim-pair01:46357"
    assert kw["shared_secret_identity"] == SECRET_A


def test_transport_kwargs_only_use_sdk_field_names(monkeypatch):
    """Every key must be a SlimTransportConfig field, or construction fails."""
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    allowed = {
        "endpoint",
        "name",
        "shared_secret_identity",
        "tls_insecure",
        "jwt",
        "bundle",
        "audience",
        "message_timeout_seconds",
        "message_retries",
    }
    assert set(slim.transport_kwargs("inventory", "pair01")) <= allowed


def test_instance_is_encoded_without_a_fourth_name_part(monkeypatch):
    """SLIM splits a routable name on '/' with maxsplit 2, so a fourth part
    would land inside local_name. The instance rides in the local name."""
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    kw = slim.transport_kwargs("inventory", "pair01", instance="i2")
    assert kw["name"].count("/") == 2
    assert kw["name"] == "criterion/netops-pair01/inventory-i2"


def test_unknown_agent_is_refused(monkeypatch):
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    with pytest.raises(ValueError):
        slim.transport_kwargs("invntory", "pair01")


def test_each_pair_gets_its_own_routable_name():
    """Cross-pair addressing has to be a deliberate act, not a typo."""
    mine = slim_name("inventory", "pair01")
    theirs = slim_name("inventory", "pair02")
    assert mine != theirs
    assert "pair02" not in mine


def test_building_another_pairs_transport_fails_without_its_secret(monkeypatch):
    """Holding pair01's secret is not enough to stand up as pair02."""
    monkeypatch.setenv("SLIM_SHARED_SECRET_PAIR01", SECRET_A)
    with pytest.raises(slim.SlimConfigError) as exc:
        slim.transport_kwargs("inventory", "pair02")
    assert "SLIM_SHARED_SECRET_PAIR02" in str(exc.value)


def test_a_per_pair_endpoint_override_wins_over_the_global_one(monkeypatch):
    """Running every pair against host ports needs a different endpoint per
    pair, which one global SLIM_ENDPOINT cannot express."""
    monkeypatch.setenv("SLIM_ENDPOINT", "http://localhost:46357")
    monkeypatch.setenv("SLIM_ENDPOINT_PAIR02", "http://localhost:46358")
    assert slim.endpoint("pair02") == "http://localhost:46358"
    assert slim.endpoint("pair01") == "http://localhost:46357"


def test_per_pair_override_wins_over_the_contract_format(monkeypatch):
    monkeypatch.setenv("SLIM_ENDPOINT_PAIR03", "http://localhost:46359")
    assert slim.endpoint("pair03") == "http://localhost:46359"
