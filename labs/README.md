# Labs

Learner-facing starter material. Each lab folder holds the files learners edit, and the matching tags (`labN-start`, `labN-solution`, `labN-catchup`) mark the states they move between. The done-when check for each lab lives in `tests/acceptance/test_labs.py`.

| Folder | Done when | Depends on |
| :-- | :-- | :-- |
| `lab1-coffeeagntcy` | Corto and Lungo answer the sample prompts in under 10 minutes from clone | WP 1, 2 |
| `lab2-oasf` | Farm record and SD-WAN Inventory record pass dirctl validation against OASF 1.1.0 | WP 3 |
| `lab3-directory` | Record published on peer 1 is found by skill from peer 2 and pulled by CID | WP 3, 4 |
| `lab4-agents-mcp` | Supervisor answers "Why is the branch slow?" with live BFD and control data in under 60 s | WP 5, 6, 7, 8 |
| `lab5-identity-tbac` | Badges verify; Inventory calling stage_change is denied; approval writes an audit entry and changes nothing | WP 10, 11, 12 |
| `lab6-observability` | One trace_id in Splunk end to end; no secrets in events; inject and restore return the edge to start | WP 14, 15, 16 |

Labs 4, 5 and 6 build on each other. A pair that falls behind checks out the previous lab's `catchup` tag.
