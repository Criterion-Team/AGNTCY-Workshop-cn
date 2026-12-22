# Phase 0: the code

## What lands

| Path | Purpose |
| :-- | :-- |
| `interfaces/contract.yaml` | Contract at `1.0.0-rc2`. Every shared name, signature, policy entry and trace field. |
| `shared/netops_common/contract.py` | `load_contract()`, `agent_names()`, `tool_ids()` |
| `shared/netops_common/naming.py` | `slim_name()`, `parse_slim_name()`, `pair_id()` |
| `shared/netops_common/tbac.py` | `check()`, `enforce()`, `AccessDenied` |
| `shared/netops_common/tracing.py` | Trace context, A2A metadata, `redact()` |
| `tools/check_contract.py` | Structural checks and the Gate 1 check |
| `versions.yaml` | Pins, with the confirmation date and what was deliberately not used |
| `Makefile` | Targets that run the venv interpreter and fail fast without it |
| `.github/workflows/ci.yaml` | Lint, contract, unit tests, secret scan, nightly acceptance |

## Contract changes

All eight updates from the Phase 0 list:

| Area | Change |
| :-- | :-- |
| `protocols.a2a_version` | `0.3.0` to `1.0`. Not wire-compatible with 0.3. |
| `policy.tbac_name` | `Task-Based Access Control`, AGNTCY's term |
| `slim` | `node_per_pair: true`, `auth: shared_secret`, `mls: required`, `instance_part: optional` |
| `directory` | `pair_annotation: pair_id`, `signing: required`, `fallback: static_registry` |
| `mcp_servers.sdwan_inventory` | `modes: [live, replay, fault]`, `default_mode: fault` |
| `mcp_servers.change_staging` | `approve_change` and `reject_change` removed; new top-level `approval_cli` |
| `observability` | `redact_key_patterns` and `redact_value_patterns` replace the exact-key list |
| `environment.python` | `3.12` |

Decisions 1, 2, 3, 4, 6, 7 and 11 closed on the plan defaults. Decision 11 is recorded as a resolved `stretch:` section rather than a pending entry, so the phase exit check can pass with only the four no-default decisions listed.

## Design notes

**The contract is read at call time, not import time.** `load_contract()` caches the parsed YAML but returns a deep copy on every call. Before Phase 0 it returned the cached object itself, so any caller could change policy for the rest of the process. A control that a caller can edit is not a control.

**Access checks deny unknown and disabled agents.** `tbac.check()` resolves the target in `agents` first. An unknown name is denied, and `enabled: false` is denied even when policy grants it. `adk_stretch` is disabled, so the stretch agent cannot be called until WP 9 enables it deliberately.

**Redaction matches patterns, not exact keys (A8).** Exact-key matching missed `set-cookie`, `LLM_API_KEY` and bearer tokens carried in values. `redact()` now matches key globs against lowercased keys including flattened OTel attribute keys such as `http.request.header.authorization`, matches value substrings `Bearer ` and `JSESSIONID=` whatever the key is called, and walks maps, lists and tuples. Tuples come back as tuples so OTel attribute pairs keep their shape. The collector repeats this in Phase 8; one layer is not enough.

**Approval is structural, not a flag (A6).** `change_staging` exposes `stage_change` only. `approval_cli` is a separate top-level contract section with its own credential and `writes_sdwan: false`. The checker rejects any MCP tool marked `human_only`, so approval cannot drift back onto MCP in a later PR.

## Controls

| Control | Where it runs |
| :-- | :-- |
| Deny by default | `tbac.check()`, every call site, before acting |
| No human-only MCP tool | `tools/check_contract.py`, every merge |
| `sdwan_inventory` read-only | `tools/check_contract.py`, every merge |
| `change_staging` holds no credentials | `tools/check_contract.py`, every merge |
| Secrets never exported | `tracing.redact()`, before export; collector repeats in Phase 8 |
| No `.env` committed | CI, plus gitleaks over full history |

Caller-side `enforce()` is a fast fail only. From Phase 5 the receiving side checks the caller's verified identity (A5). A buggy or prompted agent cannot skip a check it does not run.
