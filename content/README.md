# Workshop content

Two audiences, two folders. Keep them separate.

| Folder | Audience | When | Purpose |
| :-- | :-- | :-- | :-- |
| `dev/` | The three build engineers | Dec 21 to Jan 19 | How each lab was installed, configured, built and tested end to end, and what got frozen |
| `participant/` | Twelve learners in six pairs | Jan 20 | Validate and verify the frozen, tested code |

## Why the split

Participants install nothing and debug nothing. The topology and the code are frozen and tested before Jan 20. On the day, learners run tested code, validate it behaves as described, and verify the evidence it leaves behind: OASF records, Directory CIDs, Identity badges, denied calls, staged changes, audit entries and traces.

Everything about getting to that frozen state lives in `dev/` and never reaches a learner. Anything a learner reads lives in `participant/` and assumes a working environment.

## Definition of done, per phase

A phase is not done when its code passes. A phase is done when all five hold:

1. `make test`, `make contract` and `make lint` are green.
2. The phase's acceptance stub is replaced by a real test and it passes.
3. `content/dev/<lab>/` is written, and a second engineer followed it end to end on a clean environment.
4. `content/participant/<lab>/` is written for the labs that phase delivers.
5. `content/STATUS.md` is updated.

Phase 0 is the exception: it delivers no lab, so it has `dev/phase0-foundation/` and no participant content.

## Layout

```
content/
  STATUS.md                  which content exists, per lab
  dev/
    phase0-foundation/       repo, toolchain, contract, pins
    lab1-coffeeagntcy/       one folder per lab, named as in labs/
    ...
  participant/
    lab1-coffeeagntcy/       same names, learner-facing
    ...
  _templates/                copy these when starting a lab
```

Lab folder names match `labs/` exactly, so code and content line up one to one. `labs/` holds starter code and fixtures; `content/` holds the written material.

## Writing rules

Same as the rest of the repo: concise, bullets over prose, no em dashes. Say "validate", not "prove". Every command is one a reader can paste. Every claim about output states what the reader should actually see.
