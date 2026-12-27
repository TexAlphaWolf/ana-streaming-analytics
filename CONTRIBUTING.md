# Contributing

## Setup

```bash
python -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Checks

```bash
ruff check .
ruff format --check .
mypy
pytest --cov
```

All four must pass. CI runs the same on Python 3.11 to 3.14, on Linux and Windows, stands up Redpanda in a container
and round-trips the demo stream through it, and runs the Docker image end to end.

## Where things live

- Windowing, watermark and reduction: `src/streamstat/engine.py`.
- Event parsing: `src/streamstat/sources.py`; Kafka I/O: `src/streamstat/kafka_io.py`.
- Rendering and the HTML dashboard: `src/streamstat/report.py`.
- The measurement: `src/streamstat/measure.py`; regenerate results with `streamstat measure --out docs/results`.
- The demo stream for the lab: `python bench/make_stream.py` writes `bench/stream.jsonl`.

See `docs/architecture.md` for the layering.
