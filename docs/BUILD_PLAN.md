# AGNTCY in Practice: end-to-end build plan (v2)

Build guide for the lab code behind the one-day Criterion Networks workshop "AGNTCY in Practice" (Jan 20, 2027). Written for Claude Code and the three engineers. `CLAUDE.md` holds the standing rules; this file holds the work.

- **Sources:** AGNTCY Workshop Engineering Development Plan (Dec 16), AGNTCY Workshop Development Tracker (T01 to T39), and an independent review of v1 of this plan (Dec 21). WP and T numbers match the plan and tracker.
- **Single source of truth for names and signatures:** `interfaces/contract.yaml`.
- **What changed from v1:** corrected calendar (7 build days, not 10); App SDK adopted as plumbing; one SLIM node per pair with auth and MLS; Directory pair filter, signing and fallback; a scripted SD-WAN fault per pair; access checks on the receiving side; approval moved out of MCP into a CLI; W3C trace propagation; stronger redaction; repo bug fixes in Phase 0.

---

## 1. Calendar

| Window | Working days | Use |
| :-- | :-- | :-- |
| Dec 21 (Mon) | 1 | Phase 0 decisions, version pins, repo fixes |
| Dec 22 to Jan 4 | 0 | Company holiday, no work |
| Jan 5 to 8 (Tue to Fri) | 4 | Build: Phases 1 to 6, start 7 and 8 |
| Jan 11 to 12 (Mon, Tue) | 2 | Build: finish 7 and 8, Phase 9. **Gate 2 code complete Jan 12** |
| Jan 13 to 19 | 5 | Phase 10: dry runs, fixes, freeze, go/no-go |
| Jan 20 | | Workshop |

Seven build days for three people. Vasan's list is the critical path, so anything marked **Stretch** is built only after every Gate 2 item for its phase is green.

---

## 2. What we are building

One SD-WAN storyline that grows a layer at a time until it uses the whole AGNTCY stack:

> A learner asks a Supervisor agent "Why is the branch slow?". The Supervisor finds specialist agents in the Agent Directory by OASF skill, verifies each one's Identity badge, delegates over A2A carried on SLIM, the Inventory agent reads BFD and control-connection data through a read-only MCP server (live vManage, or a scripted fault for that pair), a Remediation agent stages a fix that only a human can approve from a separate CLI, and every hop shows up as one trace in Splunk.

### Component map

| AGNTCY component | How we use it | Phase | Lab |
| :-- | :-- | :-- | :-- |
| coffeeAGNTCY (Corto, Lungo) | Run as-is to show the whole stack working | 1 | 1 |
| SLIM | One node per pair, shared-secret auth, MLS on; carries all A2A traffic | 2 | 1 to 6 |
| OASF | Records for every agent, generated from the contract, validated in CI | 3 | 2 |
| Agent Directory Service | Two peers; publish, sign, search by skill with pair filter, pull by CID | 4 | 3 |
| App SDK (`agntcy-app-sdk`) | Plumbing inside agents: A2A over SLIM, MCP bridge, Directory client, tracing | 2, 4 to 8 | 4 |
| Identity | Badges for agents and MCP servers, verification, Task-Based Access Control | 7 | 5 |
| Observe SDK | OTel instrumentation on every hop including SLIM and A2A; export to Splunk | 8 | 6 |
| SHADI | **Stretch:** run the MCP server under SHADI with gated secrets | 7 | 5 |
| Metrics Computation Engine | **Stretch:** one quality metric on a Lab 6 session | 8 | 6 |
| A2A, MCP | Open protocols that ride on the AGNTCY layers | 5, 6 | 4 |
| ACP | History only; deprecated in OASF 1.1.0 | n/a | Slides |

**App SDK boundary.** The App SDK is AGNTCY's reference integration layer, not its canonical SDK. Agents use it for plumbing. Labs 2, 3 and 5 keep the component tools (OASF records, `dirctl`, Identity issuer and badges) so learners see each layer, not one SDK call.

### Architecture decisions (fixed for this build)

