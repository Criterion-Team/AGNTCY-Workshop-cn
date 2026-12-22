# Lab 1 debrief

## What you saw

| In coffeeAGNTCY | In today's stack | Lab |
| :-- | :-- | :-- |
| Farm publishes an OASF record | SD-WAN Inventory agent publishes one | 2 |
| Records served from a static file | Records published to a Directory and found by skill | 3 |
| Exchange decides whether to call the Farm | Supervisor decides which agent answers "Why is the branch slow?" | 4 |
| A2A over SLIM, one node | A2A over SLIM, one node per pair, MLS per pair | 4 |
| No identity check | Badge verified by the receiver before it serves | 5 |
| Traces to ClickHouse and Grafana | Traces to Splunk, every hop, redacted | 6 |

Same shape. The difference is everything you add when the agents are not a demo.

## Four things worth keeping

**1. The record is the interface.** The Farm agent's abilities are a skill id and a domain id, not a paragraph. That is what makes discovery mechanical instead of a conversation. Lab 2 writes one of these for a network agent; Lab 3 searches on it.

**2. The card decides the transport.** The Exchange asks a factory for a client bound to the Farm's card, and the factory reads the card's interface list. Adding a transport is a card edit. This is also the sharpest edge in the whole SDK: a card that does not declare its interfaces fails with `No compatible transports`, and the error does not say "your card is incomplete". We hit that while building Lab 4.

**3. Delegation is a decision, and decisions can be wrong.** The Exchange used a model to decide whether your question was about coffee. Nothing enforced that. If the Exchange decides to call something it should not, the prompt is not what stops it. Your answer to question 4 in `02-validate.md` meets Lab 5, where the check sits in the **receiving** agent, against a verified identity, not in the caller's instructions.

**4. A reference app is a reference, not a source.** Corto is behind our pins in eight places, three of them major versions: SLIM 2.2.0 against 3.4.6, slim-bindings 2.2.0 against 3.3.9, A2A 0.3.0 against 1.0. The A2A types changed shape between those versions, so Corto code pasted into our stack does not run. Read it for the architecture; check versions before copying a line.

## What coffeeAGNTCY does not show you

Worth naming, because their absence is why the rest of the day exists.

- **Discovery.** No Corto or Lungo agent calls the Directory. Addresses come from configuration and records are static files. Lab 3 is not a variation on something you saw here; it is new.
- **Isolation.** One node, one trust domain, flat names. Your six pairs each get a node, hierarchical names and a separate encryption secret, because one shared fabric means pair01 could address pair02.
- **A human in the path.** Nothing in Corto needs approval. In Lab 5 the only thing that can approve a change is a person with a separate credential, and no agent holds it.

## Carry into Lab 2

You read an OASF record. Next you write one, for an agent that answers questions about SD-WAN tunnels, and validate it against the schema.

Keep the Farm record open. Lab 2's record has the same shape: `schema_version`, a numeric `skills[].id`, a `domains[]` entry, and an `integration/a2a` module carrying the card. You have already seen every field you are about to fill in.
