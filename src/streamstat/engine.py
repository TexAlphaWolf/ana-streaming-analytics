"""The windowing engine: assign events to event-time windows, track a watermark, and drop late events.

The model is single-pass over the arrival order. A watermark trails the largest event time seen by
``allowed_lateness``; an event that belongs to a window whose end is already at or before the watermark when it
arrives is counted as *late* and dropped, exactly as a real event-time stream processor would.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field

from streamstat.model import Aggregate, Event, WindowSpec

_EPS = 1e-9


def percentile(values: list[float], p: float) -> float:
    """Linear-interpolated percentile (p in [0, 1]) over already-sorted values."""
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    idx = p * (len(values) - 1)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return values[lo]
    return values[lo] + (values[hi] - values[lo]) * (idx - lo)


def window_starts(ts: float, spec: WindowSpec) -> list[float]:
    """Every window start (aligned to the slide) whose [start, start+size) window contains ts."""
    m_max = math.floor(ts / spec.slide + _EPS)
    m_min = math.floor((ts - spec.size) / spec.slide + _EPS) + 1
    return [m * spec.slide for m in range(m_min, m_max + 1) if m * spec.slide <= ts + _EPS]


@dataclass(slots=True)
class AggregationResult:
    aggregates: list[Aggregate]
    total: int = 0
    kept: int = 0
    late: int = 0
    windows: int = 0
    keys: int = 0
    late_keys: list[str] = field(default_factory=list)


def aggregate(events: Iterable[Event], spec: WindowSpec) -> AggregationResult:
    """Aggregate events into per-window, per-key statistics, dropping (and counting) late events."""
    buckets: dict[tuple[float, str], list[float]] = defaultdict(list)
    total = kept = late = 0
    late_keys: set[str] = set()
    max_ts = -math.inf

    for ev in events:
        total += 1
        max_ts = max(max_ts, ev.ts)
        watermark = max_ts - spec.allowed_lateness
        placed = False
        for start in window_starts(ev.ts, spec):
            end = start + spec.size
            if end <= watermark + _EPS:
                continue  # this window is already closed -> event is late for it
            buckets[(start, ev.key)].append(ev.value)
            placed = True
        if placed:
            kept += 1
        else:
            late += 1
            late_keys.add(ev.key)

    aggregates: list[Aggregate] = []
    for (start, key), values in sorted(buckets.items()):
        values.sort()
        n = len(values)
        total_v = math.fsum(values)
        aggregates.append(
            Aggregate(
                window_start=start,
                window_end=start + spec.size,
                key=key,
                count=n,
                sum=total_v,
                min=values[0],
                max=values[-1],
                mean=total_v / n,
                p95=percentile(values, 0.95),
            )
        )
    return AggregationResult(
        aggregates=aggregates,
        total=total,
        kept=kept,
        late=late,
        windows=len({start for start, _ in buckets}),
        keys=len({key for _, key in buckets}),
        late_keys=sorted(late_keys),
    )
