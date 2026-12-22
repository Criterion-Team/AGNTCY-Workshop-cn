# Lab 1: what we built around coffeeAGNTCY

We wrote no agent code in this phase. We wrote the harness that makes someone else's app reproducible, plus the notes that stop later phases copying a stale pattern.

## scripts/coffeeagntcy.py

Five subcommands: `fetch`, `up`, `status`, `down`, `clean`. `down` undoes `up`, `clean` undoes `fetch` (rule 9).

`fetch` clones by commit, not by tag, then verifies `HEAD` equals the pin and fails if not. A tag can move; a commit cannot.

## scripts/preflight.py

Read-only. Starts nothing, pulls nothing, changes nothing.

The image check needed a second attempt. `docker images` **hides images pulled by digest**, because they carry no tag, so the first version reported four missing images while three were running. The working check reads `RepoDigests` from `docker image inspect` across all image ids. Worth remembering: anywhere we verify a digest pin, `docker images` is the wrong source.

A busy port is a warning, not a failure, because the script cannot tell "our own stack is up" from "something else owns this port". It names the port and what wants it, and leaves the judgement to a person.

## platform/coffeeagntcy/compose.override.yaml

Layered over Corto's own compose. Two jobs:

1. Pin `corto-farm`, `corto-exchange` and `corto-ui` by digest, and drop their `build:` blocks with `!reset null` so a learner machine never compiles anything.
2. Move the SLIM host publish to 46457 with `!override`, away from our pair01 node.

Both tags need compose v2.24 or later, which `make preflight` checks.

## docs/coffeeagntcy-notes.md

The deliverable the plan asked for: how coffeeAGNTCY wires the App SDK, SLIM, A2A, OASF, Identity and Observe, and where it is behind our pins.

**The plan expected one version gap. There are eight**, including three major ones: SLIM 2.2.0 against our 3.4.6, slim-bindings 2.2.0 against 3.3.9, and A2A 0.3.0 against 1.0. The practical rule is in the notes: treat Corto as an architecture reference, never as a snippet source.

Two findings there change what later phases should expect:

- **No coffeeAGNTCY agent calls the Directory.** Lungo's compose runs `dir-apiserver` and `dir-mcp`, but no agent imports `agntcy_dir` or shells to `dirctl`. Records are static files and addresses come from configuration. Discovery by OASF skill, the whole point of our Lab 3, is not demonstrated upstream. Phase 4 has no reference to copy.
- **coffeeAGNTCY is single-tenant.** Flat dotted names (`corto.farm_agent`), one node, one trust domain. Correct for a demo, wrong for six pairs. Our per-pair nodes, hierarchical names and per-pair MLS secrets have no upstream equivalent.

## Controls

| Control | Where |
| :-- | :-- |
| Placeholder SLIM secret refused | `platform/coffeeagntcy/env.template`, `SLIM_ALLOW_PLACEHOLDER_SECRET=false` |
| Commit pin verified after checkout | `scripts/coffeeagntcy.py`, `fetch` |
| Images pinned by digest | `compose.override.yaml` |
| Checkout and its `.env` gitignored | `.gitignore`, `.coffeeagntcy/` |

No credential is read, written or logged by any script here. The LLM key and the SLIM secret live only in the gitignored checkout `.env`.
