#!/usr/bin/env python3
"""Fetch and run coffeeAGNTCY at the pinned commit (WP 1, Lab 1).

coffeeAGNTCY is AGNTCY's reference app. We run it as-is to show the whole
stack working before building anything. It is not vendored into this repo:
this script clones it at the commit pinned in versions.yaml.

  python3 scripts/coffeeagntcy.py fetch     # clone or update to the pin
  python3 scripts/coffeeagntcy.py up        # start Corto
  python3 scripts/coffeeagntcy.py status    # what is running, and is it healthy
  python3 scripts/coffeeagntcy.py down      # stop Corto
  python3 scripts/coffeeagntcy.py clean     # remove the checkout entirely

`down` undoes `up`; `clean` undoes `fetch`. Both tested (rule 9).

The checkout lands in .coffeeagntcy/, which is gitignored. Nothing here
writes outside the repo or touches SD-WAN.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = REPO_ROOT / ".coffeeagntcy"
OVERRIDE = REPO_ROOT / "platform" / "coffeeagntcy" / "compose.override.yaml"
ENV_TEMPLATE = REPO_ROOT / "platform" / "coffeeagntcy" / "env.template"


def pins() -> dict:
    with (REPO_ROOT / "versions.yaml").open() as fh:
        return yaml.safe_load(fh)["coffeeagntcy"]


def corto_dir() -> Path:
    return CHECKOUT / "coffeeAGNTCY" / "coffee_agents" / "corto"


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, check=check, text=True)


# ---------------------------------------------------------------------------
# fetch / clean
# ---------------------------------------------------------------------------


def cmd_fetch(_args: argparse.Namespace) -> int:
    p = pins()
    commit, repo = p["commit"], p["repo"]
    if commit in (None, "", "TBD"):
        print("versions.yaml has no coffeeagntcy commit pinned", file=sys.stderr)
        return 1

    if not (CHECKOUT / ".git").exists():
        CHECKOUT.mkdir(parents=True, exist_ok=True)
        run(["git", "init", "--quiet"], cwd=CHECKOUT)
        run(["git", "remote", "add", "origin", repo], cwd=CHECKOUT)

    print(f"fetching {repo} at {commit[:12]}")
    run(["git", "fetch", "--quiet", "--depth", "1", "origin", commit], cwd=CHECKOUT)
    run(["git", "checkout", "--quiet", "--force", commit], cwd=CHECKOUT)

    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=CHECKOUT, capture_output=True, text=True, check=True
    ).stdout.strip()
    if head != commit:
        print(f"checked out {head}, expected {commit}", file=sys.stderr)
        return 1
    print(f"checkout at {head} ({p['tag']})")

    env_file = corto_dir() / ".env"
    if not env_file.exists():
        shutil.copyfile(ENV_TEMPLATE, env_file)
        print(f"wrote {env_file} from the template. Fill in the LLM settings before `up`.")
    return 0


def cmd_clean(_args: argparse.Namespace) -> int:
    """Undo of fetch. Removes only .coffeeagntcy/ inside this repo."""
    if not CHECKOUT.exists():
        print("nothing to remove")
        return 0
    shutil.rmtree(CHECKOUT, ignore_errors=True)
    print(f"removed {CHECKOUT}")
    return 0


# ---------------------------------------------------------------------------
# up / down / status
# ---------------------------------------------------------------------------


def compose_cmd(*args: str) -> list[str]:
    return [
        "docker", "compose",
        "-f", str(corto_dir() / "docker-compose.yaml"),
        "-f", str(OVERRIDE),
        *args,
    ]


def _require_checkout() -> bool:
    if not corto_dir().exists():
        print("no checkout. run: python3 scripts/coffeeagntcy.py fetch", file=sys.stderr)
        return False
    return True


def cmd_up(args: argparse.Namespace) -> int:
    if not _require_checkout():
        return 1
    env_file = corto_dir() / ".env"
    if not env_file.exists():
        print(f"no {env_file}. run fetch first.", file=sys.stderr)
        return 1
    if "LLM_MODEL=" not in env_file.read_text():
        print(
            "warning: LLM_MODEL is not set in the Corto .env. The stack will "
            "start and /health will pass, but prompts will fail.",
            file=sys.stderr,
        )
    run(compose_cmd("up", "-d", *(["--pull", "always"] if args.pull else [])), check=False)
    return 0


def cmd_down(_args: argparse.Namespace) -> int:
    """Undo of up."""
    if not _require_checkout():
        return 1
    run(compose_cmd("down"), check=False)
    return 0


HEALTH_URL = "http://127.0.0.1:8000/health"
PROMPTS_URL = "http://127.0.0.1:8000/suggested-prompts"


def _get(url: str, timeout: float = 5.0):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode())


def cmd_status(_args: argparse.Namespace) -> int:
    if not _require_checkout():
        return 1
    run(compose_cmd("ps"), check=False)
    ok = True
    for label, url in (("health", HEALTH_URL), ("suggested-prompts", PROMPTS_URL)):
        try:
            status, body = _get(url)
            preview = json.dumps(body)[:100]
            print(f"ok   {label:18} {url}  {status}  {preview}")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            print(f"DOWN {label:18} {url}  {exc}")
            ok = False
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch", help="clone or update to the pinned commit")
    up = sub.add_parser("up", help="start Corto")
    up.add_argument("--pull", action="store_true", help="pull images before starting")
    sub.add_parser("down", help="stop Corto (undo of up)")
    sub.add_parser("status", help="show containers and probe the API")
    sub.add_parser("clean", help="remove the checkout (undo of fetch)")
    args = ap.parse_args(argv)

    return {
        "fetch": cmd_fetch,
        "up": cmd_up,
        "down": cmd_down,
        "status": cmd_status,
        "clean": cmd_clean,
    }[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
