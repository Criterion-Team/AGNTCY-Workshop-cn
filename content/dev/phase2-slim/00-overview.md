# Phase 2: SLIM fabric and the echo template, build overview

| | |
| :-- | :-- |
| Phase | 2 |
| Tracker | T04 |
| Work package | 2 |
| Owner | Engineer A |
| Depends on | Phase 0 |
| Target date | Jan 5 |
| Status | Built and validated Dec 21. Clean-machine walk Dec 22 found two defects, both fixed. |

Phase 2 delivers no lab of its own. SLIM carries Labs 1 to 6, so this content is a build runbook, not learner material.

## What this phase delivers

- Seven SLIM nodes, one per pair plus a spare, data plane only, pinned by digest.
- A per-pair MLS shared secret, with no default anywhere in the code.
- `agents/_echo/`: the smallest possible A2A agent on SLIM. **Every later agent copies this folder.**
- `netops_common.slim`: per-pair transport settings, free of any SDK import.
- `netops_common.env`: loads `.env` into an agent process. Nothing else in the repo reads it.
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
| Vasan | Dec 22 | Second Linux host, fresh clone and venv | Two defects, both fixed on `wp02-slim-host-endpoints`. See below. |
| | | | Still pending for Engineer A, on a clean machine, against the fixed content, before Jan 5. |

### What the Dec 22 walk found

The content was followed as written and the echo agent did not run. Neither defect was visible on the machine it was built on, because that shell already had the right variables exported.

1. **`.env` never reached the agent.** It was read only by `make up`, through `docker compose --env-file`. An agent started from a shell got nothing from it, so the failure looked like a missing secret in a correctly configured repo, and a second terminal could disagree with the first. Fixed: `main()` loads it, real environment variables still win.
2. **The default endpoint cannot work from the host, and failed silently.** `http://slim-pairNN:46357` resolves only inside the compose network. The SLIM client calls that transient and retries forever at WARN level, after the agent has already printed `listening`. Fixed: `slim.check_endpoint()` runs before the transport and names the variable to set; `.env.example` and `01-install.md` step 3 now carry the host endpoints.

Both are template defects, not echo defects: every agent in Phases 5 to 8 copies this folder. Finding them now costs one branch. Finding them in Phase 6 would have cost five agents.
