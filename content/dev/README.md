# Build and test content

Audience: the three build engineers. Not for learners.

One folder per lab, named as in `labs/`. Each folder holds five files:

| File | Holds |
| :-- | :-- |
| `00-overview.md` | What this lab delivers, owner, phase, dependencies, exit check |
| `01-install.md` | Install and configure every component, with versions and digests |
| `02-build.md` | The code that lands, where it lives, how to run it locally |
| `03-e2e-test.md` | End-to-end test procedure, expected output, the acceptance test it maps to |
| `04-freeze.md` | What is frozen: pins, digests, topology. Reset and rollback. |

Copy `../_templates/dev-lab/` to start one.

## Rules

- Write it as you build, not after. A runbook written from memory is a runbook that misses the step that cost two hours.
- Every version in `01-install.md` matches `versions.yaml`. If they disagree, `versions.yaml` wins and the content is corrected in the same PR.
- `03-e2e-test.md` names the acceptance test it maps to, for example `tests/acceptance/test_labs.py::test_lab4_supervisor_answers_branch_slow`.
- `04-freeze.md` records the undo for every state-changing step. Rule 9: every state-changing script has an undo, tested twice.
- No secrets. Reference the `.env` key name, never its value.
- A second engineer follows the runbook on a clean environment before the phase is called done. Record who, and when, at the bottom of `00-overview.md`.
