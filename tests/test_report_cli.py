"""Report renderers, the HTML dashboard, and the command-line interface."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from streamstat import cli, engine, report, sources
from streamstat.cli import main
from streamstat.model import WindowSpec


def _result(events_file: Path):  # type: ignore[no-untyped-def]
    spec = WindowSpec.tumbling(5.0)
    return engine.aggregate(sources.read(events_file), spec), spec


def test_render_formats(events_file: Path) -> None:
    result, spec = _result(events_file)
    assert "events" in report.render(result, spec, "text")
    assert json.loads(report.render(result, spec, "json"))["summary"]["events"] == 4
    assert report.render(result, spec, "csv").startswith("window_start,")
    assert report.render(result, spec, "markdown").startswith("# Aggregates")


def test_dashboard_html(events_file: Path) -> None:
    result, spec = _result(events_file)
    html = report.dashboard_html(result, spec, metric="sum", title="Demo")
    assert html.startswith("<!doctype html>")
    assert "<svg" in html and "Demo" in html and "<rect" in html


def test_dashboard_bad_metric(events_file: Path) -> None:
    result, spec = _result(events_file)
    with pytest.raises(ValueError, match="unknown metric"):
        report.dashboard_html(result, spec, metric="median")


def test_cli_aggregate(events_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "agg.json"
    assert main(["aggregate", str(events_file), "--size", "5", "-f", "json", "-o", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["summary"]["windows"] == 2


def test_cli_aggregate_sliding(events_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["aggregate", str(events_file), "--size", "10", "--slide", "5"]) == 0
    assert "events" in capsys.readouterr().out


def test_cli_dashboard(events_file: Path, tmp_path: Path) -> None:
    out = tmp_path / "d.html"
    assert main(["dashboard", str(events_file), "--size", "5", "--metric", "count", "-o", str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("<!doctype html>")


def test_cli_missing_file(tmp_path: Path) -> None:
    assert main(["aggregate", str(tmp_path / "nope.jsonl"), "--size", "5"]) == 2
    assert main(["dashboard", str(tmp_path / "nope.jsonl"), "--size", "5", "-o", str(tmp_path / "x.html")]) == 2


def test_cli_measure(tmp_path: Path) -> None:
    assert main(["measure", "--out", str(tmp_path / "r"), "--no-figure"]) == 0
    assert (tmp_path / "r" / "measure.json").exists()


def test_cli_produce_consume_monkeypatched(
    events_file: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import streamstat.kafka_io as kio

    monkeypatch.setattr(kio, "produce", lambda bootstrap, topic, events: sum(1 for _ in events))
    assert main(["produce", str(events_file), "--bootstrap", "x:9092", "--topic", "t"]) == 0
    assert "produced 4 events" in capsys.readouterr().out

    monkeypatch.setattr(kio, "consume", lambda *a, **k: list(sources.read(events_file)))
    out_args = ["consume", "--bootstrap", "x:9092", "--topic", "t", "--size", "5", "-f", "json"]
    assert main(out_args) == 0


def test_emit_stdout(capsys: pytest.CaptureFixture[str]) -> None:
    cli._emit("hi\n", None)
    assert capsys.readouterr().out == "hi\n"
