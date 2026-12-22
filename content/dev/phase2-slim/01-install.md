# Phase 2: install and configure the SLIM fabric

Versions match `versions.yaml`. If they disagree, `versions.yaml` wins.

## Components

| Component | Version | Reference | Pinned |
| :-- | :-- | :-- | :-- |
| SLIM node | 3.4.6 | `ghcr.io/agntcy/slim` | By digest, `sha256:54fde7ce0ef8efa6a61fee47996e941e87acb4e62284e5d9c00eb761295619b7` |
| slim-bindings | 3.3.9 | PyPI, via the App SDK lock | `agntcy-app-sdk==0.7.0` |
| App SDK | 0.7.0 | PyPI | `pyproject.toml`, `agents` extra |

The digest was read from the registry on Dec 21, 2026. The running container reports build date 2026-10-20, matching release `slim-v3.4.6`.

## Prerequisites

- Phase 0 complete: `make install PY=python3.12` green.
- Docker with compose v2.

## Steps

1. Install the agent dependencies. They are an extra, so Phase 0's toolchain stays light.

   ```bash
   .venv/bin/pip install -e ".[dev,agents]"
   ```

   Expect `agntcy-app-sdk 0.7.0`, `a2a-sdk 1.2.3`, `slim-bindings 3.3.9`, `ioa-observe-sdk 1.1.0`. Those three are the App SDK's own pins; do not install them separately.

2. Generate one MLS shared secret per pair into `.env`. Each must differ and be at least 32 characters.

   ```bash
   for n in 01 02 03 04 05 06 07; do
     echo "SLIM_SHARED_SECRET_PAIR$n=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" >> .env
   done
   ```

   There is no default secret. A missing one is an error, not a fallback, because a single shared default would put every pair in one trust domain. The App SDK ships a public placeholder; the code refuses it by value.

3. Point each pair at its node's host port, in the same `.env`.

   ```bash
   .venv/bin/python - <<'EOF' >> .env
   import sys; sys.path.insert(0, "shared")
   from netops_common import slim
   for key, value in slim.host_endpoint_env().items():
       print(f"{key}={value}")
   EOF
   ```

   The contract's default endpoint is `http://slim-pairNN:46357`, the node's name on the compose network. It resolves only from inside that network. Every agent in Phases 2 to 8 is built and run on the host, so without this step the transport cannot find its node.

   Resolution is most specific first: `SLIM_ENDPOINT_PAIRNN`, then `SLIM_ENDPOINT`, then the contract format. Leave `SLIM_ENDPOINT` empty, or all seven pairs share one node and the isolation checks stop meaning anything.

   Agents load `.env` themselves at startup, through `netops_common.env.load_env_file()`. A real environment variable always wins, so compose and CI stay in charge where they set one. Nothing has to be exported by hand, and two terminals cannot end up with different settings.

4. Start the fabric.

   ```bash
   make up
   ```

   Expect seven containers, `slim-pair01` to `slim-pair07`.

## Health check

```bash
make slim-health
```

Expect:

```
ok   pair01  127.0.0.1:46357
...
7/7 nodes answering
```

The container healthcheck only runs `/slim --version`, because the image has no shell, no curl and no nc. That proves the process answers, not that the data plane serves. `make slim-health` connects to the published port the way a client does, which is the check that means something.

## Topology

| | |
| :-- | :-- |
| Nodes | 7, one per pair plus a spare |
| In-network address | `slim-pairNN:46357` |
| Host address | `127.0.0.1:4635(6+N)`, so pair01 is 46357 and pair07 is 46363 |
| Controller | None. The log line `no controller configuration provided, skipping controller startup` confirms data plane only (A1). |

## Known failures

| Symptom | Cause | Fix |
| :-- | :-- | :-- |
| `SLIM_SHARED_SECRET_PAIRNN is not set` | Step 2 skipped for that pair | Generate it. Never copy another pair's. |
| `cannot resolve SLIM endpoint 'http://slim-pairNN:46357'` | Step 3 skipped. The compose name does not resolve from the host. | Run step 3. The message names the variable and the value. |
| `nothing is answering on SLIM endpoint ...` | Nodes not started | `make up`, then `make slim-health` |
| Agent prints `listening` then repeats `transient connect error, retrying ... dns error` | A build from before this check | The endpoint is wrong and SLIM retries it forever. Pull the current branch: `serve()` checks the endpoint before it claims to listen. |
| `... is the App SDK's public placeholder secret` | The SDK demo value was used | It is in the published package, so it isolates nothing. Generate a real one. |
| `... is N characters. SLIM needs at least 32` | Secret too short for MLS on SLIM v0.7+ | Regenerate with `token_urlsafe(32)` |
| `A SLIM connection is already open in this process to X, but this transport asked for Y` | Two pairs in one process | Expected. See `02-build.md`: one process serves one pair. |
| `No compatible transports. Server offers [], client supports [...]` | The card has no `supported_interfaces` | The card must declare the `slimpatterns` interface. `echo_card()` does. |
