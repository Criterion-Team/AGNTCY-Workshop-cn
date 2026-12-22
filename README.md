# AGNTCY in Practice: lab code

Lab code and scripts for the one-day Criterion Networks workshop on AGNTCY (Jan 20, 2027). The six labs build one SD-WAN storyline: a Supervisor agent answers "Why is the branch slow?" by finding agents in the Directory, verifying their identity, delegating over A2A on SLIM, reading live vManage data through a read-only MCP server, staging a fix for human approval, and tracing every hop into Splunk.

## Labs

| Lab | Topic | Mode | Folder | Work packages |
| :-- | :-- | :-- | :-- | :-- |
| 1 | Run coffeeAGNTCY | Hands-on | `labs/lab1-coffeeagntcy` | 1, 2 |
| 2 | Read and write OASF records | Hands-on | `labs/lab2-oasf` | 3 |
| 3 | Publish and search across Directory peers | Hands-on | `labs/lab3-directory` | 3, 4 |
| 4 | Agents and MCP over SLIM | Hands-on | `labs/lab4-agents-mcp` | 5, 6, 7, 8, 9, 21 |
| 5 | Identity badges, TBAC and approval | Guided | `labs/lab5-identity-tbac` | 10, 11, 12, 13 |
| 6 | Trace, inject and restore | Hands-on | `labs/lab6-observability` | 14, 15, 16, 17 |

Cross-lab: provisioning and reset (WP 18), tags (WP 19), acceptance suite (WP 20).

## Layout

```
interfaces/contract.yaml   single source of truth for names, signatures, policy, trace fields
versions.yaml              pinned component versions and image digests
shared/netops_common/      contract loader, SLIM naming, TBAC check, trace context and redaction
agents/                    supervisor, inventory, troubleshooting, compliance, remediation
mcp_servers/               sdwan_inventory (read-only), change_staging (stage only)
platform/                  compose for SLIM, Directory peers, Identity, OTel collector
policies/                  TBAC policy files generated from the contract
labs/labN-*/               starter code and fixtures per lab
content/dev/               build runbooks: install, build, end-to-end test, freeze
content/participant/       learner exercises against the frozen, tested code
scripts/                   provision, reset, inject, restore
tests/unit/                runs on every merge
tests/acceptance/          one done-when check per lab, nightly from Jan 11
tools/check_contract.py    contract validation, plus the Gate 1 check
```

## Quick start

```bash
make install        # Python deps into .venv
make test           # unit tests
make contract       # structural contract check (CI runs this)
make gate1          # fails until every decision and TODO in the contract is closed
```

Copy `.env.example` to `.env` and fill it in. Never commit `.env`.

## Rules that matter

- **Names come from the contract.** Build SLIM names with `netops_common.slim_name()`, never by hand.
- **Controls live in code.** Every delegation and tool call goes through `netops_common.enforce()` first. vManage credentials are read-only and live only in the MCP server's environment.
- **No path applies a change to SD-WAN.** `stage_change` on MCP records a request and nothing else. Approve and reject are a separate CLI, `scripts/approve_change.py`, with its own credential; no MCP server exposes them, so no agent can reach them.
- **Pin everything.** No version changes after Gate 4 (Jan 18).
- **Every script has an undo.** Provision has reset, inject has restore.

See `CONTRIBUTING.md` for branches, reviews, tags and gates.
