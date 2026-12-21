# MCP servers

Signatures are fixed in `interfaces/contract.yaml` under `mcp_servers`.

## sdwan_inventory (WP 5, Engineer B)

Read-only access to vManage for the Inventory agent.

| Tool | Params | vManage call |
| :-- | :-- | :-- |
| `get_devices` | none | `GET /dataservice/device` |
| `get_control_connections` | `system_ip` | control connections by device |
| `get_bfd_sessions` | `system_ip` | BFD sessions by device |

- Login and XSRF token are held inside the server; re-login on session expiry.
- Outputs are trimmed to the fields in the contract's `returns` so LLM context and rate limits stay small.
- Credentials come from `VMANAGE_*` in `.env`. The account is read-only.
- Contract tests run against live vManage daily from Jan 6.

## change_staging (WP 12, Engineer B)

Records proposed changes. There is no code path that applies a change to SD-WAN.

| Tool | Who may call | Notes |
| :-- | :-- | :-- |
| `stage_change` | `remediation` agent | Idempotent on `request_id`; stores diff, sites and rollback |
| `approve_change` | Human only | Writes an audit entry; changes nothing on SD-WAN |
| `reject_change` | Human only | Writes an audit entry with the reason |

Unit tests must cover both the approve and the deny path.
