"""Measure streamstat: aggregate correctness vs an independent reference, late-event handling, throughput, trap."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

from streamstat import __version__, engine
from streamstat.model import Event, WindowSpec

KEYS = ("web", "api", "db")


def make_stream(seconds: int = 60, keys: tuple[str, ...] = KEYS) -> list[dict[str, Any]]:
    """A deterministic event stream: one event per key per second, with reproducible values."""
    events: list[dict[str, Any]] = []
    for t in range(seconds):
        for ki, key in enumerate(keys):
            value = (t * 7 + ki * 13 + 3) % 97  # deterministic, spread across [0, 96]
            events.append({"ts": float(t), "key": key, "value": float(value)})
    return events


def _events(raw: list[dict[str, Any]]) -> list[Event]:
    return [Event(ts=float(o["ts"]), key=str(o["key"]), value=float(o["value"]), raw=o) for o in raw]


def _ref_percentile(values: list[float], p: float) -> float:
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    idx = p * (len(s) - 1)
    lo, hi = math.floor(idx), math.ceil(idx)
    return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (idx - lo)


def _reference(raw: list[dict[str, Any]], size: float) -> dict[tuple[float, str], dict[str, float]]:
    """An independent tumbling aggregator (no watermark), to cross-check the engine's maths."""
    groups: dict[tuple[float, str], list[float]] = {}
    for o in raw:
        start = math.floor(float(o["ts"]) / size) * size
        groups.setdefault((start, str(o["key"])), []).append(float(o["value"]))
    out: dict[tuple[float, str], dict[str, float]] = {}
    for k, vals in groups.items():
        out[k] = {
            "count": len(vals),
            "sum": sum(vals),
            "min": min(vals),
            "max": max(vals),
            "mean": sum(vals) / len(vals),
            "p95": _ref_percentile(vals, 0.95),
        }
    return out


def correctness(raw: list[dict[str, Any]], size: float = 5.0) -> dict[str, Any]:
    """Compare engine aggregates (no drops) against the independent reference, exactly."""
    spec = WindowSpec.tumbling(size, allowed_lateness=math.inf)
    result = engine.aggregate(_events(raw), spec)
    ref = _reference(raw, size)
    mismatches = 0
    for a in result.aggregates:
        r = ref.get((a.window_start, a.key))
        if (
            r is None
            or a.count != r["count"]
            or not (
                math.isclose(a.sum, r["sum"])
                and math.isclose(a.mean, r["mean"])
                and math.isclose(a.p95, r["p95"])
                and a.min == r["min"]
                and a.max == r["max"]
            )
        ):
            mismatches += 1
    return {
        "windows": result.windows,
        "keys": result.keys,
        "aggregates": len(result.aggregates),
        "reference_aggregates": len(ref),
        "mismatches": mismatches,
        "ok": mismatches == 0 and len(result.aggregates) == len(ref),
    }


def lateness() -> dict[str, Any]:
    """A crafted stream with known late events: with lateness=1s exactly the two stragglers must be dropped."""
    raw = [
        {"ts": 0.0, "key": "k", "value": 1.0},
        {"ts": 1.0, "key": "k", "value": 2.0},
        {"ts": 9.0, "key": "k", "value": 3.0},  # advances the watermark to 8.0 (lateness 1s)
        {"ts": 2.0, "key": "k", "value": 9.0},  # window [0,5) end 5 <= 8 -> LATE, dropped
        {"ts": 3.0, "key": "k", "value": 9.0},  # also LATE, dropped
    ]
    spec = WindowSpec.tumbling(5.0, allowed_lateness=1.0)
    result = engine.aggregate(_events(raw), spec)
    first = next((a for a in result.aggregates if a.window_start == 0.0), None)
    return {
        "events": result.total,
        "late": result.late,
        "expected_late": 2,
        # the two late events (value 9) must not pollute the first window's sum (1 + 2 = 3)
        "first_window_sum": first.sum if first else None,
        "ok": result.late == 2 and first is not None and math.isclose(first.sum, 3.0),
    }


def throughput(seconds: int = 20000) -> dict[str, Any]:
    """Aggregate a large stream and report events/second (machine-dependent)."""
    raw = make_stream(seconds=seconds)
    events = _events(raw)
    spec = WindowSpec.tumbling(60.0)
    start = time.perf_counter()
    result = engine.aggregate(events, spec)
    elapsed = time.perf_counter() - start
    return {
        "events": result.total,
        "seconds": round(elapsed, 4),
        "events_per_sec": round(result.total / elapsed) if elapsed else 0,
    }


