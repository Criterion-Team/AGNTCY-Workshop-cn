# Lab 1 exercise

Replace `pairNN` with your pair id throughout.

## 1. Confirm your environment answers

```bash
make coffee-status
```

Expect `ok health` and `ok suggested-prompts`. If either says `DOWN`, stop and tell an instructor.

## 2. Read what the agents say about themselves

Every agent publishes an OASF record. Ask the Farm agent for its own:

```bash
curl -s http://127.0.0.1:8000/agents/flavor-profile-farm-agent/oasf | python3 -m json.tool
```

Find these four things in the output and write down what you see:

| Look for | Question to answer |
| :-- | :-- |
| `schema_version` | Which OASF version is this record written against? |
| `skills[].id` | A number, not a word. What does a number buy you that a name does not? |
| `domains[].id` | What subject area does this agent claim? |
| `modules[]` with `"name": "integration/a2a"` | An A2A card inside an OASF record. Why embed one in the other? |

Now the Exchange agent's record:

```bash
curl -s http://127.0.0.1:8000/agents/exchange-supervisor-agent/oasf | python3 -m json.tool
```

Compare the two `skills` blocks. They are different agents with different declared abilities, and that difference is the thing Lab 3 searches on.

## 3. Find the A2A card inside the record

In the Farm record, look inside `modules[0].data.card_data`:

```bash
curl -s http://127.0.0.1:8000/agents/flavor-profile-farm-agent/oasf \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(json.dumps(d['modules'][0]['data']['card_data'], indent=2))"
```

Note:

- `skills[0].id` is `estimate_flavor`, with `examples` a caller can read;
- `protocolVersion` is `0.3.0`;
- `preferredTransport` names how to reach it.

**The card decides the transport.** The Exchange agent does not hard-code SLIM. It asks a client factory for a client bound to this card, and the factory reads the card's interface list. That is the mechanism, and it is why swapping SLIM for NATS in Corto is a configuration change.

## 4. Ask the agents a question

The app publishes its own sample prompts:

```bash
curl -s http://127.0.0.1:8000/suggested-prompts | python3 -m json.tool
```

Ask one:

```bash
curl -s -X POST http://127.0.0.1:8000/agent/prompt \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"What is the flavor of coffee from Brazil?"}'
```

You just caused: a decision by the Exchange agent, an A2A call over SLIM to the Farm agent, an LLM call inside the Farm, and a reply back over the same session.

Now ask something that is **not** about coffee:

```bash
curl -s -X POST http://127.0.0.1:8000/agent/prompt \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"What is the capital of France?"}'
```

Watch what the Exchange does with it. It decides whether to delegate at all. Our Supervisor makes the same decision in Lab 4, about whether a question needs the Inventory agent.

## 5. Watch the hops

```bash
docker logs farm-server --tail 30
```

Find the entry for your prompt. The Farm agent only ran because the Exchange chose to call it.

## If you have time

Open the UI at http://127.0.0.1:3000 and ask the same questions there. Same agents, same path, different front door.