| # | Decision | Reason |
| :-- | :-- | :-- |
| A1 | One SLIM node per pair, data plane only, no controller | Namespaces are naming, not isolation; nodes are light; failure stays inside one pair |
| A2 | Per-pair shared secret on SLIM through the App SDK; MLS on for every session | Stops cross-pair addressing; validates end-to-end encryption |
| A3 | Two shared Directory peers; every record carries a `pair` annotation; Supervisor filters results by pair after pulling by CID; static per-pair registry as fallback | Directory search has no tenant filter |
| A4 | `sdwan_inventory` has three modes: `live` (real vManage), `replay` (recorded fixtures), `fault` (per-pair scripted degradation). Labs run in `fault` by default | "Why is the branch slow?" needs a branch that is slow, per pair, every time; no SD-WAN writes needed |
| A5 | Access checks run on the receiving side (agent server and MCP server) against the caller's verified identity, not a caller-supplied name. Caller-side `enforce()` stays as a fast fail | A buggy or prompted agent cannot skip a check it does not run |
| A6 | `stage_change` is the only change tool on MCP. Approve and reject are a separate CLI (`scripts/approve_change.py`) with its own credential, never exposed to agents | "Human only" must be structural, not a flag |
| A7 | Trace context travels as W3C `traceparent` in A2A metadata through OTel propagators (or App SDK tracing), plus `pair_id` and `lab_id` as baggage | Spans must join into one trace in Splunk |
| A8 | Redaction by key pattern and value pattern, in code and again in the OTel collector | Exact key matching misses `set-cookie`, `LLM_API_KEY`, bearer tokens in values |
| A9 | Any live tunnel shut on a lab edge is an instructor-only script with separate credentials, outside agent reach | Read-only rule holds for all learner and agent paths |

---

## 3. Rules for Claude Code

`CLAUDE.md` repeats the short form. In full:

