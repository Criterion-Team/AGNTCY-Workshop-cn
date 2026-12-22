# Phase 2: end-to-end test

## Acceptance test

No lab acceptance test. Phase 2 is validated by `tests/integration/test_slim_fabric.py`, which maps to the build plan's three exit-check tests.

## Preconditions

```bash
make up          # seven nodes
make slim-health # 7/7 nodes answering
```

`.env` must hold a distinct secret for at least pair01 and pair02. The suite skips, rather than fails, if nodes are down or secrets are missing, so a red run always means a real defect.

The suite sets the host endpoints for its own subprocesses through `slim.host_endpoint_env()` and drops any global `SLIM_ENDPOINT`, so it passes on a machine whose `.env` predates step 3 of the install, and a stray global endpoint cannot quietly point all seven pairs at one node.

## Procedure

```bash
make test-slim
```

Runs in about 90 seconds. Each agent is a subprocess, because one process can hold only one SLIM connection.

## What a pass looks like

```
6 passed
```

| Test | Validates |
| :-- | :-- |
| `test_echo_answers_on_its_own_pair[pair01]` | Echo works, and the reply names pair01's agent |
| `test_echo_answers_on_its_own_pair[pair02]` | Same for pair02, so the fabric is genuinely per pair |
| `test_pair01_cannot_get_a_reply_from_pair02s_agent` | Cross-pair refused |
| `test_a_pair_cannot_build_another_pairs_transport_without_its_secret` | The settings cannot even be built |
| `test_message_bodies_are_not_readable_at_the_node` | Payload is not plaintext on the wire |
| `test_the_capture_would_catch_plaintext_if_it_were_there` | The capture method itself works |

## How the cross-pair test avoids a false pass

A test that passes because the node is down would validate nothing. The pair01 client is pointed at **pair02's node** while still holding **pair01's secret**, and the test asserts three things:

1. The output shows the client reached `127.0.0.1:46358`, pair02's node.
2. The client failed.
3. No `netops-pair02/_echo: ping-<marker>` reply appears anywhere.

Observed behaviour: the client connects (`client connected endpoint=http://127.0.0.1:46358`) and then times out. The block is at the MLS layer, not a refused connection. That distinction is the whole point of the test.

## How the plaintext test avoids a false pass

A recording TCP proxy sits between the client and the node, so the captured bytes are exactly what the node receives. The test sends a unique marker, then asserts the marker does not appear in the capture, and separately asserts the capture is non-empty. A companion test feeds a known marker into the same search to validate the search can match at all.

## What a failure looks like

| Symptom | Likely cause | Where to look |
| :-- | :-- | :-- |
| All tests skip | Nodes down or secrets missing | `make slim-health`, then `.env` |
| `cannot resolve SLIM endpoint 'http://slim-pairNN:46357'` | Running an agent by hand without step 3 of the install. Not a suite failure. | The message names the variable to set. |
| `echo server for pairNN exited early` | Bad secret, or node unreachable | The captured server output in the failure |
| Cross-pair test fails on assertion 1 | pair02's node not running | `make up` |
| Cross-pair test fails on assertion 2 or 3 | **Isolation is broken.** Stop and investigate. | Secrets identical across pairs? MLS disabled? |
| Plaintext test fails | **Payload is readable at the node.** Stop. | Is MLS actually on in the session? |

The last two are safety failures, not flakes. Do not retry past them.

## Timing

| Run | Duration | Environment |
| :-- | :-- | :-- |
| `make test-slim`, 6 tests | 88 s | Linux, Docker 29.4.0, Python 3.12.11 |
| Single echo round trip | Under 1 s after a 7 s agent start | Same |

The 7-second agent start is the SLIM connection and session setup. It matters for Phase 6's 60-second budget: agent startup is not in the request path, but provisioning must have agents already running before a learner asks anything.
