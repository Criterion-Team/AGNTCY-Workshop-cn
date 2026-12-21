import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in ("shared", "."):
    p = str(ROOT / sub) if sub != "." else str(ROOT)
    if p not in sys.path:
        sys.path.insert(0, p)
