# Agents

Five agents plus an optional stretch agent. Names, skills, who they call and what they may call are fixed in `interfaces/contract.yaml`.

| Agent | WP | Owner | Framework | Calls |
| :-- | :-- | :-- | :-- | :-- |
| `supervisor` | 7 | Vasan | LangGraph | inventory, troubleshooting, compliance, remediation (A2A over SLIM) |
| `inventory` | 6 | Engineer B | LangGraph | `sdwan_inventory` MCP tools |
| `troubleshooting` | 8 | Engineer B | Second framework | none |
| `compliance` | 8 | Engineer B | Second framework | none |
| `remediation` | 12 | Engineer B | LangGraph | `change_staging.stage_change` |
| `adk_stretch` | 9 | Vasan | Google ADK | none (decision 3) |

## Every agent must

1. Register on SLIM as `slim_name(<agent>, PAIR_ID)`.
2. Serve an A2A card whose skills match its OASF record in the Directory.
3. Call `enforce(caller, target)` before every delegation or tool call.
4. Read trace context with `tracing.from_a2a_metadata()` and pass it on with `tracing.to_a2a_metadata()`.
5. Hold no vManage credentials. Only `mcp_servers/sdwan_inventory` does.

One folder per agent: `agent.py`, `card.json` (generated from the contract), `record.json` (OASF), `tests/`.
