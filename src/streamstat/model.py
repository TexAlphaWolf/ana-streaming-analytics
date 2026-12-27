"""The data model: an event, a window specification, and a per-window-per-key aggregate."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Event:
    """One stream event at an event-time timestamp, carrying a key and a numeric value."""

    ts: float  # event time, epoch seconds
    key: str
    value: float
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class WindowSpec:
    """A windowing policy: tumbling when slide == size, sliding when slide < size (both in seconds)."""

    size: float
    slide: float
    allowed_lateness: float = 0.0

    @staticmethod
    def tumbling(size: float, allowed_lateness: float = 0.0) -> WindowSpec:
        return WindowSpec(size=size, slide=size, allowed_lateness=allowed_lateness)

    @staticmethod
    def sliding(size: float, slide: float, allowed_lateness: float = 0.0) -> WindowSpec:
        return WindowSpec(size=size, slide=slide, allowed_lateness=allowed_lateness)

    def __post_init__(self) -> None:
        if self.size <= 0 or self.slide <= 0:
            raise ValueError("window size and slide must be positive")
        if self.slide > self.size:
            raise ValueError("slide cannot exceed size")

    @property
    def is_tumbling(self) -> bool:
        return self.slide == self.size


@dataclass(slots=True)
class Aggregate:
    """The aggregate for one window and one key."""

    window_start: float
    window_end: float
    key: str
    count: int
    sum: float
    min: float
    max: float
    mean: float
    p95: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "window_start": round(self.window_start, 3),
            "window_end": round(self.window_end, 3),
            "key": self.key,
            "count": self.count,
            "sum": round(self.sum, 6),
            "min": round(self.min, 6),
            "max": round(self.max, 6),
            "mean": round(self.mean, 6),
            "p95": round(self.p95, 6),
        }
