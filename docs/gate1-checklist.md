# Gate 1 checklist (Dec 21)

Gate 1 closes when `make gate1` prints "Gate 1 ready" and the items below are ticked.

## Decisions (record the answer in `interfaces/contract.yaml`, then delete the entry from `decisions_pending`)

- [ ] 1. Engineer names for Engineer A and Engineer B (update `owners`)
- [ ] 2. Headcount: 12 learners, 6 pairs + 1 spare (`environment.pairs`)
- [ ] 3. ADK stretch in or out (`agents.adk_stretch.enabled`)
- [ ] 4. Live Splunk vs trace set only; DefenseClaw in or out
- [ ] 5. Hosting platform for the lab portal and pair environments
- [ ] 6. TBAC expansion, Tool-Based or Task-Based (`policy.tbac_name`)
- [ ] 7. A2A protocol version, 0.3.0 or 1.0 (`protocols.a2a_version`, `versions.yaml`)

## Interfaces

- [ ] OASF 1.1.0 domain and skill IDs per agent, validated with dirctl (WP 3, Engineer B)
- [ ] MCP tool signatures reviewed against live vManage responses (Engineer B)
- [ ] Trace fields and Splunk index names agreed with Engineer A
- [ ] `frozen: true` and `contract_version: "1.0.0"`

## Platform base merged

- [ ] WP 1: coffeeAGNTCY at a pinned commit (Engineer A)
- [ ] WP 2: SLIM node running, naming scheme registered (Engineer A)
- [ ] WP 3: OASF record template and farm record (Engineer B)

## Repo

- [x] Layout, branch rules, tag names, review rotation
- [x] Contract file, checker and CI
- [x] Shared library: SLIM naming, TBAC check, trace context, redaction
- [ ] Repo pushed and `main` protected
