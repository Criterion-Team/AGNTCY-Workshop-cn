#!/usr/bin/env bash
# Return a pair to the Lab 1 start state in under 5 minutes (WP 18, Engineer A).
# Usage: ./scripts/reset_pair.sh pair03
set -euo pipefail

PAIR="${1:-}"
if [[ ! "$PAIR" =~ ^pair[0-9]{2}$ ]]; then
  echo "usage: $0 pairNN" >&2
  exit 2
fi

echo "reset_pair: not implemented yet (WP 18). Pair: $PAIR" >&2
exit 1
