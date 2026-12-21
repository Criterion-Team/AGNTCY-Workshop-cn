"""The three Phase 2 checks, against real SLIM nodes (WP 2).

1. Echo works in pair01 and in pair02.
2. A pair01 client holding pair01's secret gets no reply from pair02's agent.
3. Message bodies are not readable at the node.

Needs the compose stack up: `make up`. Excluded from `make test`; run with
`make test-slim`. It talks to local infrastructure only, never vManage and
never an LLM, which rule 10 allows.

**Every agent runs as its own process.** The App SDK shares one SLIM
connection per process and refuses a second endpoint in the same one, so a
single process serves exactly one pair. That is why these tests drive the
real CLIs rather than calling into the agent in-process, and it is the same
shape the per-pair provisioning in Phase 9 uses.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
from netops_common import slim

pytestmark = pytest.mark.slim

ROOT = Path(__file__).resolve().parents[2]
PYTHON = str(ROOT / ".venv" / "bin" / "python")
SERVER_STARTUP_SECONDS = 7.0
CLIENT_TIMEOUT = 45
REFUSAL_TIMEOUT = 25


# --------------------------------------------------------------------------
# Environment
# --------------------------------------------------------------------------


def host_port(pair: str) -> int:
    """Published port for this pair's node, matching platform/compose.yaml."""
    from netops_common.contract import load_contract

    base = load_contract()["slim"]["dataplane_port"]
    return base + int(pair.removeprefix("pair")) - 1


def _dotenv() -> dict[str, str]:
    env_file = ROOT / ".env"
    values: dict[str, str] = {}
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, _, value = line.partition("=")
                if value:
                    values[key.strip()] = value.strip()
    return values


def child_env(**overrides: str) -> dict[str, str]:
    """Environment for an agent process: real secrets, host endpoints."""
    env = dict(os.environ)
    env.update(_dotenv())
    env.pop("SLIM_ENDPOINT", None)
    for n in range(1, 8):
        pair = f"pair{n:02d}"
        env[slim.endpoint_env_name(pair)] = f"http://127.0.0.1:{host_port(pair)}"
    env["PYTHONPATH"] = f"{ROOT}:{ROOT / 'shared'}"
    env.update(overrides)
    return env


@pytest.fixture(scope="session", autouse=True)
def nodes_are_up():
    down = []
    for n in (1, 2):
        pair = f"pair{n:02d}"
        try:
            with socket.create_connection(("127.0.0.1", host_port(pair)), timeout=2):
                pass
        except OSError:
            down.append(pair)
    if down:
        pytest.skip(f"SLIM nodes not reachable for {down}. Run `make up` first.")
    missing = [
        slim.secret_env_name(f"pair{n:02d}")
        for n in (1, 2)
        if not _dotenv().get(slim.secret_env_name(f"pair{n:02d}"))
    ]
    if missing:
        pytest.skip(f"missing per-pair secrets in .env: {missing}")


