"""The windowing engine: window assignment, percentile, aggregation, lateness, sliding."""

from __future__ import annotations

import math

import pytest

from streamstat.engine import aggregate, percentile, window_starts
from streamstat.model import Event, WindowSpec


def _ev(ts: float, key: str, value: float) -> Event:
    return Event(ts=ts, key=key, value=value)


def test_percentile() -> None:
    assert percentile([], 0.95) == 0.0
    assert percentile([42.0], 0.95) == 42.0
    assert percentile([0.0, 10.0], 0.5) == 5.0
    assert math.isclose(percentile([1.0, 2.0, 3.0, 4.0], 0.5), 2.5)


def test_window_starts_tumbling() -> None:
    spec = WindowSpec.tumbling(5.0)
    assert window_starts(0.0, spec) == [0.0]
    assert window_starts(4.999, spec) == [0.0]
    assert window_starts(5.0, spec) == [5.0]  # half-open: boundary belongs to the later window


def test_window_starts_sliding() -> None:
    spec = WindowSpec.sliding(10.0, 5.0)
    # ts=6 is in windows starting at 0 ([0,10)) and 5 ([5,15))
    assert window_starts(6.0, spec) == [0.0, 5.0]


def test_aggregate_basic() -> None:
    events = [_ev(0, "web", 10), _ev(1, "web", 20), _ev(3, "api", 5), _ev(6, "web", 30)]
    r = aggregate(events, WindowSpec.tumbling(5.0))
    assert r.total == 4 and r.kept == 4 and r.late == 0
    assert r.windows == 2 and r.keys == 2
    web0 = next(a for a in r.aggregates if a.window_start == 0 and a.key == "web")
    assert web0.count == 2 and web0.sum == 30 and web0.mean == 15 and web0.max == 20


def test_aggregate_drops_late() -> None:
    events = [_ev(0, "k", 1), _ev(9, "k", 3), _ev(1, "k", 99)]  # watermark hits 8 (lateness 1), event ts=1 is late
    r = aggregate(events, WindowSpec.tumbling(5.0, allowed_lateness=1.0))
    assert r.late == 1 and r.kept == 2
    first = next(a for a in r.aggregates if a.window_start == 0.0)
    assert first.sum == 1.0  # the late 99 did not land


def test_out_of_order_within_lateness_kept() -> None:
    events = [_ev(4, "k", 1), _ev(1, "k", 2)]
    r = aggregate(events, WindowSpec.tumbling(5.0, allowed_lateness=10.0))
    assert r.late == 0 and r.aggregates[0].count == 2


def test_sliding_overlap() -> None:
    r = aggregate([_ev(6, "k", 1)], WindowSpec.sliding(10.0, 5.0))
    assert len(r.aggregates) == 2  # lands in two overlapping windows


def test_bad_window_spec() -> None:
    with pytest.raises(ValueError, match="positive"):
        WindowSpec(size=0, slide=1)
    with pytest.raises(ValueError, match="exceed"):
        WindowSpec(size=5, slide=10)
