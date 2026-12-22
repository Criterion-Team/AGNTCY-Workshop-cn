"""Load ``.env`` into the process environment (WP 2).

Nothing else in this repo reads ``.env``. ``make up`` hands it to compose
with ``--env-file``, and compose is the only other consumer. An agent
started from a shell therefore saw none of it, which is how a terminal
could hold the per-pair secrets while the next terminal did not.

Deliberately dependency free. ``python-dotenv`` is not in the lock and
adding it for twenty lines would pull a package into every pair image.

Real environment variables always win: a value already in ``os.environ``
is never replaced unless the caller asks for it. That keeps compose,
systemd and CI in charge wherever they set a value themselves.
"""

from __future__ import annotations

import os
from pathlib import Path

#: Overrides which file is loaded. Set it to run against a second .env.
ENV_FILE_VAR = "NETOPS_ENV_FILE"

REPO_ROOT = Path(__file__).resolve().parents[2]


def env_file_path(path: str | os.PathLike[str] | None = None) -> Path:
    """Which file ``load_env_file`` would read.

    Order: the argument, then ``NETOPS_ENV_FILE``, then ``.env`` beside the
    repo root. The repo root is derived from this module's location, so a
    process started from any working directory finds the same file.
    """
    if path is not None:
        return Path(path)
    from_env = os.environ.get(ENV_FILE_VAR)
    if from_env:
        return Path(from_env)
    return REPO_ROOT / ".env"


def parse_env_file(path: str | os.PathLike[str]) -> dict[str, str]:
    """Parse a ``.env`` file into a mapping, without touching the process.

    Handles what this repo's ``.env`` actually contains: ``KEY=value``,
    comments, blank lines, an optional ``export`` prefix, and values wrapped
    in matching quotes. It is not a shell: no interpolation, no multi-line
    values, no command substitution.
    """
    values: dict[str, str] = {}
    file = Path(path)
    if not file.exists():
        return values

    for raw in file.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def load_env_file(
    path: str | os.PathLike[str] | None = None,
    override: bool = False,
) -> list[str]:
    """Put ``.env`` into ``os.environ`` and return the names that were set.

    Empty values are skipped: ``.env.example`` ships keys with no value, and
    an empty string would mask the "not set" error that tells a developer
    which key is missing.
    """
    loaded: list[str] = []
    for key, value in parse_env_file(env_file_path(path)).items():
        if not value:
            continue
        if not override and key in os.environ:
            continue
        os.environ[key] = value
        loaded.append(key)
    return loaded
