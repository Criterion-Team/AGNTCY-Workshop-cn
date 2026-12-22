# Phase 0: foundation, build overview

| | |
| :-- | :-- |
| Phase | 0 |
| Tracker | T01, T02, T03, T06 |
| Owner | Vasan |
| Depends on | Nothing. This is the root of the dependency graph. |
| Target date | Dec 21, 2026 |
| Status | Done, Dec 21 |

Phase 0 delivers no lab, so it has no participant content. It delivers the repo three people can build in parallel from.

## What this phase delivers

- A contract at `1.0.0-rc2` that matches the v2 plan, with the four no-default decisions isolated as the only open items.
- Version pins taken from the `agntcy-app-sdk` 0.7.0 lock and confirmed against release pages.
- A toolchain where `make test`, `make contract` and `make lint` run on the venv interpreter and cannot silently pass on the wrong Python.
- Nine repo bugs fixed, each with a test that failed first.

## Concepts

None learner-facing. The contract is the concept the engineers need: every shared name, signature, policy entry and trace field comes from `interfaces/contract.yaml`, and `tools/check_contract.py` is the gate that keeps code and contract in step.

## Dependencies

None. Every other phase depends on this one.

## Exit check

From `docs/BUILD_PLAN.md`:

> `make test`, `make contract`, `make lint` green; `make gate1` lists only decisions with no default; every engineer clones and runs tests in under 10 minutes.

Met on Dec 21. `make gate1` reports decisions 5, 8, 9 and 10, which are the four with no default, plus the OASF `TODO`s that Phase 3 fills and `frozen: false`. Gate 1 closes at the end of Phase 3, not here.

## Open items after this phase

| Id | Decision | Blocks |
| :-- | :-- | :-- |
| 5 | Hosting platform | Phase 2 deployment. Build and test locally with compose until decided. |
| 8 | Second framework for Troubleshooting and Compliance | Phase 6. Pick with Engineer B on Jan 5. |
| 9 | LLM provider, model, per-pair keys | Phase 6 load numbers. |
| 10 | Splunk product | Phase 8 export config. |

## Walked by

| Who | Date | Environment | Result |
| :-- | :-- | :-- | :-- |
| | | | Pending. Engineer A and Engineer B each clone and run `01-install.md` before Jan 5. |
