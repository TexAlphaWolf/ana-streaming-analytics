"""Parsing events from JSONL, including alternate field names and ISO timestamps."""

from __future__ import annotations

from pathlib import Path

import pytest

from streamstat import sources


def test_parse_event_canonical() -> None:
    e = sources.parse_event({"ts": 5, "key": "web", "value": 3.5})
    assert e.ts == 5.0 and e.key == "web" and e.value == 3.5


def test_parse_event_alternate_names() -> None:
    e = sources.parse_event({"time": 2, "k": "api", "v": 7})
    assert e.ts == 2.0 and e.key == "api" and e.value == 7.0


def test_parse_iso_timestamp() -> None:
    e = sources.parse_event({"timestamp": "2026-01-01T00:00:10Z", "key": "k", "val": 1})
    assert e.ts == __import__("datetime").datetime.fromisoformat("2026-01-01T00:00:10+00:00").timestamp()


def test_parse_missing_fields() -> None:
    with pytest.raises(ValueError, match="missing"):
        sources.parse_event({"ts": 1, "key": "k"})


def test_parse_bad_ts() -> None:
    with pytest.raises(ValueError, match="timestamp"):
        sources.parse_event({"ts": [1], "key": "k", "value": 1})


def test_read_lines_skips_blanks() -> None:
    lines = ['{"ts":0,"key":"a","value":1}', "", '{"ts":1,"key":"b","value":2}', "  "]
    events = list(sources.read_lines(lines))
    assert [e.key for e in events] == ["a", "b"]


def test_read_file(events_file: Path) -> None:
    events = list(sources.read(events_file))
    assert len(events) == 4 and events[0].key == "web"
