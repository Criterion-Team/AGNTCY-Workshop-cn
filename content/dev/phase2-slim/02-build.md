# Phase 2: the code

## What lands

| Path | Purpose |
| :-- | :-- |
| `platform/slim/node-config.yaml` | Node config, data plane only, from upstream `config/base` at tag `slim-v3.4.6` |
| `platform/compose.yaml` | Seven nodes from one YAML anchor, image pinned by digest |
| `shared/netops_common/slim.py` | Per-pair endpoint, secret and transport settings |
| `agents/_echo/` | The template: card, executor, server, client |
| `scripts/slim_health.py` | Host-side port check, read-only |
| `tests/integration/test_slim_fabric.py` | The three validations |

## Contract changes

Added under `slim`: `dataplane_port`, `endpoint_format`, `endpoint_env_format`, `endpoint_env`, `shared_secret_env_format`, `shared_secret_min_length`. Added `agents._echo` with `wp: 2` and `enabled: false`, so TBAC denies it by name if anything ever tries to call it.

`instance_part` changed from `optional` to `local_suffix`. See the naming note below.

## Run it

```bash
# terminal 1
.venv/bin/python -m agents._echo.server --pair pair01

# terminal 2
.venv/bin/python -m agents._echo.client --pair pair01 --text hello
```

Output:

```
criterion/netops-pair01/_echo: hello
```

The reply carries the agent's own SLIM name. That is deliberate: it proves *which* agent answered, not merely that something did.

## Design notes

**One process, one pair.** Every `SLIMTransport` in a process shares one connection and the SDK refuses a second endpoint in the same process:

```
A SLIM connection is already open in this process to 'http://127.0.0.1:46357',
but this transport asked for 'http://127.0.0.1:46358'.
```

This is not a limitation to work around. It matches A1: a pair's agents run in that pair's own containers. It is why the integration tests drive the real CLIs as subprocesses instead of calling in-process, and Phase 9 provisioning must keep one process per pair.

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

No secret is ever written to a log, a card or a record. The transport settings carry it in memory only.
