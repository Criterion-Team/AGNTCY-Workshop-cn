# Lab 1: coffeeAGNTCY, build overview

| | |
| :-- | :-- |
| Phase | 1 |
| Tracker | T03 |
| Work package | 1 |
| Owner | Engineer A |
| Depends on | Phase 0 |
| Target date | Jan 5 |
| Status | Built Dec 21. One blocker: no LLM provider. |

## What this lab delivers

Learners see the whole AGNTCY stack working before we build any of it. Corto is two agents, Exchange and Farm, talking A2A over SLIM, serving OASF records, traced end to end.

Nothing here is our code. The point is the pattern, and a working reference to compare against when Lab 4 does the same thing for SD-WAN.

## What landed

| Path | Purpose |
| :-- | :-- |
| `scripts/coffeeagntcy.py` | fetch, up, status, down, clean against the pinned commit |
| `scripts/preflight.py` | Read-only machine check before the day |
| `platform/coffeeagntcy/compose.override.yaml` | Pins images by digest, moves SLIM off a colliding port |
| `platform/coffeeagntcy/env.template` | Our env template, placeholder secret refused |
| `docs/coffeeagntcy-notes.md` | How it wires each component, and the eight version gaps |
| `versions.yaml` | `coffeeagntcy` block: tag, commit, three digests, upstream pins |

## Exit check

From `docs/BUILD_PLAN.md`:

> clone to Corto and Lungo answering the sample prompts in under 10 minutes on the target environment

**Partly met.** Everything up to the LLM call is validated. The answer path is blocked on decision 9.

| Step | Status |
| :-- | :-- |
| Fetch at the pinned commit | Validated |
| Pull images by digest | Validated, 4 of 4 |
| Start Corto, reach healthy | Validated, 120 s for all 10 services |
| Serve sample prompts and OASF records | Validated, asserted in the acceptance test |
| Answer a prompt | **Blocked.** `litellm.BadRequestError: LLM Provider NOT provided` |

## Open items

| Id | Decision | Effect here |
| :-- | :-- | :-- |
| 9 | LLM provider | **Blocks the lab.** No provider, model or key is chosen. Corto drives every provider through litellm's `LLM_MODEL`, so one key finishes it; no code changes. |

Lungo is not driven by learners. It is shown. Its supply chain and recruiter profiles need the same LLM key.

## Walked by

| Who | Date | Environment | Result |
| :-- | :-- | :-- | :-- |
| | | | Pending. Engineer A to follow `01-install.md` on a clean machine before Jan 5. |
