# Phase 2: SLIM fabric and the echo template, build overview

| | |
| :-- | :-- |
| Phase | 2 |
| Tracker | T04 |
| Work package | 2 |
| Owner | Engineer A |
| Depends on | Phase 0 |
| Target date | Jan 5 |
| Status | Built and validated Dec 21 |

Phase 2 delivers no lab of its own. SLIM carries Labs 1 to 6, so this content is a build runbook, not learner material.

## What this phase delivers

- Seven SLIM nodes, one per pair plus a spare, data plane only, pinned by digest.
- A per-pair MLS shared secret, with no default anywhere in the code.
- `agents/_echo/`: the smallest possible A2A agent on SLIM. **Every later agent copies this folder.**
- `netops_common.slim`: per-pair transport settings, free of any SDK import.
- Three validations, green: echo works per pair, cross-pair is refused, bodies are unreadable at the node.

## Concepts

Hierarchical names, sessions, MLS end-to-end encryption, routing nodes that never see plaintext, and A2A as the language with SLIM as the transport.

## Dependencies

Phase 0 only. This phase unblocks Phase 5 (Inventory agent) and Phase 6 (Supervisor), which are the critical path.

## Exit check

From `docs/BUILD_PLAN.md`:

> all three tests green

Met. `make test-slim` runs 6 tests: the three required, plus a settings-level check and a control test that validates the capture method itself.

## Open items

| Id | Decision | Effect here |
| :-- | :-- | :-- |
| 5 | Hosting platform | No default. Built and tested locally with compose, which is the plan's instruction until it closes. The node config gains a TLS source block when it does. |

## Walked by

| Who | Date | Environment | Result |
| :-- | :-- | :-- | :-- |
| | | | Pending. Engineer A to follow `01-install.md` on a clean machine before Jan 5. |
