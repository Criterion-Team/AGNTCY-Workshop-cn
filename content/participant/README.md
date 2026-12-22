# Participant content

Audience: twelve learners in six pairs, on Jan 20. Assumes a working, frozen environment.

One folder per lab, named as in `labs/`. Each folder holds four files:

| File | Holds |
| :-- | :-- |
| `00-brief.md` | The scenario, what the pair will see, the time box, what they need open |
| `01-exercise.md` | Numbered steps against the frozen code |
| `02-validate.md` | Done-when checks: what to look for and what it means if it is missing |
| `03-debrief.md` | What just happened, the AGNTCY concept behind it, questions the instructor asks |

Copy `../_templates/participant-lab/` to start one.

## Rules

- Learners install nothing. If a step installs, configures or debugs the stack, it belongs in `dev/`.
- Every step is a paste-able command or a named UI action. No "configure as appropriate".
- Every step states what the learner should see. A step with no observable result cannot be validated.
- `02-validate.md` checks evidence the system produced: a record, a CID, a badge, a denial message, an audit entry, a trace. Not "it worked".
- Name the fallback where one exists. If Splunk is down, the trace set is loaded; say so and say how the learner knows which path they are on.
- Time box each exercise. The day is fixed; an exercise that overruns costs the next one.
- A pair that falls behind resumes at the `labN-catchup` tag. Say so in `00-brief.md`.
