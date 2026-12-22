# Phase 2: freeze and reset

## Frozen

| Item | Pinned value | Where recorded |
| :-- | :-- | :-- |
| SLIM node image | `ghcr.io/agntcy/slim@sha256:54fde7ce0ef8efa6a61fee47996e941e87acb4e62284e5d9c00eb761295619b7` | `versions.yaml`, `platform/compose.yaml` |
| SLIM node version | 3.4.6 | `versions.yaml` |
| slim-bindings | 3.3.9 | App SDK 0.7.0 lock |
| Data plane port | 46357 | `interfaces/contract.yaml` |

`versions.yaml` now records `compatibility_validated: true` with `validated_on: 2026-12-21`. The open question from Phase 0, whether node 3.4.6 works with bindings 3.3.9 given no published compatibility matrix, is answered by running it: A2A 1.0 over SLIM with MLS and per-pair secrets, 6 tests green.

## Topology

| | |
| :-- | :-- |
| Nodes | 7, one per pair plus a spare |
| Mode | Data plane only, no controller |
| In-network | `slim-pairNN:46357`, the contract default. Resolves only inside the compose network. |
| Host | `127.0.0.1:46357` to `46363` in pair order, set per pair in `.env` as `SLIM_ENDPOINT_PAIRNN` |
| Encryption | MLS, on by default, per-pair shared secret |

## Reset

```bash
make down && make up
```

A SLIM node holds no durable state: sessions live in memory and are rebuilt on reconnect. Restarting a pair's node drops its sessions, and agents reconnect. Nothing on disk needs clearing, so this is cheap and safe to repeat.

Per-pair reset arrives in Phase 9 (WP 18) and will restart one node rather than all seven.

## Undo

| Step | Undo | Tested |
| :-- | :-- | :-- |
| `make up` | `make down` | Yes, Dec 21, twice |
| Secret generation into `.env` | Remove the line and regenerate. `.env` is gitignored and never committed. | Yes |
| Host endpoints into `.env` | Remove the seven `SLIM_ENDPOINT_PAIRNN` lines. The contract's in-network format then applies again. | Yes, Dec 22, twice |
| `pip install -e ".[dev,agents]"` | `make clean && make install PY=python3.12` | Yes, Phase 0 |

No step reaches outside the repo or the local Docker daemon. Nothing touches SD-WAN.

## Fallback

If a pair's node will not start on the day, move that pair to the spare, `pair07`: its node is already running and has its own secret. The pair's agents need `SLIM_SHARED_SECRET_PAIR07` and `SLIM_ENDPOINT_PAIR07`, which is a provisioning change, not a code change.

**Phase 9 note.** The seven `SLIM_ENDPOINT_PAIRNN` lines are correct for agents on the host and wrong for agents inside the compose network. When agents are containerized, set their endpoints in the service's own `environment:` block rather than handing them this `.env` through `env_file:`. Real environment variables win over `.env`, so an explicit setting is enough; inheriting the host values silently is not.

If the image cannot be pulled on the day, it is already present locally by digest on every prepared machine. Gate 4 freezes it; do not re-pull after Jan 18.
