#!/usr/bin/env python3
"""Pre-flight check for a workshop machine (WP 1).

Read-only. Starts nothing, changes nothing, pulls nothing. Run it on a
learner machine before the day, and on the day before Lab 1.

  python3 scripts/preflight.py            # check this machine
  python3 scripts/preflight.py --pair 03  # also check that pair's SLIM node

Exit code 0 when every required check passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
OK, WARN, FAIL = "ok  ", "warn", "FAIL"


def versions() -> dict:
    with (REPO_ROOT / "versions.yaml").open() as fh:
        return yaml.safe_load(fh)


def environment() -> dict:
    """Pair counts live in the contract, not in versions.yaml."""
    with (REPO_ROOT / "interfaces" / "contract.yaml").open() as fh:
        return yaml.safe_load(fh)["environment"]


class Report:
    def __init__(self) -> None:
        self.failed = False

    def line(self, status: str, label: str, detail: str = "") -> None:
        if status == FAIL:
            self.failed = True
        print(f"{status}  {label:28} {detail}")


def check_python(r: Report) -> None:
    want = tuple(int(p) for p in str(versions()["python"]).split("."))
    have = sys.version_info[: len(want)]
    r.line(OK if have >= want else FAIL, "python", f"{'.'.join(map(str, have))}, need >= {'.'.join(map(str, want))}")


def check_docker(r: Report) -> None:
    if shutil.which("docker") is None:
        r.line(FAIL, "docker", "not on PATH")
        return
    p = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], capture_output=True, text=True, check=False)
    if p.returncode != 0:
        r.line(FAIL, "docker daemon", p.stderr.strip().splitlines()[0] if p.stderr.strip() else "not responding")
        return
    r.line(OK, "docker", f"server {p.stdout.strip()}")

    c = subprocess.run(["docker", "compose", "version", "--short"], capture_output=True, text=True, check=False)
    if c.returncode != 0:
        r.line(FAIL, "docker compose", "v2 plugin missing")
    else:
        # The Corto overlay uses !reset and !override, which need v2.24+.
        ver = c.stdout.strip().lstrip("v")
        parts = [int(x) for x in ver.split(".")[:2] if x.isdigit()]
        enough = parts >= [2, 24] if len(parts) == 2 else False
        r.line(OK if enough else FAIL, "docker compose", f"{ver}, need >= 2.24")


def port_is_free(port: int) -> bool:
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def check_ports(r: Report) -> None:
    """Ports Lab 1 and the pair fabric need. A busy port here is the most
    common first-morning failure, and the cheapest to find early."""
    wanted = {
        8000: "Corto exchange API",
        3000: "Corto UI",
        9999: "Corto farm",
        46457: "Corto SLIM (moved off 46357 by our overlay)",
    }
    base = versions()["slim"]["dataplane_port"]
    env = environment()
    pairs = env["pairs"] + env["spare_pairs"]
    for i in range(1, pairs + 1):
        wanted[base + i - 1] = f"SLIM node pair{i:02d}"

    busy = {p: why for p, why in wanted.items() if not port_is_free(p)}
    if not busy:
        r.line(OK, "ports", f"{len(wanted)} free")
        return
    # Busy because our own stack is already up is fine; busy for any other
    # reason is not, and this check cannot tell them apart. Warn, name them.
    for p, why in sorted(busy.items()):
        r.line(WARN, f"port {p} in use", f"{why}. Expected only if the stack is already running.")


def check_disk(r: Report) -> None:
    free_gb = shutil.disk_usage(REPO_ROOT).free / 1e9
    # Corto plus the pair fabric plus the observability images.
    r.line(OK if free_gb >= 20 else FAIL, "disk free", f"{free_gb:.1f} GB, need >= 20")


def check_images(r: Report) -> None:
    v = versions()
    wanted = [f"{v['slim']['image']}@{v['slim']['digest']}"]
    c = v.get("coffeeagntcy", {})
    for key, digest in (c.get("images") or {}).items():
        wanted.append(f"ghcr.io/agntcy/coffee-agntcy/{key.replace('_', '-')}@{digest}")

    # An image pulled by digest carries no tag, and `docker images` hides it.
    # RepoDigests is the field that actually holds repo@sha256:... for those.
    ids = subprocess.run(["docker", "image", "ls", "--all", "--quiet"], capture_output=True, text=True, check=False)
    have: set[str] = set()
    image_ids = sorted(set(ids.stdout.split()))
    if image_ids:
        insp = subprocess.run(
            ["docker", "image", "inspect", "--format", "{{range .RepoDigests}}{{.}}\n{{end}}", *image_ids],
            capture_output=True, text=True, check=False,
        )
        have = {line.strip() for line in insp.stdout.splitlines() if line.strip()}
    missing = [w for w in wanted if w not in have]
    if not missing:
        r.line(OK, "images pre-pulled", f"{len(wanted)} present by digest")
        return
    # Not fatal before the day: `make up` and `coffeeagntcy.py up --pull` fetch
    # them. Fatal on the day only if the room has no usable network.
    r.line(WARN, "images not pre-pulled", f"{len(missing)} of {len(wanted)} missing")
    for m in missing:
        print(f"      {m}")


def check_pair_node(r: Report, pair: str) -> None:
    v = versions()
    try:
        n = int(pair.removeprefix("pair"))
    except ValueError:
        r.line(FAIL, "pair", f"{pair!r} is not a pair id like pair03")
        return
    port = v["slim"]["dataplane_port"] + n - 1  # same arithmetic as netops_common.slim.host_port
    with socket.socket() as s:
        s.settimeout(3)
        answering = s.connect_ex(("127.0.0.1", port)) == 0
    r.line(OK if answering else FAIL, f"slim pair{n:02d}", f"127.0.0.1:{port} {'answering' if answering else 'not answering'}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pair", help="also check this pair's SLIM node, e.g. pair03 or 03")
    args = ap.parse_args(argv)

    r = Report()
    check_python(r)
    check_docker(r)
    check_ports(r)
    check_disk(r)
    check_images(r)
    if args.pair:
        pair = args.pair if args.pair.startswith("pair") else f"pair{int(args.pair):02d}"
        check_pair_node(r, pair)

    print()
    print("pre-flight FAILED" if r.failed else "pre-flight passed")
    return 1 if r.failed else 0


if __name__ == "__main__":
    sys.exit(main())
