# Work package briefs

One file per work package that is handed to an engineer to run independently.

A brief states why the work is unblocked now, what to build, the done-when,
the rules most likely to bite, and what to read first. It does not repeat
`CLAUDE.md`; it points at it.

| Brief | WP | Status | Blocked by |
| :-- | :-- | :-- | :-- |
| [wp03-oasf-records](wp03-oasf-records.md) | WP3 | Ready to start | Nothing |

## Not ready to hand out yet

| Work | Blocked by |
| :-- | :-- |
| WP15, OTel collector to Splunk | Decision 10, Splunk product not chosen |
| WP8, second framework agents | Decision 8, framework not chosen |
| WP16, failure inject and restore | Needs SD-WAN edge access |
| WP18, provisioning and reset | Depends on WP4 and WP15 |

WP5, the vManage MCP server, is **not** blocked on the vManage account:
`sdwan_inventory` declares `modes: [live, replay, fault]` with
`default_mode: fault`, and rule 10 says unit tests use fixtures and never
live vManage. The server and its tests can be built offline. Live
credentials are needed only for the contract test at dry run 1 (T38).
