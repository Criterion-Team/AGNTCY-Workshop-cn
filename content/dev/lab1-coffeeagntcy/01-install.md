# Lab 1: install coffeeAGNTCY

## Pinned

| Item | Value |
| :-- | :-- |
| Repo | `github.com/agntcy/coffeeAgntcy` |
| Tag | 0.5.1, latest release on Dec 21, 2026 |
| Commit | `aa008ee13ea33210711fa3b7f27775bcdc5d5a3a` |
| Images | `corto-farm`, `corto-exchange`, `corto-ui`, each by digest |

coffeeAGNTCY is **not vendored**. `scripts/coffeeagntcy.py fetch` clones it into `.coffeeagntcy/`, which is gitignored.

Upstream ships its app images as `:latest`. A workshop cannot use a moving tag, so `platform/coffeeagntcy/compose.override.yaml` pins all three by digest, read from ghcr.io on Dec 21.

## Pre-flight

```bash
make preflight
```

Checks Python, Docker, compose v2.24 or later (the overlay uses `!reset` and `!override`), the ports Lab 1 and the pair fabric need, 20 GB free, and whether the pinned images are already local. Read-only: it starts nothing and pulls nothing.

A busy port is the most common first-morning failure and the cheapest to find early.

## Steps

1. Fetch at the pin. Also writes the Corto `.env` from our template.

   ```bash
   make coffee-fetch
   ```

2. Fill in the LLM settings. **Decision 9 is open**, so there is no default here.

   coffeeAGNTCY routes every provider through litellm, so the variable is always `LLM_MODEL` and the model string carries the provider prefix:

   ```
   LLM_MODEL="openai/<model>"
   OPENAI_API_KEY=<key>
   ```

   Edit `.coffeeagntcy/coffeeAGNTCY/coffee_agents/corto/.env`. Never commit it; the whole checkout is gitignored.

3. Set the SLIM shared secret in the same file. At least 32 characters, the same value for both peers:

   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Our template sets `SLIM_ALLOW_PLACEHOLDER_SECRET=false`. coffeeAGNTCY's own compose defaults it to `true`, which falls back to the App SDK's **public** placeholder. A secret published in a package isolates nothing. Leave ours false.

4. Start.

   ```bash
   make coffee-up        # or: python3 scripts/coffeeagntcy.py up --pull
   ```

5. Check.

   ```bash
   make coffee-status
   ```

   Expect `{"status": "ok"}` from `/health` and three strings from `/suggested-prompts`.

## Two things that will catch you

**Startup takes about two minutes** for the full ten-service stack, 85 seconds for the three services Lab 1 needs. The images run `uv` at container start to build the app, then initialise instrumentors, then uvicorn binds. Between the port opening and the app being ready, curl gets `Connection reset by peer`, not a refused connection. Poll `/health`; do not read the reset as a failure.

**Corto's SLIM collides with pair01.** Upstream publishes its SLIM node on host port 46357, which our `platform/compose.yaml` also uses. Corto's agents reach SLIM at `slim:46357` inside the compose network, so the host publish is only a developer convenience. Our overlay moves it to **46457**, and both stacks then run side by side.

## Known failures

| Symptom | Cause | Fix |
| :-- | :-- | :-- |
| `Connection reset by peer` on `/health` | Still starting | Wait. Ready at 85 s (three services) or 120 s (all ten). |
| `Bind for 0.0.0.0:46357 failed` | Overlay not passed | Use `make coffee-up`, never plain `docker compose up` in the checkout. |
| `LLM Provider NOT provided ... You passed model=` | `LLM_MODEL` unset | Decision 9. Step 2. |
| `Error initializing SageMaker instrumentor` | Upstream, harmless | Logged at every start. Ignore. |
| `no checkout` | `fetch` not run | `make coffee-fetch` |
