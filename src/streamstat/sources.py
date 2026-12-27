"""Reading events from JSON Lines (a file or any iterable of lines). One JSON object per line."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from streamstat.model import Event

_TS_KEYS = ("ts", "time", "timestamp")
_KEY_KEYS = ("key", "k")
_VAL_KEYS = ("value", "v", "val")


def _first(d: dict[str, Any], names: tuple[str, ...]) -> Any:
    for n in names:
        if n in d:
            return d[n]
    return None


def parse_ts(value: Any) -> float:
    """Epoch seconds from a number or an ISO-8601 string."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    raise ValueError(f"unparseable timestamp: {value!r}")


def parse_event(obj: dict[str, Any]) -> Event:
    ts = _first(obj, _TS_KEYS)
    key = _first(obj, _KEY_KEYS)
    val = _first(obj, _VAL_KEYS)
    if ts is None or key is None or val is None:
        raise ValueError(f"event missing ts/key/value: {obj!r}")
    return Event(ts=parse_ts(ts), key=str(key), value=float(val), raw=obj)


def read_lines(lines: Iterable[str]) -> Iterator[Event]:
    for line in lines:
        line = line.strip()
        if line:
            yield parse_event(json.loads(line))


def read(path: str | Path) -> Iterator[Event]:
    with Path(path).open(encoding="utf-8") as f:
        yield from read_lines(f)
