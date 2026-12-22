# coffeeAGNTCY: what it wires, and where it differs from our build

Read against coffeeAGNTCY **0.5.1**, commit `aa008ee13ea33210711fa3b7f27775bcdc5d5a3a`, on Dec 21, 2026. Pins in `versions.yaml` under `coffeeagntcy`.

Purpose: coffeeAGNTCY is AGNTCY's reference app. Lab 1 runs it so learners see the whole stack working before we build anything. These notes record how it wires each component, so later phases copy real patterns instead of guessing, and record where it is behind our pins, so nobody copies a stale one.

## The two apps

| | Corto | Lungo |
| :-- | :-- | :-- |
| Shape | Two agents: Exchange, Farm | Many: supervisor, farms, logistics, recruiter, supply chain |
| Transport | SLIM by default, NATS switchable | Same |
| Identity | None | Optional TBAC, off by default |
| MCP | None | Weather and payment MCP servers |
| Use in Lab 1 | The main exercise | Shown, not driven by learners |

Lab 1 drives Corto. Corto is the smallest complete example of the pattern our Supervisor uses: one agent decides, another agent answers, A2A over SLIM between them.

## How it wires each component

### App SDK

One factory per process, named for the agent:

```python
AgntcyFactory("corto.farm_agent", enable_tracing=True)
```

The farm opens one `create_app_session()` per transport it advertises, and binds the same request handler to each:

```python
session.add_a2a_card(agent_card, request_handler).with_factory(factory)
```

The exchange does not pick a transport. It asks the factory for a client bound to the farm's card:

```python
A2AClientFactory.create(farm_agent_card)
```

which takes the **first entry** of `card.supported_interfaces`. Adding or swapping a transport is a card edit, not a code change.

This is the same mechanism Phase 2 hit from the other side: a card with no `supported_interfaces` fails negotiation with `No compatible transports`. Corto is the worked example of getting it right.

### SLIM

Corto's agents reach SLIM at `slim:46357` inside the compose network. Names are flat and dotted (`corto.farm_agent`, `lungo.colombia_farm`), and MCP topics are flat strings (`lungo_weather_service`).

**coffeeAGNTCY has no multi-tenancy.** One SLIM node, one trust domain, one set of agents. That is correct for a demo and wrong for twelve learners in six pairs, which is why our stack adds:

- one node per pair (A1),
- hierarchical `criterion/netops-pairNN/<agent>` names,
- a distinct MLS shared secret per pair (A2).

Do not copy coffeeAGNTCY's naming. Use `netops_common.naming.slim_name()`.

The shared secret handling is worth copying in spirit and tightening in practice. coffeeAGNTCY requires at least 32 characters and the same value for every peer, and its node does not check it: the secret authenticates peers to each other. It also ships `SLIM_ALLOW_PLACEHOLDER_SECRET`, which lets agents fall back to the App SDK's **public** placeholder. Its own compose defaults that to `true`. Our `platform/coffeeagntcy/env.template` sets it `false`, and `netops_common.slim` refuses the placeholder by value, because a secret published in a package isolates nothing.

### A2A

Corto carries A2A over SLIM. The farm advertises its card; the exchange binds a client to it.

**The farm's OASF record still declares `protocolVersion: "0.3.0"`.** We pin A2A 1.0, and `tools/check_contract.py` fails the build if `interfaces/contract.yaml` and `versions.yaml` disagree on it. Lab 1 therefore shows a 0.3 card while Labs 2 to 6 build 1.0 cards. Call this out in the debrief rather than letting a learner copy the version.

### OASF and the Directory

Corto serves two static OASF records over HTTP:

```
GET /agents/flavor-profile-farm-agent/oasf
GET /agents/exchange-supervisor-agent/oasf
```

The farm record, which the Lab 2 debrief reads, carries:

