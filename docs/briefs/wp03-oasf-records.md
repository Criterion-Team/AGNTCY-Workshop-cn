# WP3 brief: OASF records for the SD-WAN agents

| | |
| :-- | :-- |
| Work package | WP3 |
| Tracker | T09 (done), **T10 (this brief)** |
| Phase | 3 |
| Branch | `wp03-oasf-records` |
| Gate | G1 |
| Written | Dec 22, 2026 |

## Why this one

This is the highest-leverage unblocked work in the repo.

- It clears **8 of the 13 Gate 1 blockers**. All eight are OASF `TODO` values.
- It unblocks WP4 (Directory), WP6 (Inventory agent) and through them WP7 (Supervisor).
- It depends on nothing that is still open. No LLM key, no vManage account, no hosting decision, no Splunk decision.

Everything it needs is already merged on `main`.

## What to build

### 1. Fill the eight contract TODOs

`make gate1` names them:

```
oasf.domain
agents.supervisor.oasf_skills[0]
agents.inventory.oasf_skills[0]
agents.troubleshooting.oasf_skills[0]
agents.compliance.oasf_skills[0]
agents.remediation.oasf_skills[0]
agents.adk_stretch.oasf_skills[0]
agents.adk_stretch.a2a_skills[0]
```

`adk_stretch` is `enabled: false` but still needs real values. A disabled agent with a `TODO` still blocks Gate 1.

**IDs must come from the real OASF 1.1.0 taxonomy. Do not invent them** (rule 1). Precedent from Lab 1, validated and already serving: the coffeeAGNTCY farm agent uses skill `150103` (`reasoning_planning/logical_reasoning/analytical_reasoning`) and domain `1502` (`hospitality_and_tourism/food_and_beverage`). Ours is a networking domain, so expect a different domain id and different skill ids. Record where each id came from in the PR description.

### 2. The SD-WAN Inventory record template

The record for `agents.inventory`, whose contract entry already reads:

```yaml
inventory:
  wp: 6
  framework: langgraph
  role: Reads SD-WAN device, control and BFD state through the read-only MCP server
  a2a_skills: [get_site_health]
  calls_tools:
    - sdwan_inventory.get_devices
    - sdwan_inventory.get_control_connections
    - sdwan_inventory.get_bfd_sessions
```

Requirements:

- `schema_version: 1.1.0`, matching `versions.yaml`.
- Real OASF skill and domain ids.
- An `integration/a2a` module carrying `card_data`, same shape as the farm record.
- The **pair annotation**, `pair_id` (architecture decision A3). Lab 3 filters on it so one pair's records do not answer another pair's search.
- Platform in annotations.
- Passes `dirctl` validation. `dirctl` 1.9.2 per `versions.yaml`.

**A2A version:** our cards are **1.0**, not the 0.3.0 the coffeeAGNTCY farm card still declares. Copy the record's shape, not its `protocolVersion`.

### 3. Replace the Lab 2 acceptance stub

`tests/acceptance/test_labs.py::test_lab2_farm_record_validates` currently calls `pytest.fail("not implemented")`. Make it real:

> Done when: the Lab 2 farm record and the SD-WAN Inventory record pass dirctl validation against OASF 1.1.0, and every field the debrief uses exists.

Write the test before the record and watch it fail first. Removing the skip without writing the test turns the suite red, which is deliberate.

A worked example of a non-vacuous test is `test_lab1_corto_serves_its_agent_records`: it asserts exact values, skips rather than fails when its precondition is missing, and was checked by mutating an expectation to confirm it can fail.

### 4. Content

`content/dev/lab2-oasf/` (5 files) and `content/participant/lab2-oasf/` (4 files). Start by copying `content/_templates/dev-lab/` and `content/_templates/participant-lab/`.

Use `content/dev/lab1-coffeeagntcy/` and `content/participant/lab1-coffeeagntcy/` as the format precedent. The Lab 1 debrief ends by pointing at Lab 2 and telling learners they have already seen every field they are about to fill in, so Lab 2's brief should pick that thread up.

Update `content/STATUS.md`.

## Done when

All five, or the phase is not done:

1. `make test`, `make contract`, `make lint` green.
2. `test_lab2_farm_record_validates` real and passing.
3. `content/dev/lab2-oasf/` written, and a second engineer followed it end to end.
4. `content/participant/lab2-oasf/` written.
5. `content/STATUS.md` updated.

`make gate1` should fall from **13 blockers to 5**: the four open decisions, plus `frozen: false`.

## Rules that will bite on this one

- **Rule 3.** A new name or signature changes `interfaces/contract.yaml` in the same PR. The checker fails otherwise.
- **Rule 1.** Read the current OASF 1.1.0 docs before using a skill id, a domain id or a `dirctl` flag. Never invent an API or an id.
- **Rule 2.** If the docs disagree with the build plan, follow the docs, update the plan line and `versions.yaml` in the same PR, and say so in the PR description. Do not stop for it.
- **Rule 10.** Tests ship with the code, using fixtures.
- **Rule 7.** No secrets in records, ever. A record is published and pulled by CID; treat it as public.

## Coordination

You own `interfaces/contract.yaml` while this branch is open. Say so when you start, so nobody else edits it underneath you.

`versions.yaml` has two TBDs in your area: `oasf.server_image` and `directory.image`. Fill them if you pin a schema server; otherwise they belong to WP4 and should be left alone.

## Read first

| | |
| :-- | :-- |
| `CLAUDE.md` | Rules, commands, architecture, environment traps |
| `interfaces/contract.yaml` | What you are editing |
| `docs/coffeeagntcy-notes.md` | Section "OASF and the Directory": the reference record's exact fields, and why no coffeeAGNTCY agent calls the Directory |
| `docs/BUILD_PLAN.md` | Phase 3, decisions A1 to A9 |
| `content/dev/lab1-coffeeagntcy/` | The format your content should match |

## Setup

```bash
make install PY=python3.12   # see CLAUDE.md if the venv will not start
git checkout -b wp03-oasf-records
make test && make contract && make lint   # confirm green before you change anything
make gate1                                # 13 blockers now; 5 when you are done
```
