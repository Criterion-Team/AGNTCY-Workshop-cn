# Lab 1: freeze and reset

## Frozen

| Item | Value |
| :-- | :-- |
| coffeeAGNTCY tag | 0.5.1 |
| Commit | `aa008ee13ea33210711fa3b7f27775bcdc5d5a3a` |
| `corto-farm` | `sha256:7339f8940bdd7ee7fc8116e0378999d85f1a582af25806d476795b3094b0b906` |
| `corto-exchange` | `sha256:9e0d6c7daa8c8b879ce87308cfa58a75c99592edcdbebf173fcf6733c6a755fb` |
| `corto-ui` | `sha256:b03022cd9cd6c6195f5146b87397cb329cae965afce8dc9b02f6fd2d37837b8c` |

All four recorded in `versions.yaml` under `coffeeagntcy`, with the upstream pins coffeeAGNTCY itself uses, so the drift table in `docs/coffeeagntcy-notes.md` can be re-checked without a clone.

`fetch` verifies `HEAD` against the commit and fails if they differ.

## Ports

| Port | Service |
| :-- | :-- |
| 8000 | Exchange API |
| 3000 | UI |
| 9999 | Farm |
| 46457 | Corto SLIM, moved off 46357 by our overlay |

Our pair nodes keep 46357 to 46363. Lab 1 and the pair fabric run together.

## Undo

| Step | Undo | Tested |
| :-- | :-- | :-- |
| `make coffee-up` | `make coffee-down` | Yes, Dec 21, twice |
| `make coffee-fetch` | `make coffee-clean`, removes `.coffeeagntcy/` only | Yes, Dec 21, twice |
| LLM key and SLIM secret in the checkout `.env` | Removed with the checkout by `coffee-clean` | Yes |
| Image pulls | Left in place deliberately. Re-pulling on the day is the risk, not the pull. | n/a |

Nothing reaches outside the repo or the local Docker daemon. Nothing touches SD-WAN.

## Fallback

| If | Then |
| :-- | :-- |
| The LLM provider is unreachable on the day | Lab 1 degrades to the record-serving path: `/health`, `/suggested-prompts` and both OASF records still work and `test_lab1_corto_serves_its_agent_records` still passes. The participant exercise's first three steps hold; the prompt steps do not. |
| ghcr.io is unreachable | Images are already local by digest on every prepared machine. Never re-pull after Jan 18. |
| A machine fails pre-flight on a busy port | Move that pair to the spare, or free the port. `make preflight` names what wants it. |

## Before this is done

1. **Decision 9 must close.** Nothing else blocks the lab, and the fix is one key in one file, no code change.
2. Re-run `make acceptance` with the key present and confirm `test_lab1_coffeeagntcy_answers_sample_prompts` passes, then record the real clone-to-answer time here.
3. Engineer A walks `01-install.md` on a clean machine.
