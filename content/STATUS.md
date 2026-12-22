# Content status

Updated at the end of every phase. A lab is only green when a second person has followed the content on a clean environment.

| Lab | Phase | Owner | Dev content | Participant content |
| :-- | :-- | :-- | :-- | :-- |
| (foundation) | 0 | Vasan | Written Dec 21 | n/a, no lab |
| (slim fabric) | 2 | Engineer A | Written Dec 21, revised Dec 22 | n/a, cross-lab infrastructure |
| lab1-coffeeagntcy | 1 | Engineer A | Written Dec 21 | Written Dec 21 |
| lab2-oasf | 3 | Engineer B | Not started | Not started |
| lab3-directory | 4 | Engineer A | Not started | Not started |
| lab4-agents-mcp | 5, 6 | Engineer B, Vasan | Not started | Not started |
| lab5-identity-tbac | 7 | Vasan, Engineer B | Not started | Not started |
| lab6-observability | 8 | Vasan, Engineers A and B | Not started | Not started |

States: Not started, Draft, Written, Walked (a second person followed it on a clean environment).

## Blockers

| Lab | Blocker | Effect |
| :-- | :-- | :-- |
| lab1-coffeeagntcy | Decision 9, LLM provider, is open | Content is complete and the stack is validated up to the LLM call. The prompt round trip is untested, so the exit check "under 10 minutes from clone" is not measured end to end. One key in one file closes it; no code change. |

## Walks

| Content | Walked by | Date | Result |
| :-- | :-- | :-- | :-- |
| phase2-slim | Vasan | Dec 22 | Two defects in the echo template, both fixed on `wp02-slim-host-endpoints`: `.env` never reached an agent process, and the host could not resolve the contract's in-network endpoint while the agent reported itself listening. Install and build content revised. A clean-machine walk by Engineer A is still owed. |

Phase 9 adds no lab content. It delivers provisioning, reset, the acceptance suite and the lab tags, which `dev/` content for each lab references.
