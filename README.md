# ana-streaming-analytics

**streamstat** computes event-time windowed analytics over a stream — the streaming counterpart to a batch pipeline.
It assigns each event to its time windows, trails a **watermark** behind the latest event time, **drops late events**
that arrive after their window has closed, and emits per-window, per-key aggregates (count, sum, min, max, mean, p95)
as text, JSON, CSV, markdown, or a self-contained HTML dashboard. It reads a JSONL file or a **Kafka/Redpanda** topic.

- **Event-time windows.** Tumbling or sliding windows, keyed, computed on the event's own timestamp rather than
  arrival order — so out-of-order events still land in the right window.
- **Watermarks and lateness.** A watermark trails the largest event time by an allowed lateness; an event whose
  window has already closed is counted and dropped, exactly as a real stream processor would.
- **Aggregates that matter.** count, sum, min, max, mean and p95 per window per key.
- **A dashboard, not just numbers.** `streamstat dashboard` renders a standalone HTML page (inline SVG, no
  dependencies) with the windowed bars and a table.

## Results

From `streamstat measure` ([docs/results/measure.md](docs/results/measure.md),
[measure.json](docs/results/measure.json); reproduce with `tools/run_real.ps1`):

- **Aggregate correctness.** The engine's output is compared, exactly, against an independent reference aggregator
  over the **36 (window, key) groups** of a deterministic 180-event stream: **0 mismatches**.
- **Late-event handling.** On a crafted stream with two stragglers past the watermark, **2 of 2** late events are
  dropped and the open window's sum stays correct.
- **Throughput.** Single-threaded aggregation runs in the millions of events per second (exact number is
  machine-dependent — see [docs/results/measure.md](docs/results/measure.md) and `machine.txt`).
- **Regression trap.** **4/4** edge cases pass: window-boundary placement, out-of-order within lateness,
  sliding-window overlap, and single-value p95.

![measurement](docs/results/measure.png)

## Quick start

```bash
pip install .

# windowed aggregates over a JSONL stream (one {"ts","key","value"} object per line)
streamstat aggregate events.jsonl --size 60                 # 60s tumbling windows
streamstat aggregate events.jsonl --size 60 --slide 15      # sliding windows
streamstat aggregate events.jsonl --size 60 --lateness 10 -f json

# a standalone HTML dashboard
streamstat dashboard events.jsonl --size 60 --metric sum -o dashboard.html
```

### From Kafka / Redpanda

```bash
pip install '.[kafka]'
streamstat produce events.jsonl --bootstrap localhost:9092 --topic events
streamstat consume --bootstrap localhost:9092 --topic events --size 60 -f json
```

The `lab/` folder runs the whole loop in containers: a Redpanda broker, plus a runner that produces the demo stream
to a topic, consumes it back and aggregates it —

```bash
docker compose -f lab/docker-compose.yml up --build --abort-on-container-exit --exit-code-from runner
```

## How it works

Each event is placed into every window its timestamp falls in (one for tumbling, several for sliding). A watermark
equal to `max(event time) − allowed_lateness` advances as events arrive; when an event belongs to a window whose end
is already at or before the watermark, it is counted as late and dropped. Closed windows' values are reduced to the
aggregates. See [docs/method.md](docs/method.md) and [docs/architecture.md](docs/architecture.md); scope and
non-goals are in [docs/limitations.md](docs/limitations.md).

CI runs the same on Python 3.11–3.14, on Linux and Windows; stands up **Redpanda in a container and round-trips the
stream through it**; and runs the Docker image end to end.

## License

MIT — see [LICENSE](LICENSE).
