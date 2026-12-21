# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Lab code for "AGNTCY in Practice", a one-day hands-on Criterion Networks workshop for Cisco participants and engineers on Jan 20, 2027. Twelve learners in 6 pairs, plus 1 spare environment. Three engineers build it: Vasan (lead: Supervisor, Identity, TBAC, tracing, acceptance suite), Engineer A (platform: coffeeAGNTCY, SLIM, Directory, collector, provisioning), Engineer B (agents, MCP servers, SD-WAN, approval).

Storyline: a Supervisor agent answers "Why is the branch slow?" by finding agents in the AGNTCY Directory by OASF skill, verifying their Identity badges, delegating over A2A on SLIM, reading SD-WAN data through a read-only MCP server, staging a fix that only a human can approve, and tracing every hop into Splunk.

## Read in this order

1. `docs/BUILD_PLAN.md`: phases, tasks, architecture decisions A1 to A9, open decisions with defaults, dependency graph. This is the work.
2. `interfaces/contract.yaml`: every shared name, signature, policy and trace field.
3. `README.md` and `CONTRIBUTING.md`: layout, branches, reviews, tags, gates.
4. `content/README.md`: the two content audiences and the per-phase definition of done.

`context/` holds the original scaffold zip and a byte-identical copy of the build plan. `docs/BUILD_PLAN.md` is canonical; do not edit the copy in `context/`.

## Current state (Dec 21, 2026)

- **Phase 0 is done** on branch `wp00-phase0-contract-and-fixes`. Contract is at `1.0.0-rc2`.
- Green: `make test` (67 unit tests), `make contract`, `make lint`, `make acceptance` (6 stubs skip).
- `make gate1` reports 13 blockers, all expected: decisions 5, 8, 9 and 10 (the four with no default), 8 OASF `TODO` values that Phase 3 fills, and `frozen: false`. **Gate 1 closes at the end of Phase 3, not here.**
- No agent, MCP server or platform service is implemented. `platform/compose.yaml` and `scripts/reset_pair.sh` are placeholders that fail by design.
- `content/dev/phase0-foundation/` is written: install runbook, what landed, the verification run and how to read the 13 Gate 1 blockers, pins and freeze. Phase 0 delivers no lab, so it has no participant content.
- Next: Phase 1 (coffeeAGNTCY), Phase 2 (SLIM and the echo template), Phase 3 (OASF records) all start Jan 5. The echo template is the critical path.

## Stack and pins

Python 3.12. Pins live in `versions.yaml` and were confirmed against release pages on Dec 21, 2026.

**Pin from the `agntcy-app-sdk` 0.7.0 lock, not from "latest on PyPI".** That lock requires `a2a-sdk==1.2.3`, `ioa-observe-sdk==1.1.0`, `slim-bindings==3.3.9`. Newer releases exist (a2a-sdk 1.4.1, ioa-observe-sdk 1.1.3, SLIM node 3.6.1) and are deliberately not used.

SLIM node 3.4.6, one per pair. Agent Directory v1.9.2 on two peers. OASF 1.1.0. A2A protocol 1.0. LangGraph for Supervisor, Inventory and Remediation. Splunk via an OTel collector. No published node-to-bindings compatibility matrix exists for SLIM, so Phase 2 validates 3.4.6 against bindings 3.3.9 and records the result in `versions.yaml`.

The App SDK is AGNTCY's reference integration layer, not its canonical SDK. Use it inside agents only. Labs 2, 3 and 5 keep the component tools (OASF records, `dirctl`, Identity issuer) so learners see each layer.

## Commands

```bash
make install PY=python3.12   # venv and dev deps
make test                    # unit tests
make contract                # structural contract check
make gate1                   # strict check: open decisions, TODOs, frozen flag
make lint
make acceptance              # lab done-when tests, all skipped until their WPs land
make up / down               # platform services
make reset PAIR=pair03
```

Single test or single file:

```bash
python3 -m pytest -q tests/unit/test_shared.py
python3 -m pytest -q tests/unit/test_shared.py::test_slim_name_per_pair
python3 tools/check_contract.py --contract /path/to/other.yaml
```

Environment notes:

