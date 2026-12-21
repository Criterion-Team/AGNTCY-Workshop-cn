# Phase 0: install and configure

Gets a clean machine from `git clone` to green checks. Target is under 10 minutes.

## Prerequisites

| | |
| :-- | :-- |
| Python | 3.12 or newer. The project floor is enforced; 3.11 and below are refused. |
| git | Any current version |
| Docker | Not needed for Phase 0. Needed from Phase 1. |

## Steps

1. Clone and enter the repo.

   ```bash
   git clone git@github.com:vasan-r-cn/AGNTCY-Workshop-cn.git
   cd AGNTCY-Workshop-cn
   ```

2. Check which Python you have. The default `python3` on many machines is older than the floor.

   ```bash
   python3 -V
   ```

   If this is below 3.12, find a 3.12 interpreter before continuing:

   ```bash
   which python3.12 || ls /usr/bin/python3.1* ~/.local/bin/python3.1*
   ```

3. Create the venv and install dev dependencies.

   ```bash
   make install PY=python3.12
   ```

   Expected: two lines, a `venv` creation and a quiet `pip install`. If your Python is too old, `make install` stops with:

   ```
   need Python 3.12 or newer, got Python 3.10.12. run: make install PY=python3.12
   ```

4. Copy the environment template. Leave the values empty for Phase 0; nothing in this phase reads them.

   ```bash
   cp .env.example .env
   ```

   `.env` is gitignored and must never be committed.

## Health check

```bash
make test && make contract && make lint
```

Expected, in order:

```
67 passed
contract 1.0.0-rc2: OK
All checks passed!
```

Then confirm the gate behaves:

```bash
make gate1
```

Expected: a non-zero exit listing 13 blockers. That is correct at this point. See `03-e2e-test.md` for what each blocker means.

## Known failures

| Symptom | Cause | Fix |
| :-- | :-- | :-- |
| `need Python 3.12 or newer` | Default `python3` is older than the floor | `make install PY=python3.12` |
| `no venv at .venv. run: make install` | A target was run before `make install` | Run `make install` first |
| `Could not find platform independent libraries`, `sys.prefix = '/install'` | The venv was built by a relocatable uv-managed Python through a wrapper path | Rebuild with the real interpreter path, not the wrapper. On Vasan's machine: `make install PY=/home/vasan/.local/share/uv/python/cpython-3.12.11-linux-x86_64-gnu/bin/python3.12` |
| `ModuleNotFoundError: netops_common` when running pytest directly | `shared/` is not on `sys.path` outside the test runner | Run through `make test`, or rely on `tests/conftest.py` which inserts `shared/` and `tools/` |

## Per-pair configuration

None in Phase 0. Per-pair work starts in Phase 2 with one SLIM node per pair.
