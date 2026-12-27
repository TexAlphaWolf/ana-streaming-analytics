"""The measurement: correctness, lateness, throughput, trap, and rendered outputs."""

from __future__ import annotations

from pathlib import Path

from streamstat import measure


def test_make_stream_deterministic() -> None:
    a = measure.make_stream(seconds=10)
    b = measure.make_stream(seconds=10)
    assert a == b and len(a) == 30  # 10 seconds * 3 keys


def test_correctness() -> None:
    c = measure.correctness(measure.make_stream(seconds=60))
    assert c["ok"] and c["mismatches"] == 0
    assert c["aggregates"] == c["reference_aggregates"]


def test_lateness() -> None:
    la = measure.lateness()
    assert la["ok"] and la["late"] == 2 and la["first_window_sum"] == 3.0


def test_throughput() -> None:
    th = measure.throughput(seconds=2000)
    assert th["events"] == 6000 and th["events_per_sec"] > 0


def test_trap() -> None:
    t = measure.trap()
    assert t["ok"] and t["passed"] == 4 and t["cases"] == 4


def test_measure_and_render(tmp_path: Path) -> None:
    data = measure.measure()
    assert data["streamstat"] == "1.0.0"
    head = measure.headline(data)
    assert "correctness ok" in head and "trap 4/4" in head
    md = measure.to_markdown(data)
    assert "# Measurement" in md and "Late-event handling" in md
    measure.write(data, tmp_path)
    assert (tmp_path / "measure.json").exists()
    assert (tmp_path / "measure.png").stat().st_size > 5000


def test_write_without_figure(tmp_path: Path) -> None:
    measure.write(measure.measure(), tmp_path, make_figure=False)
    assert not (tmp_path / "measure.png").exists()
