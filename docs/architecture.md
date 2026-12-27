# Architecture

streamstat is a small, dependency-free Python package (Kafka and the figure are optional extras).

```
JSONL / Kafka ──▶ sources / kafka_io ──▶ Event ──▶ engine.aggregate ──▶ Aggregate[] ──▶ report
                  (parse)                           (windows, watermark,                (text/json/csv/
                                                     lateness, reduce)                   markdown/HTML)
```

## Layers

- **`model`** — `Event` (event-time ts, key, value), `WindowSpec` (size/slide/allowed_lateness; tumbling when
  slide == size), and `Aggregate` (the per-window, per-key result).
- **`sources`** — parse events from JSON Lines (a file or any iterable), accepting `ts`/`time`/`timestamp` (epoch or
  ISO-8601), `key`/`k`, and `value`/`v`/`val`.
- **`engine`** — `window_starts()` maps a timestamp to the windows it belongs to; `aggregate()` is a single pass that
  advances a watermark, drops (and counts) late events, and reduces each window-key bucket to count/sum/min/max/
  mean/p95; `percentile()` is a linear-interpolated percentile.
- **`report`** — renders aggregates as text, JSON, CSV, markdown, or a self-contained HTML dashboard with inline-SVG
  bars (no JS, no external assets).
- **`kafka_io`** (optional) — produce a JSONL stream to a topic and consume events back (kafka-python).
- **`measure`** — correctness vs an independent reference, lateness handling, throughput and the trap, plus the figure.
- **`cli`** — `aggregate`, `dashboard`, `produce`, `consume`, `measure`.

## Why event-time with a watermark

Grouping by arrival order, or by `floor(ts / size)` with no lateness policy, silently mis-buckets out-of-order data
and lets arbitrarily old events mutate windows that should be final. An event-time window plus a watermark makes the
contract explicit: a window closes once the watermark passes its end, and anything later is late — counted, not
quietly folded in. That is the property a streaming analytics layer has to get right, and the one the measurement
pins down.
