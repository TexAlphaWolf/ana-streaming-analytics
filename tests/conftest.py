"""Shared test fixtures and paths."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

SAMPLE = [
    {"ts": 0, "key": "web", "value": 10},
    {"ts": 1, "key": "web", "value": 20},
    {"ts": 3, "key": "api", "value": 5},
    {"ts": 6, "key": "web", "value": 30},
]


@pytest.fixture
def events_file(tmp_path: Path) -> Path:
    import json

    p = tmp_path / "events.jsonl"
    p.write_text("\n".join(json.dumps(e) for e in SAMPLE) + "\n", encoding="utf-8")
    return p