- The default `python3` on this machine is 3.10, below the project floor. `make install` refuses it with a clear message. Use `make install PY=python3.12`.
- The `python3.12` wrapper on this machine is a uv-managed build that produces a broken venv (`sys.prefix=/install`). If `.venv/bin/python` cannot start, rebuild with the real interpreter path: `make install PY=/home/vasan/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu/bin/python3.12`.
- Every target except `install`, `up`, `down` and `reset` runs `$(VENV)/bin/python` and fails fast if the venv is missing, so local runs cannot pass on the wrong Python.

Before every PR: `make test && make contract && make lint`.

## Architecture

**The contract drives everything.** `interfaces/contract.yaml` is loaded at runtime by every module through `netops_common.contract.load_contract()` (`lru_cache`, overridable with the `NETOPS_CONTRACT` env var or a path argument). Agent names, SLIM names, access policy, MCP tool signatures, trace fields and lab IDs all come from it. Nothing hard-codes a shared name.

**Adding or renaming an agent means coordinated edits in one PR**, or `make contract` fails:

1. `agents.<name>` with `wp`, `framework`, `oasf_skills`, `a2a_skills`, `calls_agents`, `calls_tools`.
2. `policy.allow.<name>`: every entry in `calls_agents` and `calls_tools` must be mirrored as `agent:<n>` or `tool:<server>.<tool>`.
3. `owners`: the agent's WP must belong to exactly one owner. The checker requires 21 work packages, exactly 7 per owner, no overlap.

**`tools/check_contract.py` is the gate, not a linter.** Structural run (CI, every merge) enforces WP ownership, call-to-policy mirroring, `policy.default: deny`, no caller granted a `human_only` tool, and the safety invariants: `sdwan_inventory.access == read_only`, `change_staging.credentials_env` empty, `stage_change` declares `idempotent_on`, inventory never allowed to call `stage_change`, labs exactly `lab1` to `lab6`. `--gate1` adds: `decisions_pending` empty, no value anywhere in the tree equal to `TODO`, `frozen: true`.

**`shared/netops_common/` is the only shared code.** Four modules, each thin on purpose:

- `contract.py`: `load_contract()`, `agent_names()`, `tool_ids()`.
- `naming.py`: `slim_name(agent, pair)` builds `criterion/netops-pairNN/<agent>`; `parse_slim_name()` reverses it; `pair_id(n)` validates against `environment.pairs + spare_pairs`. `slim.per_pair_namespace: true` makes `pair` mandatory, which is what keeps pair01 from addressing pair02.
- `tbac.py`: `check(caller, target) -> Decision` and `enforce()` which raises `AccessDenied`. Targets are `agent:<name>` or `tool:<server>.<tool>`. Deny by default.
- `tracing.py`: `new_context()`, `to_a2a_metadata()` (filters to contract `trace_fields`), `from_a2a_metadata()` (raises if the caller did not propagate `trace_id`), `redact()`.

**Import path.** `shared/` and `tools/` are not on `sys.path` by default. `tests/conftest.py` inserts both, and `tools/check_contract.py` inserts `shared/` itself. `pyproject.toml` declares `packages.find.where = ["shared"]`, so an editable install exposes `netops_common` but not `tools`.

**Layout beyond that is still scaffolding:** `agents/*/` and `mcp_servers/*/` are `.gitkeep` only, `labs/labN-*/` will hold learner-facing material, `policies/` will hold TBAC files generated from `policy.allow`, `platform/compose.yaml` has placeholder services whose images come from `.env`.

## What Phase 0 settled

Phase 0 closed the v1-to-v2 gap. These are now true in the contract and the code, and are the behaviour to build on:

- A2A protocol 1.0 in both `interfaces/contract.yaml` and `versions.yaml`. The checker fails the build if those two drift apart.
- `approval_cli` is a top-level contract section (`scripts/approve_change.py`, `APPROVER_TOKEN`, `writes_sdwan: false`). `change_staging` exposes `stage_change` only. The checker rejects any MCP tool marked `human_only`, so approval cannot drift back onto MCP.
- `observability.redact_key_patterns` and `redact_value_patterns` replace the exact-key list. `tracing.redact()` walks maps, lists and tuples, matches flat OTel attribute keys such as `http.request.header.authorization`, and masks values carrying `Bearer ` or `JSESSIONID=` whatever the key is called.
- `load_contract()` returns a deep copy, so a caller cannot change policy for the rest of the process.
- `tbac.check()` denies calls to unknown agents and to agents with `enabled: false`. `adk_stretch` is disabled.
- SLIM names take an optional fourth instance part: `slim_name(agent, pair, instance=...)` and `parse_slim_name()` both handle it. `parse_slim_name()` now returns an `instance` key, so it has five keys, not four.
- `sdwan_inventory` declares `modes: [live, replay, fault]` with `default_mode: fault`.
- Acceptance stubs call `pytest.fail("not implemented")`, so removing a skip without writing the test turns the suite red.
- The checker also flags a `policy.allow` grant with no matching call in `agents.<caller>`. Add the call and the grant in the same PR.