| Field | Value |
| :-- | :-- |
| `schema_version` | `1.1.0`, the same OASF version we pin |
| `skills[].id` | `150103`, `reasoning_planning/logical_reasoning/analytical_reasoning` |
| `domains[].id` | `1502`, `hospitality_and_tourism/food_and_beverage` |
| `modules[]` | one entry, `integration/a2a`, holding `card_data` and `card_schema_version` |
| `card_data.skills[0].id` | `estimate_flavor`, with `examples` and `tags` |

`tests/acceptance/test_labs.py::test_lab1_corto_serves_its_agent_records` asserts every one of these, so an upstream change surfaces as a failing test rather than a broken debrief.

**No coffeeAGNTCY agent calls the Directory.** Lungo's compose runs `dir-apiserver` and `dir-mcp`, but no agent imports `agntcy_dir` or shells to `dirctl`: records are static files, and the exchange knows the farm's address from configuration. Discovery by OASF skill, which is the whole point of our Lab 3, is **not** demonstrated by coffeeAGNTCY. Do not look for a pattern to copy there; Phase 4 builds it.

### Identity

Corto has none. Lungo has optional TBAC, `IDENTITY_AUTH_ENABLED=false` by default, with a per-service API key variable (`IDENTITY_SERVICE_API_KEY_<SERVICE>`).

Our Lab 5 goes further on purpose: badge verification on the **receiving** side (A5, rule 4), not an API key read by the caller. Lungo's shape is a useful reference for wiring, not for the control.

### Observability

Decorators from `ioa_observe.sdk`: `@agent`, `@tool`, `@graph`. `session_start()` begins a new trace session per prompt, which is what makes a run readable as one trace instead of scattered spans.

The pipeline is OTel collector to ClickHouse, read by Grafana and by MCE (`ghcr.io/agntcy/mce:1.2.1`) through an API layer. **We export to Splunk instead** (decision 10 is open on the product), so copy the decorator and `session_start()` usage, not the exporter configuration.

## Version drift

Every line is behind our pins. The plan anticipated one gap, Directory 1.8.1. There are eight.

| Component | coffeeAGNTCY 0.5.1 | Ours | Gap |
| :-- | :-- | :-- | :-- |
| SLIM node | 2.2.0 | 3.4.6 | **Major** |
| slim-bindings | 2.2.0 | 3.3.9 | **Major** |
| A2A protocol | 0.3.0 | 1.0 | **Major** |
| App SDK | 0.6.1 | 0.7.0 | Minor |
| a2a-sdk | 1.1.0 (corto), 1.2.3 (lungo) | 1.2.3 | Corto behind |
| agntcy-dir | 1.8.1 | 1.9.2 | Minor |
| dir-apiserver | v1.8.0 | v1.9.2 | Minor |
| ioa-observe-sdk | 1.0.49 | 1.1.0 | Minor |

Consequences that matter:

1. **Two SLIM major versions are running on one workstation.** Corto's 2.2.0 node and our 3.4.6 nodes are separate stacks on separate networks and never speak to each other. They do collide on host port 46357, so `platform/coffeeagntcy/compose.override.yaml` moves Corto's to **46457**. Lab 1 and the pair fabric can then run at the same time.
2. **Code written against Corto will not run on our stack.** a2a-sdk 1.1.0 to 1.2.3 changed the A2A types to protobuf. Treat Corto as an architecture reference, not a snippet source.
3. **Upstream ships `:latest` app images.** A workshop cannot use a moving tag, so the override pins all three Corto images by digest.

## What we take, and what we leave

| Take | Leave |
| :-- | :-- |
| Card-driven transport selection via `A2AClientFactory` | Flat, single-tenant SLIM names |
| One App SDK session per advertised interface | `SLIM_ALLOW_PLACEHOLDER_SECRET=true` |
| `@agent`, `@tool`, `@graph` and `session_start()` | ClickHouse and Grafana export path |
| LangGraph node per agent | A2A 0.3 cards |
| Shared secret of at least 32 characters, same for peers | Its absence of per-tenant isolation |
| The farm OASF record as the Lab 2 shape | Static records in place of Directory discovery |
