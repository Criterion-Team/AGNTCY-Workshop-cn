# Lab 1: end-to-end test

## Acceptance tests

`tests/acceptance/test_labs.py`, two tests:

| Test | Needs |
| :-- | :-- |
| `test_lab1_corto_serves_its_agent_records` | Corto running |
| `test_lab1_coffeeagntcy_answers_sample_prompts` | Corto running **and** an LLM key |

Both skip, rather than fail, when their precondition is missing, so a red run always means a real defect. The skip reason names the fix.

## Procedure

```bash
make preflight
make coffee-fetch     # fill in the LLM settings, then:
make coffee-up
make acceptance
```

## Result on Dec 21

```
1 passed, 6 skipped
SKIPPED tests/acceptance/test_labs.py:94: no LLM_MODEL in the Corto .env
        (decision 9 is open). The stack runs and serves its records without
        one, but cannot answer a prompt.
```

`test_lab1_corto_serves_its_agent_records` passed against a live Corto. It asserts:

- `/health` returns `ok`;
- `/suggested-prompts` returns a non-empty list of non-empty strings;
- the farm OASF record has `schema_version 1.1.0`, skill `150103`, domain `1502`;
- its `integration/a2a` module carries `card_data` whose first skill is `estimate_flavor`;
- that card still declares `protocolVersion 0.3.0`.

That last assertion is deliberate. We pin A2A 1.0. Asserting the upstream 0.3.0 keeps the drift visible: when coffeeAGNTCY moves, this test fails and someone re-reads `docs/coffeeagntcy-notes.md` instead of discovering the gap in front of learners.

## The test is not vacuous

Checked three ways:

| Check | Result |
| :-- | :-- |
| Against the live stack | 1 passed |
| With `CORTO_API` pointed at a dead port | 7 skipped, 0 passed. The guard works, so a stopped stack cannot look green. |
| With `schema_version` mutated to `9.9.9` | `AssertionError: assert '1.1.0' == '9.9.9'`. It reads the real record. |

## What is still unproven

The prompt round trip. Observed failure with no key, which is the correct failure and confirms everything before the LLM works:

```
HTTP 500
{"detail":"Operation failed: litellm.BadRequestError: LLM Provider NOT
provided. Pass in the LLM provider you are trying to call. You passed model="}
```

Request reached the exchange, the exchange reached its LLM call. Transport, A2A wiring, routing and serialisation are all exercised by that path.

The exit check's "under 10 minutes from clone" is therefore **not measured end to end**.

## Timing so far

| Step | Measured |
| :-- | :-- |
| `coffee-fetch` at the pin | 11 s |
| Pull 4 images by digest | Varies with the link. Pre-pull before the day. |
| `coffee-up` (all 10 services) to `/health` returning ok | 120 s |
| Core three only (slim, farm, exchange) | 85 s |
| `make acceptance` | under 1 s |

Two minutes of startup out of a 10-minute budget leaves room, but only if images are already local. The first pull of the observability images took several minutes on a fast link. Pre-pull on every machine: `make preflight` reports whether they are.

`make coffee-up` starts all ten services, including ClickHouse, Grafana, the OTel collector and MCE. Lab 1 itself needs only `slim`, `farm-server` and `exchange-server`, which reach healthy in 85 s. Keep the full set: Lab 6 compares our Splunk path against this one.