## Rules

1. **Check the docs first.** Read current AGNTCY docs or release notes before using any SDK, CLI flag, image or schema. Never invent an API.
2. **Docs win over the plan.** If they disagree, follow the docs, update the plan line and `versions.yaml` in the same PR, and say so in the PR description. Do not stop for this.
3. **Names from the contract.** Use `netops_common` helpers. A new name or signature changes `interfaces/contract.yaml` in the same PR.
4. **Controls in code, on the receiving side.** Agent servers and MCP servers check the caller's verified identity before serving. Caller-side `enforce()` is only a fast fail. Never rely on a prompt for a control.
5. **Approval is not an agent tool.** `stage_change` is the only change tool on MCP. Approve and reject live in `scripts/approve_change.py` with its own credential.
6. **No path writes to SD-WAN** from any agent, MCP server or learner script. The vManage account is read-only. Labs run `sdwan_inventory` in `fault` mode by default.
7. **Secrets** only in `.env` or the secret store. Never in prompts, OASF records, A2A cards, logs, traces or the repo. Redact by key and value pattern before export.
8. **Pin everything.** No version changes after Jan 18.
9. **Every state-changing script has an undo,** tested twice.
10. **Tests with the code.** Unit tests use fixtures, never live vManage or a live LLM. Each phase replaces its acceptance stub with a real test.
11. **One work package per branch:** `wp<NN>-<name>`. Small PRs. `main` is protected.
12. **A phase is not done until its content lands.** Code green is not done. See "Workshop content" below.

## Workshop content

`content/` holds the written material, in two folders for two audiences. `labs/` keeps starter code and fixtures; `content/` keeps prose.

| Folder | Audience | Purpose |
| :-- | :-- | :-- |
| `content/dev/<lab>/` | The three build engineers | How the lab was installed, configured, built, tested end to end, and what got frozen. 5 files: `00-overview`, `01-install`, `02-build`, `03-e2e-test`, `04-freeze`. |
| `content/participant/<lab>/` | Twelve learners, Jan 20 | Validate and verify the frozen, tested code. 4 files: `00-brief`, `01-exercise`, `02-validate`, `03-debrief`. |

Lab folder names match `labs/` exactly: `lab1-coffeeagntcy`, `lab2-oasf`, `lab3-directory`, `lab4-agents-mcp`, `lab5-identity-tbac`, `lab6-observability`. Start a lab by copying `content/_templates/dev-lab/` or `content/_templates/participant-lab/`.

**Definition of done, every phase.** All five, or the phase is not done:

1. `make test`, `make contract` and `make lint` green.
2. The phase's acceptance stub replaced by a real test, passing.
3. `content/dev/<lab>/` written, and a second engineer followed it end to end on a clean environment.
4. `content/participant/<lab>/` written for the labs that phase delivers.
5. `content/STATUS.md` updated.

**The split is load-bearing.** Participants install nothing and debug nothing: the topology and code are frozen and tested before Jan 20. If a step installs, configures or troubleshoots the stack, it belongs in `dev/`. Learner steps run tested code and check the evidence it leaves: OASF records, CIDs, badges, denial messages, staged changes, audit entries, traces.

Write content as the phase is built, not afterwards. Reference the acceptance test by name in `03-e2e-test.md`. Record every undo in `04-freeze.md`, tested twice. No secrets anywhere in `content/`; name the `.env` key, never the value.

## Stop and ask only when

- an open decision blocks the work and the build plan gives no default (hosting, second framework, LLM provider, Splunk product);
- a step would need SD-WAN write access;
- a test needs credentials you do not have;
- a doc change would break a safety rule or the contract's safety checks.

Otherwise proceed on the plan's defaults and note assumptions in the PR.

## Writing style for docs and PRs

Concise, executive, bullets over prose. No em dashes. Avoid: guarantee, flawless, seamless, absolute, transformation, next-generation. Say "validate", not "prove". Use "Criterion Networks" externally.