1. **Check the docs before writing integration code.** Before using any AGNTCY SDK, CLI flag, image or schema, read the current docs or release notes (docs.agntcy.org, github.com/agntcy/*, pypi.org) and pin what you used in `versions.yaml`.
2. **When docs and this plan disagree, docs win.** Do not stop. Follow the docs, update the plan line and `versions.yaml` in the same PR, and note it in the PR description. Stop only if the change breaks the contract or a safety rule.
3. **Names come from the contract.** Use `netops_common` helpers. A new name or signature changes `interfaces/contract.yaml` in the same PR; run `make contract`.
4. **Controls in code.** Receiving side checks per A5; approval per A6. Never rely on a prompt for a control.
5. **No path writes to SD-WAN** from any agent, MCP server or learner script.
6. **Secrets** only in `.env` or the secret store. Never in prompts, records, cards, logs, traces or the repo. Redact per A8 before export.
7. **Pin everything.** No version changes after Gate 4 (Jan 18).
8. **Every state-changing script has an undo,** tested twice.
9. **Tests with the code.** Unit tests run on fixtures, never on live vManage or a live LLM. Each phase replaces its acceptance stub with a real test.
10. **One WP per branch** (`wp<NN>-<name>`). Before a PR: `make test && make contract && make lint`.
10a. **Content is part of done.** A phase closes only when `content/dev/<lab>/` is written and walked by a second engineer, `content/participant/<lab>/` is written for the labs that phase delivers, and `content/STATUS.md` is updated. See `content/README.md`. Phase 0 delivers no lab and has `content/dev/phase0-foundation/` only.
11. **Stop and ask only when:** an open decision blocks the work and has no default below, a step needs SD-WAN write access, a test needs credentials you do not have, or a doc change would break a safety rule.

### Open decisions and defaults

Claude Code proceeds on the default unless Vasan has recorded a different answer in `interfaces/contract.yaml`.

| # | Decision | Default |
| :-- | :-- | :-- |
| 1 | Engineer names | Keep placeholders |
| 2 | Headcount | 6 pairs plus 1 spare |
| 3 | ADK stretch agent | Stretch (after Gate 2 items) |
| 4 | Live Splunk vs trace set; DefenseClaw | Build live; trace set is the fallback; DefenseClaw shown as a recorded scan |
| 5 | Hosting platform | **No default. Blocks Phase 2 deployment; build and test locally with compose until decided** |
| 6 | TBAC expansion | Task-Based Access Control (AGNTCY's term) |
| 7 | A2A version | 1.0 (App SDK uses a2a-sdk 1.x; 1.0 is not wire-compatible with 0.3) |
| 8 | Second framework for Troubleshooting and Compliance | **No default. Pick one with Engineer B on Jan 5** |
| 9 | LLM provider, model, per-pair keys | **No default. Blocks Phase 6 load numbers** |
| 10 | Splunk product (Enterprise HEC or Observability Cloud APM) | **No default. Blocks Phase 8 export config** |
| 11 | SHADI, MCE, NDFC/FTD datasets | Stretch, built last if at all |

---

## 4. Phases

Phases are the logical order: each adds one AGNTCY layer on top of the last. Work runs by the dependency graph in section 5, so phases overlap. Each phase lists goal, concepts learners see, tasks, deliverables and exit check.

### Phase 0: Initial setup and repo fixes

**Goal:** a correct contract, correct pins and a repo with no known bugs, so three people can build in parallel.

| Task | Tracker | Owner | Target |
| :-- | :-- | :-- | :-- |
| Close decisions 5, 8, 9, 10; record defaults for the rest in the contract | T06 | Vasan | Dec 21 |
| Pin versions from the App SDK lock: `agntcy-app-sdk==0.7.0`, SLIM node 3.4.6, `slim-bindings` 3.3.9, Observe SDK per the lock, a2a-sdk 1.x, Directory v1.9.2, OASF 1.1.0. Confirm each on its release page | T03 | Engineer A | Dec 21 |
| Contract updates (see list below) | T02 | Vasan | Dec 21 |
| Repo fixes (see list below) | T01 | Vasan or Claude Code | Dec 21 |
| Lab access: vManage read-only account, LLM keys and quota, Splunk | T03 | Engineer A, Engineer B | Jan 5 |

**Contract updates (`interfaces/contract.yaml`):**
- `protocols.a2a_version: "1.0"`; `policy.tbac_name: "Task-Based Access Control"`.
- `slim`: add `node_per_pair: true`, `auth: shared_secret`, `mls: required`; allow an optional fourth name part (instance).
- `directory`: add `pair_annotation: pair_id`, `signing: required`, `fallback: static_registry`.
- `mcp_servers.sdwan_inventory`: add `modes: [live, replay, fault]`, `default_mode: fault`.
- `mcp_servers.change_staging`: remove `approve_change` and `reject_change`; add a top-level `approval_cli` section with the same two operations and `credential_env: APPROVER_TOKEN`.
- `observability`: `sdk_package: ioa-observe-sdk`, `sdk_import: ioa_observe.sdk`, `propagation: w3c_traceparent`; replace `redact` with `redact_key_patterns` and `redact_value_patterns`.
- `decisions_pending`: add 8 to 11 from the table above.
- `environment.python: "3.12"`.

**Repo fixes:**
- `load_contract()` returns a deep copy, so callers cannot change policy at runtime.
- `tbac.check()` denies calls to agents with `enabled: false`.
- `tracing.redact()` matches key patterns (`*authorization*`, `*cookie*`, `*token*`, `*password*`, `*secret*`, `*api_key*`) and value patterns (`Bearer `, `JSESSIONID=`), handles flat OTel attribute keys, tuples and nested lists. Add tests for each.
- `naming.parse_slim_name()` accepts an optional instance part.
- `check_contract.py`: check `versions.yaml` A2A matches the contract; flag `policy.allow` entries with no matching call; check MCP server WP owners; keep the safety checks, and add one that no MCP tool is human-only (approval lives in the CLI).
- Acceptance stubs call `pytest.fail("not implemented")` instead of empty bodies.
- Makefile targets use `$(BIN)/python`; lint and test cover `agents/`, `mcp_servers/`, `scripts/`.
- `pyproject.toml`: `requires-python = ">=3.12"`.
- CI: pin actions by SHA; add gitleaks; add a nightly `schedule:` job for `make acceptance`.

**Exit check:** `make test`, `make contract`, `make lint` green; `make gate1` lists only decisions with no default; every engineer clones and runs tests in under 10 minutes.

**Phase 0 status (Dec 21, done):** contract at `1.0.0-rc2`. Decisions 1, 2, 3, 4, 6, 7 and 11 closed on the defaults above; 5, 8, 9 and 10 stay open and are the only entries `make gate1` reports. Two deviations from the lines above, both recorded in the PR:
- Decision 11 is recorded as a resolved `stretch:` section rather than added to `decisions_pending`, so the Phase 0 exit check above can pass. The four no-default decisions are the only pending entries.
- `a2a-sdk` is pinned to the exact `1.2.3` from the App SDK 0.7.0 lock rather than the looser "1.x". Latest on PyPI is 1.4.1 and is deliberately not used. Same for `ioa-observe-sdk` 1.1.0 (latest 1.1.3).

The dead-grant check added in this phase found real drift: `policy.allow.supervisor` granted `agent:adk_stretch` while `agents.supervisor.calls_agents` never listed it. The grant was removed; WP 9 adds the call and the grant together if the stretch agent is built.

### Phase 1: Run the built-in coffeeAGNTCY

**Goal:** the reference app running at a pinned commit, and notes on how it wires each component so later phases copy real patterns.

**Concepts (Lab 1):** a running multi-agent system: agents, transport, directory, identity, sample prompts. Narration covers the App SDK, SLIM group sessions and SRPC, which we do not build.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| coffeeAGNTCY at a pinned commit; compose, env template, health checks; images pre-pulled; pre-flight script for learner machines or per-pair hosting | T03 | 1 | Engineer A | Jan 5 |
| `docs/coffeeagntcy-notes.md`: how it uses the App SDK, SLIM names, A2A cards, Directory, Identity and Observe. Flag where it is older than our pins (it uses Directory v1.8.1) | new | 1 | Engineer A, Claude Code | Jan 5 |
| Confirm the farm record fields the Lab 2 debrief uses | T05 | 3 | Engineer B | Jan 5 |

**Exit check (Lab 1):** clone to Corto and Lungo answering the sample prompts in under 10 minutes on the target environment. `test_lab1_*` real and green.

### Phase 2: SLIM messaging foundation

**Goal:** an isolated, encrypted SLIM fabric per pair, validated with the smallest possible agent.

**Concepts:** hierarchical names, sessions, MLS end-to-end encryption, routing nodes that never see plaintext, A2A as the language and SLIM as the transport.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| SLIM node 3.4.6 per pair (7 nodes), data plane only, pinned by digest, health check | T04 | 2 | Engineer A | Jan 5 |
| Per-pair shared secret; MLS required on every session | T04 | 2 | Engineer A | Jan 5 |
| `agents/_echo/`: A2A echo agent and client on the App SDK over SLIM, names from `slim_name()`. Template for every agent | new | 2 | Engineer A | Jan 5 |
| Tests: echo works in pair01 and pair02; a pair01 client with pair02's name is refused; message bodies are not readable at the node | new | 2 | Engineer A | Jan 5 |

**Exit check:** all three tests green.

### Phase 3: Describe agents with OASF

**Goal:** every agent has a valid, generated OASF record before it has code.

**Concepts (Lab 2):** the record; skills, domains, modules; validation against a schema version.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| OASF 1.1.0 skill and domain IDs per agent, validated with `dirctl`; written into the contract | T05 | 3 | Engineer B | Jan 5 |
| `tools/gen_records.py`: builds `agents/*/record.json` from the contract, with the `pair` annotation | new | 3 | Engineer B | Jan 5 |
| CI step validates every generated record | new | 3 | Engineer B | Jan 5 |
| Lab 2 starter: farm record to read, a broken record to fix, Inventory record to complete | T05 | 3 | Engineer B | Jan 6 |

**Exit check (Lab 2):** all records validate in CI; `make gate1` shows no OASF TODOs. **Gate 1 closes here.**

### Phase 4: Discover agents with the Agent Directory

**Goal:** agents found by capability, scoped to the learner's pair, with a fallback.

**Concepts (Lab 3):** records as OCI artifacts, CIDs, signing and verification, search by skill, federation across peers.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| Directory v1.9.2 on two peers, each with its own registry and API services; ports documented | T07 | 4 | Engineer A | Jan 6 |
| Publish and sign on peer 1; search by skill from peer 2; pull by CID; verify signature | T07 | 4 | Engineer A | Jan 6 |
| `netops_common/directory.py`: `publish`, `search(skill, pair)`, `pull(cid)`, `verify`; pair filter applied after pull; static registry fallback from the contract | new | 4 | Engineer A | Jan 6 |
| Check the App SDK Directory client (pinned 1.0.0) against server v1.9.2; if incompatible, `directory.py` calls the Directory directly | new | 4 | Engineer A | Jan 5 |
| Lab 3 starter and solution with `dirctl` | T07 | 4 | Engineer A | Jan 6 |

**Exit check (Lab 3):** a signed record published on peer 1 is found by skill from peer 2 and verified; a search from pair01 never returns pair02's agents.

### Phase 5: MCP server and the Inventory agent

**Goal:** SD-WAN data reaches an agent through a read-only MCP server, and the agent serves it over A2A on SLIM.

**Concepts (Lab 4, first half):** MCP for agent-to-tool, A2A for agent-to-agent, cards that match OASF records, trimming tool output.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| `mcp_servers/sdwan_inventory`: three tools; login and XSRF token in the server; re-login on expiry; outputs trimmed to contract fields | T08 | 5 | Engineer B | Jan 6 |
| Modes `live`, `replay`, `fault`. Fault scenario per pair: degraded BFD sessions and a flapping control connection on one branch edge, from fixtures | new | 5 | Engineer B | Jan 6 |
| Recorded fixtures from live vManage; unit tests on fixtures; daily contract test against live vManage | T08, T32 | 5 | Engineer B | Jan 6 |
| Receiving-side access check in the MCP server (A5) | new | 5 | Engineer B | Jan 6 |
| `agents/inventory` from the echo template: A2A server over SLIM, card skills match its record, returns BFD and control data as an A2A artifact | T10 | 6 | Engineer B | Jan 7 |

**Exit check:** Inventory, called over SLIM in `fault` mode, returns the pair's degraded BFD data; in `live` mode it returns real data and survives a forced session expiry.

### Phase 6: Compose the multi-agent system

**Goal:** the Supervisor discovers and orchestrates all agents to answer the workshop question.

**Concepts (Lab 4, second half):** discovery-driven delegation, mixed frameworks over open protocols, SLIM names and encrypted sessions visible to learners.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| Supervisor (LangGraph) on the App SDK: A2A client per agent over SLIM, first against the static registry | T09 | 7 | Vasan | Jan 6 |
| Swap in Directory discovery: search by skill with pair filter, pull by CID, verify, read card | T09 | 7 | Vasan | Jan 7 |
| Troubleshooting and Compliance in the second framework (decision 8). If time is short, Compliance becomes rules-based | T13 | 8 | Engineer B | Jan 8 |
| Supervisor orchestrates all agents for "Why is the branch slow?" in `fault` mode | T12 | 7 | Vasan | Jan 8 |
| Load smoke test: 6 pairs ask the question at once on fixtures; report LLM rate-limit and SLIM errors | T22 | 21 | Engineer A | Jan 8 |
| **Stretch:** Google ADK agent over A2A, record published, called from the Supervisor | T26 | 9 | Vasan | Jan 12 |

**Exit check (Lab 4):** the Supervisor names the degraded edge as the cause, using agents found through the Directory, in under 60 s, for 6 pairs at once.

### Phase 7: Trust: Identity, access control, human approval

**Goal:** no agent is called unless its badge verifies and policy allows the call; no change happens without a human using a separate tool.

**Concepts (Lab 5):** Identity badges as verifiable credentials over OASF records and A2A cards; Task-Based Access Control; approval outside agent reach; audit trail.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| Spike: Identity deployment model (self-hosted node or Outshift SaaS); decide by noon | new | 10 | Vasan | Jan 5 |
| Identity deployed; Supervisor, Inventory, Remediation and both MCP servers registered with badges | T11 | 10 | Vasan | Jan 7 |
| Badge verification on the receiving side before serving a call; TBAC policy files generated from `policy.allow`; clear deny message | T14 | 11 | Vasan | Jan 11 |
| `mcp_servers/change_staging`: `stage_change` only; idempotent on request ID; stores diff, sites, rollback; receiving-side check that the caller is Remediation | T15 | 12 | Engineer B | Jan 11 |
| `scripts/approve_change.py`: approve and reject with `APPROVER_TOKEN`; writes audit entries; changes nothing on SD-WAN | T15 | 12 | Engineer B | Jan 11 |
| Remediation agent from the echo template | T15 | 12 | Engineer B | Jan 11 |
| DefenseClaw scan of `sdwan_inventory`, recorded for the slide (decision 4) | T23 | 13 | Engineer A | Jan 12 |
| **Stretch:** run `sdwan_inventory` under SHADI with the vManage secret released only to the verified session | new | n/a | Vasan | after Gate 2 items |

**Safety tests (green on every nightly run to delivery, T28):**
- Inventory calling `stage_change` is denied at the MCP server, even when the caller-side check is bypassed.
- No agent can reach approve or reject.
- An approved change writes an audit entry and changes nothing on SD-WAN.
- No agent or MCP server holds vManage write credentials.
- No secret or token in any exported event.

**Exit check (Lab 5):** an agent without a valid badge is never served; deny path message is clear; approve and reject both audited.

### Phase 8: Observe and evaluate

**Goal:** one trace from question to vManage call in Splunk, and failures that can be triggered and recovered on demand.

**Concepts (Lab 6):** the AGNTCY observability schema on OpenTelemetry, trace propagation across A2A and SLIM, redaction, diagnosing failures from traces.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| OTel collector to Splunk (decision 10); indexes `agentops` and `sdwan`; redaction processor in the collector (A8) | T17 | 15 | Engineer A | Jan 8 |
| Observe SDK on every hop through App SDK tracing; W3C `traceparent` in A2A metadata (A7); SLIM and A2A spans visible; one `trace_id` across Supervisor, Inventory, MCP and vManage | T16 | 14 | Vasan | Jan 11 |
| Inject and restore, per pair, each run twice: stop the Troubleshooting container; stop the pair's SLIM node; switch the pair to a second fault scenario | T18 | 16 | Engineer B | Jan 11 |
| Instructor-only live tunnel shut and restore on one lab edge, separate credentials (A9); used for the demo only | T18 | 16 | Engineer B | Jan 11 |
| Instructor trace set from a clean Lab 6 run; loads into the same indexes; fallback if Splunk is down | T24 | 17 | Engineer B | Jan 12 |
| **Stretch:** MCE quality metric on a Lab 6 session | new | n/a | Vasan | after Gate 2 items |
| **Stretch:** simulated NDFC and FTD data sets | T25 | 17 | Engineer B | after Gate 2 items |

**Exit check (Lab 6):** one trace in Splunk with SLIM and A2A spans; no secret in any event; every inject is restored and the pair is back to its start state.

### Phase 9: Operate for twelve learners

**Goal:** the stack can be stood up, reset and tested per pair, repeatably.

| Task | Tracker | WP | Owner | Target |
| :-- | :-- | :-- | :-- | :-- |
| Per-pair provisioning for 6 pairs plus a spare: SLIM node, secrets, `fault` scenario, agent containers, LLM key | T20 | 18 | Engineer A | Jan 11 |
| Reset to the Lab 1 start state in under 5 minutes. Scope: pair's Directory records, staged changes and audit log, SLIM node, agent containers, fault mode. Splunk data is kept and filtered by `pair_id` | T21 | 18 | Engineer A | Jan 12 |
| Per-pair health page: SLIM, agents, MCP mode, Directory records, last trace | new | 18 | Engineer A | Jan 12 |
| Acceptance suite: one real done-when test per lab, nightly | T19 | 20 | Vasan | Jan 11 |
| Starter, solution and catch-up tags for Labs 1 to 6 | T27 | 19 | Vasan | Jan 12 |
| Full load test: 6 pairs, live LLM, `fault` mode | T22 | 21 | Engineer A | Jan 12 |
| Safety tests automated and green nightly | T28 | n/a | Engineer A | Jan 12 |

**Exit check, Gate 2 (T29, Jan 12):** every `labN-solution` tag passes its acceptance test on a fresh environment; safety tests green.

### Phase 10: Dry runs, hardening and readiness

| Task | Tracker | Owner | Target |
| :-- | :-- | :-- | :-- |
| Dry run 1 with 2 to 3 internal pairs; defect list triaged | T30 | All | Jan 13 to 14 |
| Load and reset tests during dry run 1 | T31 | Engineer A | Jan 14 |
| Contract tests against live vManage during dry run 1 | T32 | Engineer B | Jan 14 |
| **Gate 3:** labs end to end within time; each fallback used once | T33 | All | Jan 14 |
| Fix dry run 1 defects | T34 | Owners | Jan 15 |
| Timed dry run 2; **Gate 4:** code and versions frozen | T35 | All | Jan 18 |
| Inject and restore after dry run 2 | T36 | Engineer B | Jan 18 |
| Provision learner environments; reset each | T37 | Engineer A | Jan 19 |
| **Gate 5:** go/no-go; live vs fallback for Splunk and vManage | T38 | All | Jan 19 |
| Post-workshop issue log; v1.1 tag | T39 | Vasan | Jan 27 |

---

## 5. Dependency graph

Work starts as soon as its inputs exist, not when the previous phase closes.

```
P0 contract + pins + fixes
 ├─► P1 coffeeAGNTCY (A)
 ├─► P2 SLIM per pair + echo template (A) ──┬─► P5 Inventory agent (B) ──┐
 ├─► P3 OASF records (B) ──► P4 Directory (A)┤                           ├─► P6 Supervisor orchestration (V)
 ├─► P5 MCP server + fault modes (B) ────────┘                           │        │
 └─► P7 Identity spike (V, Jan 5) ──► P7 badges (V) ──► P7 TBAC (V) ◄────┘        │
                                       P7 change_staging + CLI (B) ◄──────────────┤
     P8 collector to Splunk (A) ──► P8 trace propagation (V) ◄────────────────────┘
                                       P8 inject/restore (B)
 P9 provisioning, reset, acceptance, tags, load (A, V) ◄── all of the above
 P10 dry runs ◄── Gate 2
(A = Engineer A, B = Engineer B, V = Vasan)
```

**Critical path:** P0 → P2 echo template → P5 Inventory → P6 Supervisor (Jan 8) → P7 TBAC and P8 tracing (Jan 11) → P9 acceptance and tags (Jan 12). Any slip here moves Gate 2.

## 6. Workload check

| Person | January build items | Risk |
| :-- | :-- | :-- |
| Vasan | Identity spike and deploy, Supervisor (3 tasks), TBAC, tracing, acceptance suite, tags, gates | Over capacity; stretch items stay out until Gate 2 items are green |
| Engineer A | coffeeAGNTCY, SLIM per pair, echo template, Directory, collector, provisioning, reset, health page, load tests | Heavy on Jan 5 to 6 |
| Engineer B | OASF, MCP server with modes, Inventory, second-framework agents, change staging, approval CLI, Remediation, inject/restore, trace set | Heavy on Jan 6 to 11 |

If Vasan slips: Engineer A takes the acceptance suite (WP 20); Engineer B takes the TBAC policy generator.

## 7. Concept coverage check

| Concept | Phase | Lab | Validated by |
| :-- | :-- | :-- | :-- |
| coffeeAGNTCY | 1 | 1 | `test_lab1_*` |
| SLIM names, sessions, MLS, isolation | 2 | 1 to 6 | three Phase 2 tests |
| OASF records and validation | 3 | 2 | `test_lab2_*`, CI validation |
| Directory: CIDs, signing, federation, pair filter | 4 | 3 | `test_lab3_*` |
| App SDK as integration layer | 2, 4 to 8 | 4 | echo and Inventory tests |
| MCP (read-only, modes) | 5 | 4 | fixture tests, contract tests |
| A2A 1.0 over SLIM | 5, 6 | 4 | `test_lab4_*` |
| Multi-framework composition | 6 | 4 | `test_lab4_*` |
| Identity badges, TBAC, approval | 7 | 5 | `test_lab5_*`, safety tests |
| Observe SDK, OTel, Splunk | 8 | 6 | `test_lab6_*` |
| SHADI, MCE | 7, 8 | 5, 6 | Stretch, demo only |
| ACP | n/a | Slides | history only |

## 8. Risks

| Risk | Guard |
| :-- | :-- |
| Seven build days | Stretch items last; dependency graph, not phase gates; reassignments in section 6 |
| AGNTCY API changes mid-build | Pins from one lock; rule 2 (docs win, update the plan) |
| LLM rate limits with 6 pairs | Model and per-pair keys decided today; load smoke on Jan 8 |
| vManage unavailable or session limits | `fault` and `replay` modes; re-login; contract tests |
| Identity deployment harder than expected | Jan 5 spike; Lab 5 can run guided on the instructor's environment |
| Splunk path not ready | Trace set fallback ready Jan 12 |
| Cross-pair interference | Node per pair, shared secrets, pair filter, cross-pair tests |

## 9. Start here

1. Read `CLAUDE.md`, then this file, then `interfaces/contract.yaml`.
2. `make install && make test && make contract`.
3. Do Phase 0: contract updates, then repo fixes, each with tests.
4. On Jan 5: Phase 1, Phase 2 echo template and the Identity spike in parallel; Phase 3 and Phase 5 MCP server start the same day.
