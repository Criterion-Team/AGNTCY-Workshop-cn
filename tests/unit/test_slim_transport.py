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


# --------------------------------------------------------------------------
# Host endpoints: where a process outside the compose network reaches a node
# --------------------------------------------------------------------------


def test_all_pairs_covers_the_spare():
    assert slim.all_pairs() == [f"pair{n:02d}" for n in range(1, 8)]


def test_host_ports_run_in_pair_order_from_the_contract_port():
    """Must match the published ports in platform/compose.yaml."""
    assert slim.host_port("pair01") == 46357
    assert slim.host_port("pair07") == 46363
    ports = [slim.host_port(p) for p in slim.all_pairs()]
    assert len(set(ports)) == len(ports), "two pairs cannot share a host port"


def test_host_port_rejects_a_bad_pair_id():
    with pytest.raises(ValueError):
        slim.host_port("pair7")


def test_host_endpoint_is_loopback():
    """Never 0.0.0.0 and never the node's compose name: a host caller
    connects to the published port on loopback."""
    assert slim.host_endpoint("pair02") == "http://127.0.0.1:46358"


def test_host_endpoint_env_names_every_pair():
    mapping = slim.host_endpoint_env()
    assert mapping["SLIM_ENDPOINT_PAIR01"] == "http://127.0.0.1:46357"
    assert set(mapping) == {slim.endpoint_env_name(p) for p in slim.all_pairs()}


def test_host_endpoint_env_is_what_endpoint_then_resolves(monkeypatch):
    """The mapping is not decoration: feeding it back must change resolution."""
    for key, value in slim.host_endpoint_env().items():
        monkeypatch.setenv(key, value)
    assert slim.endpoint("pair04") == "http://127.0.0.1:46360"


# --------------------------------------------------------------------------
# Failing fast on an endpoint that cannot work
# --------------------------------------------------------------------------


def test_check_endpoint_names_the_compose_only_hostname():
    """The in-network name from the host is the failure of record. The SLIM
    client calls it transient and retries forever, so the message has to
    carry the cause and the fix."""
    import socket

    try:
        socket.getaddrinfo("slim-pair01", 46357, proto=socket.IPPROTO_TCP)
    except OSError:
        pass
    else:
        pytest.skip("'slim-pair01' resolves here, so this run is inside the compose network")

    with pytest.raises(slim.SlimConfigError) as exc:
        slim.check_endpoint("http://slim-pair01:46357", "pair01")
    message = str(exc.value)
    assert "compose network" in message
    assert "SLIM_ENDPOINT_PAIR01=http://127.0.0.1:46357" in message


def test_check_endpoint_points_at_make_up_when_nothing_answers():
    """Resolvable but closed is a stopped fabric, not a misconfiguration."""
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free_port = s.getsockname()[1]

    with pytest.raises(slim.SlimConfigError) as exc:
        slim.check_endpoint(f"http://127.0.0.1:{free_port}", "pair01", timeout=1.0)
    assert "make up" in str(exc.value)


def test_check_endpoint_rejects_an_endpoint_with_no_host():
    with pytest.raises(slim.SlimConfigError) as exc:
        slim.check_endpoint("not-a-url", "pair01")
    assert "cannot read a host" in str(exc.value)
