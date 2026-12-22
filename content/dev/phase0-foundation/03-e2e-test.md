# Phase 0: verification run

Phase 0 has no lab and no acceptance test. Its acceptance stub stays skipped. What it has is a gate run that every later phase depends on.

## Acceptance test

None. `tests/acceptance/test_labs.py` holds six stubs, all skipped, one per lab. Each now calls `pytest.fail("not implemented")`, so removing a skip without writing the test turns the suite red instead of passing silently.

## Procedure

```bash
make test
make contract
make lint
make acceptance
make gate1
```

## What a pass looks like

| Command | Expected | Meaning |
| :-- | :-- | :-- |
| `make test` | `67 passed` | Unit tests on fixtures. Never live vManage, never a live LLM. |
| `make contract` | `contract 1.0.0-rc2: OK` | Structure, ownership, policy mirroring and safety invariants hold |
| `make lint` | `All checks passed!` | Covers `shared tools tests agents mcp_servers scripts` |
| `make acceptance` | `6 skipped` | Correct until each phase writes its real test |
| `make gate1` | exit 1, 13 blockers | Correct. Gate 1 closes at the end of Phase 3. |

## Reading the 13 Gate 1 blockers

| Count | Blocker | Closed by |
| :-- | :-- | :-- |
| 4 | Decisions 5, 8, 9, 10 | Vasan and Engineer B, by Jan 5 |
| 8 | `TODO` in `oasf.domain` and the agents' `oasf_skills` | Phase 3, Engineer B |
| 1 | `frozen: false` | End of Phase 3 |

Anything else in that list is a regression and blocks the merge.

## What a failure looks like

| Symptom | Likely cause | Where to look |
| :-- | :-- | :-- |
| `WP coverage mismatch` | A work package added without an owner | `owners` in the contract; 21 WPs, exactly 7 each |
| `policy does not allow it` | An agent gained a call without the matching grant | Add the call and the grant in the same PR |
| `grants '<target>' with no matching call` | Policy drift: a grant nobody uses | Either the call was dropped or the grant was pasted in. A human decides which. |
| `versions.yaml a2a.protocol ... does not match` | A pin changed on one side only | `versions.yaml` and `protocols.a2a_version` must agree |
| `SAFETY: MCP tool ... is human-only` | Approval drifted back onto MCP | It belongs in `approval_cli` |

## What the checks caught in this phase

The new dead-grant check found real drift that had been in the contract since the scaffold: `policy.allow.supervisor` granted `agent:adk_stretch` while `agents.supervisor.calls_agents` never listed it. The grant was removed. WP 9 adds the call and the grant together if the stretch agent is built.

## Timing

| Run | Duration | Environment |
| :-- | :-- | :-- |
| Full gate run | Under 5 seconds | Linux, Python 3.12.11 |
| Clone to green | Not yet measured on a second machine | Engineer A and Engineer B measure before Jan 5 |

## Safety tests touched

The five Phase 7 safety tests are not written yet. Three of their contract-level preconditions are already enforced by `make contract` and must stay green from here:

- `sdwan_inventory` is `read_only`.
- `change_staging` holds no credentials.
- No MCP tool is `human_only`; approval lives in `approval_cli` with its own credential and `writes_sdwan: false`.
