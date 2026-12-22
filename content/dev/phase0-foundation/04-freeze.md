# Phase 0: pins and freeze

## Pins set in this phase

Confirmed against release pages on Dec 21, 2026. The source of truth is the `agntcy-app-sdk` 0.7.0 lock, not "latest on PyPI".

| Item | Pinned | Latest available, deliberately not used |
| :-- | :-- | :-- |
| `agntcy-app-sdk` | 0.7.0 (PyPI, 2026-11-10) | same |
| `a2a-sdk` | 1.2.3 | 1.4.1 |
| `ioa-observe-sdk` | 1.1.0 | 1.1.3 |
| `slim-bindings` | 3.3.9 (PyPI, 2026-10-27) | 3.7.0 |
| SLIM node | 3.4.6 (release `slim-v3.4.6`, 2026-10-20) | 3.6.1 |
| Agent Directory | 1.9.2 (2026-11-25) | same |
| OASF schema | 1.1.0 | |
| A2A protocol | 1.0 | |
| Python | 3.12 | |

Taking a newer release would break the App SDK lock. Do not upgrade one pin without re-reading the lock.

## Still TBD

| Item | Owner | Due |
| :-- | :-- | :-- |
| coffeeAGNTCY commit | Engineer A | WP 1, Jan 5 |
| Every image digest | Engineer A | Before Gate 2, Jan 12 |
| Identity version | Vasan | WP 10, after the Jan 5 spike |
| OTel collector image | Engineer A | WP 15 |
| LangGraph version | Vasan | WP 7, with the first Supervisor PR |

## Open compatibility question

Neither the `slim-v3.4.6` release notes nor the `slim-bindings` 3.3.9 page states a node-to-bindings compatibility matrix. The pairing is chronologically coherent, one week apart, and 3.3.9 is what App SDK 0.7.0 requires. `versions.yaml` records `compatibility_validated: false`. Engineer A validates node 3.4.6 against bindings 3.3.9 in Phase 2 and sets that flag.

## Topology

None. Phase 0 is repo and toolchain only. Per-pair topology starts in Phase 2.

## Reset

No state to reset. To rebuild the local toolchain:

```bash
make clean
make install PY=python3.12
```

`make clean` removes only this project's build artefacts: the venv, `.pytest_cache`, `.ruff_cache` and `__pycache__` directories under the repo.

## Undo

| Step | Undo | Tested |
| :-- | :-- | :-- |
| `make install` | `make clean` | Yes, Dec 21 |
| Contract edits | `git revert` on the branch; `make contract` must pass after | Yes, via CI on the PR |

No step in this phase changes anything outside the repo.

## Freeze rule

Pins are set now and change only with a deliberate PR that updates `versions.yaml`, the plan line and this file together. **No version changes after Gate 4, Jan 18.**
