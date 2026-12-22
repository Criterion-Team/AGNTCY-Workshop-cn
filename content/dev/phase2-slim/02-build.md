# Phase 2: the code

## What lands

| Path | Purpose |
| :-- | :-- |
| `platform/slim/node-config.yaml` | Node config, data plane only, from upstream `config/base` at tag `slim-v3.4.6` |
| `platform/compose.yaml` | Seven nodes from one YAML anchor, image pinned by digest |
| `shared/netops_common/slim.py` | Per-pair endpoint, secret and transport settings; host ports; the endpoint check |
| `shared/netops_common/env.py` | Loads `.env` into the process. Nothing else in the repo reads it. |
| `agents/_echo/` | The template: card, executor, server, client |
| `scripts/slim_health.py` | Host-side port check, read-only |
| `tests/integration/test_slim_fabric.py` | The three validations |

## Contract changes

Added under `slim`: `dataplane_port`, `endpoint_format`, `endpoint_env_format`, `endpoint_env`, `shared_secret_env_format`, `shared_secret_min_length`. Added `agents._echo` with `wp: 2` and `enabled: false`, so TBAC denies it by name if anything ever tries to call it.

`instance_part` changed from `optional` to `local_suffix`. See the naming note below.

## Run it

Needs `01-install.md` steps 2 to 4 done: per-pair secrets and host endpoints in `.env`, nodes up. Nothing has to be exported; both commands load `.env` themselves.

```bash
# terminal 1
.venv/bin/python -m agents._echo.server --pair pair01

# terminal 2
.venv/bin/python -m agents._echo.client --pair pair01 --text hello
```

Output:

```
echo agent listening as criterion/netops-pair01/_echo on http://127.0.0.1:46357
criterion/netops-pair01/_echo: hello
```

The reply carries the agent's own SLIM name. That is deliberate: it validates *which* agent answered, not merely that something did.

Cross-pair, which must not answer:

```bash
.venv/bin/python -m agents._echo.client --pair pair01 --target-pair pair02 --text hello
# TimeoutError after 15s. pair01's secret buys no session on pair02's agent.
```

## Design notes

**One process, one pair.** Every `SLIMTransport` in a process shares one connection and the SDK refuses a second endpoint in the same process:

```
A SLIM connection is already open in this process to 'http://127.0.0.1:46357',
but this transport asked for 'http://127.0.0.1:46358'.
```

This is not a limitation to work around. It matches A1: a pair's agents run in that pair's own containers. It is why the integration tests drive the real CLIs as subprocesses instead of calling in-process, and Phase 9 provisioning must keep one process per pair.

**`.env` reaches the agent, and a bad endpoint fails now.** Two defects found running the echo agent on a clean machine, both fixed here.

`.env` was read by exactly one thing, `make up` through `docker compose --env-file`. An agent started from a shell saw none of it, so one terminal could hold the per-pair secrets while the next did not, and the pair looked misconfigured when it was not. `main()` in `server.py` and `client.py` now calls `netops_common.env.load_env_file()`. Entry points only, never at import, so the library and the fast unit tests stay unaffected. A real environment variable is never replaced, which leaves compose, systemd and CI in charge where they set one.

The contract's `endpoint_format` is the in-network name `http://slim-pairNN:46357`. From the host it does not resolve, and the SLIM client treats that as transient and retries at WARN level forever while the agent has already printed `listening`. The agent therefore reported itself healthy and served nothing. `slim.check_endpoint()` now runs before the transport is built: it resolves the host, connects to the port, and on failure raises `SlimConfigError` naming the cause and the variable to set.

```
cannot resolve SLIM endpoint 'http://slim-pair01:46357': [Errno -3] Temporary failure in name resolution
'slim-pair01' is the node's name on the compose network, which resolves only from inside it.
Running an agent on the host, set SLIM_ENDPOINT_PAIR01=http://127.0.0.1:46357 in .env.
```

Host port arithmetic, `dataplane_port + N - 1`, had three copies: `scripts/slim_health.py`, `scripts/preflight.py` and the integration tests. It is now `slim.host_port()`, with `slim.host_endpoint_env()` building the whole `.env` block. `platform/compose.yaml` holds the other half of that contract and must agree.

Copy this when copying the template: every agent calls `load_env_file()` in `main()` and `check_endpoint()` before its transport.

**A routable SLIM name has three parts, not four.** The transport splits with `split("/", 2)`, so `criterion/netops-pair01/inventory/i2` would put `inventory/i2` in the local name. Phase 0 had added a fourth-part instance on the plan's wording. Corrected here: a second copy of an agent rides in the local part as `<agent>-<instance>`. `parse_slim_name()` now refuses a four-part name with a message saying where the instance belongs, and only splits a local part whose prefix is an agent the contract knows, so an agent with a dash in its own name is never mis-split.

**The card must declare its interface.** The server adds a `slimpatterns` interface when it serves the card, but a client that builds the card itself gets `No compatible transports. Server offers [], client supports ['JSONRPC', 'slimpatterns']`. `echo_card()` therefore sets `supported_interfaces` with `url=slim://<name>`, `protocol_binding=slimpatterns` and `protocol_version` from the contract.

**a2a-sdk 1.2.3 models A2A types as protobuf, not pydantic.** `AgentCard`, `Message` and `Part` are protobuf messages. There is no `a2a.utils.message` module and no `new_agent_text_message` helper. The client sends `SendMessageRequest` and reads an `AsyncIterator[StreamResponse]`; the executor enqueues a `Message` with `Role.ROLE_AGENT`. Code written against a2a 0.3 examples will not run.

**MLS is on by default.** The App SDK session manager takes `mls_enabled: bool = True`, so every session is encrypted without opting in. The shared secret is a client-side setting; the node config at `slim-v3.4.6` carries only basic or JWT auth per endpoint and has no per-tenant concept at all.

## Controls

| Control | Where it runs |
| :-- | :-- |
| No default shared secret | `netops_common.slim.shared_secret()`, raises `SlimConfigError` |
| Secret length floor, 32 | Same, from `slim.shared_secret_min_length` |
| SDK placeholder secret refused by value | Same |
| Names built from the contract | `netops_common.naming.slim_name()`, unknown agent raises |
| Per-pair isolation | One node per pair (A1) plus the MLS secret (A2) |
| Endpoint checked before the agent reports listening | `netops_common.slim.check_endpoint()`, raises `SlimConfigError` |
| `.env` never overrides a real environment variable | `netops_common.env.load_env_file()` |

No secret is ever written to a log, a card or a record. The transport settings carry it in memory only.