def trap() -> dict[str, Any]:
    """Edge cases: window-boundary placement, out-of-order within lateness, sliding overlap, single-value p95."""
    results: dict[str, bool] = {}

    # an event exactly on a boundary belongs to the later window (half-open [start, end))
    r = engine.aggregate(_events([{"ts": 5.0, "key": "k", "value": 1.0}]), WindowSpec.tumbling(5.0))
    results["boundary"] = len(r.aggregates) == 1 and r.aggregates[0].window_start == 5.0

    # out-of-order but within lateness is kept, not dropped
    raw = [{"ts": 4.0, "key": "k", "value": 1.0}, {"ts": 1.0, "key": "k", "value": 2.0}]
    r = engine.aggregate(_events(raw), WindowSpec.tumbling(5.0, allowed_lateness=10.0))
    results["out_of_order_kept"] = r.late == 0 and r.aggregates[0].count == 2

    # a sliding window: one event lands in multiple overlapping windows
    r = engine.aggregate(_events([{"ts": 6.0, "key": "k", "value": 1.0}]), WindowSpec.sliding(10.0, 5.0))
    results["sliding_overlap"] = len(r.aggregates) == 2

    # p95 of a single value is that value
    r = engine.aggregate(_events([{"ts": 0.0, "key": "k", "value": 42.0}]), WindowSpec.tumbling(5.0))
    results["single_value_p95"] = math.isclose(r.aggregates[0].p95, 42.0)

    passed = sum(1 for ok in results.values() if ok)
    return {"cases": len(results), "passed": passed, "ok": passed == len(results), "detail": results}


def measure(work: Path | None = None) -> dict[str, Any]:
    raw = make_stream(seconds=60)
    return {
        "streamstat": __version__,
        "stream_events": len(raw),
        "correctness": correctness(raw),
        "lateness": lateness(),
        "throughput": throughput(),
        "trap": trap(),
    }


def headline(data: dict[str, Any]) -> str:
    c, la, th, t = data["correctness"], data["lateness"], data["throughput"], data["trap"]
    return (
        f"correctness {'ok' if c['ok'] else 'FAIL'} ({c['aggregates']} aggregates, {c['mismatches']} mismatches); "
        f"lateness {'ok' if la['ok'] else 'FAIL'} ({la['late']}/{la['expected_late']} dropped); "
        f"throughput {th['events_per_sec']:,} ev/s; trap {t['passed']}/{t['cases']}"
    )


def to_markdown(data: dict[str, Any]) -> str:
    c, la, th, t = data["correctness"], data["lateness"], data["throughput"], data["trap"]
    return (
        "\n".join(
            [
                "# Measurement",
                "",
                f"streamstat {data['streamstat']}, on a deterministic {data['stream_events']}-event stream.",
                "",
                "## Aggregate correctness",
                "",
                f"Engine aggregates are compared, exactly, against an independent reference aggregator over "
                f"{c['aggregates']} (window, key) groups: **{c['mismatches']} mismatches**.",
                "",
                "## Late-event handling",
                "",
                f"On a crafted stream with two stragglers past the watermark, **{la['late']} of "
                f"{la['expected_late']}** late events are dropped and the open window's sum stays correct.",
                "",
                "## Throughput",
                "",
                f"Aggregating {th['events']:,} events took {th['seconds']:g}s - **{th['events_per_sec']:,} events/s** "
                f"(single-threaded, machine-dependent; see machine.txt).",
                "",
                "## Regression trap",
                "",
                f"**{t['passed']}/{t['cases']}** edge cases pass: window-boundary placement, out-of-order within "
                f"lateness, sliding-window overlap, single-value p95.",
                "",
            ]
        )
        + "\n"
    )


def figure(data: dict[str, Any], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Show the aggregated sum per window for each key on the reference stream - the analytics the tool produces.
    raw = make_stream(seconds=60)
    spec = WindowSpec.tumbling(10.0)
    result = engine.aggregate(_events(raw), spec)
    starts = sorted({a.window_start for a in result.aggregates})
    keys = sorted({a.key for a in result.aggregates})
    by = {(a.window_start, a.key): a.sum for a in result.aggregates}

    fig, ax = plt.subplots(figsize=(10, 4.2))
    width = 0.8 / max(len(keys), 1)
    palette = ["#2563eb", "#16a34a", "#d97706"]
    for ki, key in enumerate(keys):
        xs = [i + ki * width for i in range(len(starts))]
        ax.bar(xs, [by.get((s, key), 0) for s in starts], width=width, label=key, color=palette[ki % len(palette)])
    ax.set_xticks([i + width for i in range(len(starts))])
    ax.set_xticklabels([f"{s:g}" for s in starts])
    ax.set_xlabel("window start (s)")
    ax.set_ylabel("sum(value)")
    ax.set_title(f"streamstat {data['streamstat']} - windowed sum per key (10s tumbling)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def write(data: dict[str, Any], out_dir: Path, make_figure: bool = True) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measure.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (out_dir / "measure.md").write_text(to_markdown(data), encoding="utf-8")
    if make_figure:
        figure(data, out_dir / "measure.png")
