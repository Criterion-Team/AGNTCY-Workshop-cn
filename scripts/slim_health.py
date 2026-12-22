#!/usr/bin/env python3
"""Check every pair's SLIM node from the host (WP 2).

The container healthcheck only proves the binary answers. This connects to
the data plane port the way a client does, so it says whether a pair can
actually reach its node.

  python3 scripts/slim_health.py             # every pair in the contract
  python3 scripts/slim_health.py pair01      # one pair
  python3 scripts/slim_health.py --json      # machine readable

Read-only. Starts nothing, changes nothing, so it needs no undo.
Exit code 0 if every checked node answers, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))

from netops_common.contract import load_contract
from netops_common.naming import pair_id

CONNECT_TIMEOUT = 2.0


def all_pairs() -> list[str]:
    c = load_contract()
    total = c["environment"]["pairs"] + c["environment"]["spare_pairs"]
    return [pair_id(n) for n in range(1, total + 1)]


def host_port(pair: str) -> tuple[str, int]:
    """Where the host reaches this pair's node.

    Inside the compose network every node listens on its own hostname at the
    contract port. From the host each is published on a distinct port, in
    pair order, so six pairs plus the spare can share one machine.
    """
    c = load_contract()
    base = c["slim"]["dataplane_port"]
    index = int(pair.removeprefix("pair")) - 1
    return "127.0.0.1", base + index


def check(pair: str) -> dict[str, object]:
    host, port = host_port(pair)
    try:
        with socket.create_connection((host, port), timeout=CONNECT_TIMEOUT):
            return {"pair": pair, "endpoint": f"{host}:{port}", "ok": True, "error": None}
    except OSError as exc:
        return {"pair": pair, "endpoint": f"{host}:{port}", "ok": False, "error": str(exc)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pair", nargs="?", help="pairNN. Omit to check every pair.")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)

    pairs = [args.pair] if args.pair else all_pairs()
    results = [check(p) for p in pairs]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            mark = "ok  " if r["ok"] else "DOWN"
            line = f"{mark} {r['pair']}  {r['endpoint']}"
            if not r["ok"]:
                line += f"  {r['error']}"
            print(line)
        down = [r["pair"] for r in results if not r["ok"]]
        print()
        print(f"{len(results) - len(down)}/{len(results)} nodes answering")
        if down:
            print(f"down: {', '.join(str(p) for p in down)}")
            print("start them with: make up")

    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
