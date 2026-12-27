"""The streamstat command line: aggregate a stream, build a dashboard, and produce/consume via Kafka."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from streamstat import __version__, engine, report, sources
from streamstat.model import WindowSpec


def _spec(args: argparse.Namespace) -> WindowSpec:
    return WindowSpec(size=args.size, slide=args.slide or args.size, allowed_lateness=args.lateness)


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def cmd_aggregate(args: argparse.Namespace) -> int:
    if not Path(args.events).exists():
        sys.stderr.write(f"file not found: {args.events}\n")
        return 2
    result = engine.aggregate(sources.read(args.events), _spec(args))
    _emit(report.render(result, _spec(args), args.format), args.out)
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    if not Path(args.events).exists():
        sys.stderr.write(f"file not found: {args.events}\n")
        return 2
    spec = _spec(args)
    result = engine.aggregate(sources.read(args.events), spec)
    html = report.dashboard_html(result, spec, metric=args.metric, title=args.title)
    _emit(html, args.out)
    return 0


def cmd_produce(args: argparse.Namespace) -> int:
    from streamstat import kafka_io

    raw = (ev.raw for ev in sources.read(args.events))
    n = kafka_io.produce(args.bootstrap, args.topic, raw)
    print(f"produced {n} events to {args.topic}")
    return 0


def cmd_consume(args: argparse.Namespace) -> int:
    from streamstat import kafka_io

    spec = _spec(args)
    events = list(kafka_io.consume(args.bootstrap, args.topic, args.max, timeout_ms=args.timeout))
    result = engine.aggregate(events, spec)
    _emit(report.render(result, spec, args.format), args.out)
    return 0


def cmd_measure(args: argparse.Namespace) -> int:
    from streamstat import measure

    data = measure.measure(Path(args.work))
    measure.write(data, Path(args.out), make_figure=not args.no_figure)
    print(measure.headline(data))
    return 0


def _add_window_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--size", type=float, required=True, help="window size in seconds")
    p.add_argument("--slide", type=float, help="slide in seconds (default: = size, i.e. tumbling)")
    p.add_argument("--lateness", type=float, default=0.0, help="allowed lateness in seconds (default 0)")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="streamstat", description=__doc__)
    p.add_argument("--version", action="version", version=f"streamstat {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("aggregate", help="windowed aggregates over a JSONL event file")
    a.add_argument("events")
    _add_window_args(a)
    a.add_argument("-f", "--format", choices=report.FORMATS, default="text")
    a.add_argument("-o", "--out")
    a.set_defaults(func=cmd_aggregate)

    d = sub.add_parser("dashboard", help="render a self-contained HTML dashboard from a JSONL event file")
    d.add_argument("events")
    _add_window_args(d)
    d.add_argument("--metric", default="sum", help="bar-chart metric: count/sum/min/max/mean/p95")
    d.add_argument("--title", default="Stream analytics")
    d.add_argument("-o", "--out", required=True, help="output HTML file")
    d.set_defaults(func=cmd_dashboard)

    pr = sub.add_parser("produce", help="publish a JSONL event file to a Kafka/Redpanda topic")
    pr.add_argument("events")
    pr.add_argument("--bootstrap", required=True)
    pr.add_argument("--topic", required=True)
    pr.set_defaults(func=cmd_produce)

    co = sub.add_parser("consume", help="consume events from a topic and aggregate them")
    co.add_argument("--bootstrap", required=True)
    co.add_argument("--topic", required=True)
    co.add_argument("--max", type=int, default=100000, help="max messages to read")
    co.add_argument("--timeout", type=int, default=10000, help="idle timeout in ms")
    _add_window_args(co)
    co.add_argument("-f", "--format", choices=report.FORMATS, default="text")
    co.add_argument("-o", "--out")
    co.set_defaults(func=cmd_consume)

    m = sub.add_parser("measure", help="run the measurement (correctness, lateness, throughput, trap)")
    m.add_argument("--work", default="bench/work")
    m.add_argument("--out", default="docs/results")
    m.add_argument("--no-figure", action="store_true")
    m.set_defaults(func=cmd_measure)

    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
