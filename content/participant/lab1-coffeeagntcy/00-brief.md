# Lab 1 brief: see the stack work

| | |
| :-- | :-- |
| Time | 45 minutes |
| You will use | A browser, a terminal, your pair's environment |
| You will install | Nothing. It is already running. |

## Why this lab is first

By the end of today you will have asked a Supervisor agent "Why is the branch slow?" and watched it find agents, check their identity, delegate work, read SD-WAN data and stage a fix.

That is a lot of moving parts. This lab shows you the same parts in an app that has nothing to do with networks: **coffeeAGNTCY**, AGNTCY's own reference app. Coffee is easier to reason about than BFD sessions, so the pattern stands out.

You are looking at Corto: two agents.

- **Exchange** takes your question and decides whether it is about coffee flavour.
- **Farm** answers the flavour question.

They talk A2A over SLIM. Each publishes an OASF record describing what it can do. Every hop is traced.

Swap "coffee flavour" for "SD-WAN tunnel health" and you have Lab 4.

## What to look for

Three things, and they are the three things the rest of the day builds on:

1. **An agent describes itself in a record.** Not in documentation. In a machine-readable OASF record with a skill id another agent can search for.
2. **An agent finds another agent through its card, not through a hard-coded address.** The transport is chosen from the card. Change the card, change the transport, no code edit.
3. **One question becomes several hops**, and you can see every hop.

## What is different about our build

coffeeAGNTCY is a demo. It runs one SLIM node, one trust domain, flat agent names, and no identity checks. Today's stack adds per-pair isolation, badge verification and human approval, because six pairs sharing one fabric is not a demo.

You will also see Corto declare **A2A protocol 0.3.0**. We build on **1.0**. That gap is real and deliberate: noticing version drift between a reference app and your own stack is a Day-2 skill, not a distraction.

## Before you start

Your environment is already running and tested. If something is not answering, say so. Do not fix it: a broken environment is our problem, and there is a spare.
