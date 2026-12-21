# Contributing

## Branches

- `main` is protected. No direct pushes.
- Branch names: `wp<NN>-<short-name>`, for example `wp05-mcp-sdwan-inventory`.
- Keep branches short-lived. Merge as soon as the WP's own tests pass.

## Reviews

One reviewer per merge, on a fixed rotation:

| Author | Reviewer |
| :-- | :-- |
| Vasan | Engineer B |
| Engineer A | Vasan |
| Engineer B | Engineer A |

Review within one working day. After Gate 1, any change to `interfaces/contract.yaml` also needs Vasan's approval.

## Before you open a PR

```bash
make test
make contract
make lint
```

CI runs all three, plus a secret scan. A PR that changes a name or signature updates `interfaces/contract.yaml` in the same PR.

## Tags

Each lab gets three tags, cut by WP 19:

| Tag | Meaning |
| :-- | :-- |
| `labN-start` | What learners clone at the start of lab N |
| `labN-solution` | Finished state; must pass `tests/acceptance` for lab N |
| `labN-catchup` | Start of lab N+1 for a pair that fell behind |

## Gates

| Gate | Date | Pass line |
| :-- | :-- | :-- |
| 1 | Dec 21 | `make gate1` passes; contract frozen; WP 1, 2, 3 merged |
| 2 | Jan 12 | Every `labN-solution` tag green in the acceptance suite |
| 3 | Jan 14 | Dry run 1: labs end to end within time; load test passes |
| 4 | Jan 18 | Code and versions frozen |
| 5 | Jan 19 | Go/no-go; live vs fallback decided |

## Secrets

vManage, LLM and Splunk credentials go in `.env` or the secret store. Never in prompts, OASF records, A2A cards, logs or the repo. `netops_common.tracing.redact()` runs before any export.
