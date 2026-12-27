"""Write the deterministic demo stream to bench/stream.jsonl (used by the lab to feed Redpanda). Run from repo root:

python bench/make_stream.py
"""

from __future__ import annotations

import json
from pathlib import Path

from streamstat.measure import make_stream


def main() -> None:
    out = Path(__file__).resolve().parent / "stream.jsonl"
    events = make_stream(seconds=60)
    out.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
    print(f"wrote {len(events)} events to {out}")


if __name__ == "__main__":
    main()