@contextlib.contextmanager
def echo_server(pair: str, env: dict[str, str] | None = None):
    """Run one pair's echo agent as its own process."""
    proc = subprocess.Popen(
        [PYTHON, "-m", "agents._echo.server", "--pair", pair],
        cwd=ROOT,
        env=env or child_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        time.sleep(SERVER_STARTUP_SECONDS)
        if proc.poll() is not None:
            raise AssertionError(
                f"echo server for {pair} exited early:\n{proc.stdout.read() if proc.stdout else ''}"
            )
        yield proc
    finally:
        proc.terminate()
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.wait(timeout=10)
        if proc.poll() is None:
            proc.kill()


def run_client(
    pair: str,
    text: str,
    target_pair: str | None = None,
    env: dict[str, str] | None = None,
    timeout: int = CLIENT_TIMEOUT,
) -> subprocess.CompletedProcess[str]:
    cmd = [PYTHON, "-m", "agents._echo.client", "--pair", pair, "--text", text]
    if target_pair:
        cmd += ["--target-pair", target_pair]
    return subprocess.run(
        cmd,
        cwd=ROOT,
        env=env or child_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,  # a non-zero exit is a result these tests assert on
    )


# --------------------------------------------------------------------------
# 1. Echo works, per pair
# --------------------------------------------------------------------------


@pytest.mark.parametrize("pair", ["pair01", "pair02"])
def test_echo_answers_on_its_own_pair(pair):
    marker = uuid.uuid4().hex[:8]
    with echo_server(pair):
        result = run_client(pair, f"ping-{marker}")

    assert result.returncode == 0, f"client failed:\n{result.stdout}\n{result.stderr}"
    assert marker in result.stdout, f"echo did not return the text sent: {result.stdout!r}"
    assert f"netops-{pair}/_echo" in result.stdout, (
        f"the reply did not come from {pair}'s agent: {result.stdout!r}"
    )


# --------------------------------------------------------------------------
# 2. Cross-pair is refused
# --------------------------------------------------------------------------


def test_pair01_cannot_get_a_reply_from_pair02s_agent():
    """pair01 holds only pair01's secret.

    Point it at pair02's node and ask for pair02's agent by name. The MLS
    shared secret differs, so no answer from pair02 may come back.
    """
    marker = uuid.uuid4().hex[:8]
    target_port = host_port("pair02")
    with echo_server("pair02"):
        env = child_env()
        # Reach pair02's node while still being pair01, with pair01's secret.
        env[slim.endpoint_env_name("pair01")] = f"http://127.0.0.1:{target_port}"
        try:
            result = run_client(
                "pair01", f"ping-{marker}", target_pair="pair02", env=env,
                timeout=REFUSAL_TIMEOUT,
            )
            output = result.stdout + result.stderr
            refused = result.returncode != 0
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            output = (exc.stdout or "") + (exc.stderr or "")
            refused, timed_out = True, True

    # The point is that the client reached the node and still got nothing.
    # Without this the test would also pass if the node were simply down,
    # which would validate nothing about the MLS boundary.
    assert f"127.0.0.1:{target_port}" in output, (
        "the pair01 client never reached pair02's node, so this says nothing "
        f"about isolation:\n{output[-2000:]}"
    )
    assert refused, (
        "pair01 got a clean answer from pair02's agent across the MLS "
        f"boundary:\n{output[-2000:]}"
    )
    assert f"netops-pair02/_echo: ping-{marker}" not in output, (
        "pair02's agent echoed pair01's message back across the boundary:\n"
        + output[-2000:]
    )
    assert timed_out or "TimeoutError" in output or "Timeout" in output, (
        "expected the session never to form; got a different failure:\n"
        + output[-2000:]
    )


def test_a_pair_cannot_build_another_pairs_transport_without_its_secret(monkeypatch):
    """The cheap half of the boundary: the settings cannot even be built."""
    monkeypatch.delenv(slim.secret_env_name("pair03"), raising=False)
    with pytest.raises(slim.SlimConfigError):
        slim.transport_kwargs("_echo", "pair03")


# --------------------------------------------------------------------------
# 3. The node cannot read message bodies
# --------------------------------------------------------------------------


class RecordingProxy:
    """A TCP proxy that keeps every byte it relays.

    Standing it between a client and the node gives exactly the bytes the
    node receives, so searching them for the plaintext is a real test of
    whether the payload is readable on the wire.
    """

    def __init__(self, upstream_port: int) -> None:
        self.upstream_port = upstream_port
        self.seen = bytearray()
        self._server: asyncio.AbstractServer | None = None
        self._loop_thread = None

    @property
    def port(self) -> int:
        assert self._server is not None
        return self._server.sockets[0].getsockname()[1]

    async def _pipe(self, reader, writer) -> None:
        try:
            while chunk := await reader.read(65536):
                self.seen.extend(chunk)
                writer.write(chunk)
                await writer.drain()
        except (ConnectionResetError, BrokenPipeError, asyncio.CancelledError, OSError):
            pass
        finally:
            with contextlib.suppress(Exception):
                writer.close()

    async def _handle(self, client_reader, client_writer) -> None:
        try:
            up_reader, up_writer = await asyncio.open_connection("127.0.0.1", self.upstream_port)
        except OSError:
            client_writer.close()
            return
        await asyncio.gather(
            self._pipe(client_reader, up_writer),
            self._pipe(up_reader, client_writer),
            return_exceptions=True,
        )

    async def serve(self, ready: asyncio.Event, stop: asyncio.Event) -> None:
        self._server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
        ready.set()
        await stop.wait()
        self._server.close()
        with contextlib.suppress(Exception):
            await self._server.wait_closed()


def test_message_bodies_are_not_readable_at_the_node():
    import threading

    secret_text = f"branch-is-slow-{uuid.uuid4().hex}"
    proxy = RecordingProxy(host_port("pair01"))

    loop = asyncio.new_event_loop()
    ready = asyncio.Event()
    stop = asyncio.Event()

    def run_loop() -> None:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(proxy.serve(ready, stop))

    thread = threading.Thread(target=run_loop, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not ready.is_set() and time.time() < deadline:
        time.sleep(0.05)
    assert ready.is_set(), "the recording proxy did not start"

    try:
        with echo_server("pair01"):
            env = child_env()
            # The client reaches the node through the proxy; the agent does not.
            env[slim.endpoint_env_name("pair01")] = f"http://127.0.0.1:{proxy.port}"
            run_client("pair01", secret_text, env=env)
    finally:
        loop.call_soon_threadsafe(stop.set)
        thread.join(timeout=10)

    assert proxy.seen, "the proxy relayed nothing, so this would prove nothing"
    assert secret_text.encode() not in bytes(proxy.seen), (
        f"the message body reached the node in clear text "
        f"({len(proxy.seen)} bytes captured)"
    )


def test_the_capture_would_catch_plaintext_if_it_were_there():
    """Guards the test above: a search that can never match proves nothing."""
    proxy = RecordingProxy(0)
    proxy.seen.extend(b"...branch-is-slow-deadbeef...")
    assert b"branch-is-slow-deadbeef" in bytes(proxy.seen)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
