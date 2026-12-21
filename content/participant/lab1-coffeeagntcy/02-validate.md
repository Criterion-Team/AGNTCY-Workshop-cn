# Lab 1 validate

Check the evidence, not your memory of the output. Each row is something you can show someone.

## Evidence checklist

| # | Check | Pass looks like |
| :-- | :-- | :-- |
| 1 | `make coffee-status` | `ok health` and `ok suggested-prompts` |
| 2 | Farm OASF record served | `schema_version` is `1.1.0` |
| 3 | Skills are identifiers, not prose | `skills[].id` is `150103` |
| 4 | Domain declared | `domains[].id` is `1502` |
| 5 | A2A card embedded in the OASF record | A `modules[]` entry named `integration/a2a` |
| 6 | The card names a callable skill | `card_data.skills[0].id` is `estimate_flavor` |
| 7 | Version drift is visible | `card_data.protocolVersion` is `0.3.0`, not `1.0` |
| 8 | A coffee question is answered | Text about Brazilian coffee, not an error |
| 9 | A non-coffee question is handled differently | The Exchange does not delegate it the same way |
| 10 | The Farm only ran when called | A log entry for 8, nothing new for 9 |

Run the same check the build team runs:

```bash
make acceptance
```

`test_lab1_corto_serves_its_agent_records` covers rows 2 to 7. It asserts the exact values above, so if it passes, those rows are confirmed by test and not by eye.

## Answer these before moving on

1. Row 3: the skill is `150103`, not `"analytical reasoning"`. In Lab 3 you will search a Directory of hundreds of records for an agent that can do a job. What does the number give you that the phrase does not?

2. Row 5: the OASF record describes **what the agent can do**. The A2A card inside it describes **how to call it**. Why keep those separate, when one document would be simpler?

3. Row 7: Corto declares A2A 0.3.0. Our stack pins 1.0. You are a Day-2 engineer and a reference app you copied from is two protocol versions behind. What do you check before trusting any snippet from it?

4. Rows 8 and 9: the Exchange decided whether to delegate. That decision came from an LLM. Where would you put a control that stops an agent calling something it should not, given that the decision is made by a model?

Question 4 is the one today is built around. Hold your answer and compare it against Lab 5.

## If a check fails

Tell an instructor. Do not debug it: the environment is frozen and tested, so a failure is information about our build, not a task for you. There is a spare environment.
