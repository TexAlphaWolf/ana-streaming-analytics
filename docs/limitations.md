# Limitations and scope

streamstat is a focused event-time windowing engine, not a distributed stream-processing framework. What it
deliberately does and does not do:

- **Single process, in-memory window state.** It holds each open window's values in memory to compute exact
  percentiles, and reduces them when the stream ends (or when a bounded consume finishes). It is ideal for bounded
  streams, backfills, per-batch analytics and moderate live volumes — not for unbounded, multi-node pipelines. For
  that, reach for Flink or Kafka Streams; streamstat is the lightweight, inspectable counterpart.

- **At-least-once reading, no offset commits.** The Kafka consumer reads from the earliest offset for a bounded run
  and does not commit offsets or coordinate a consumer group for exactly-once semantics. It is built for analysis and
  demos, not for being the system of record.

- **One numeric value per event.** Each event carries a single `value`; multi-field records and custom reducers are
  out of scope. The aggregates are the fixed set count/sum/min/max/mean/p95.

- **Watermark from observed max event time.** The watermark trails the largest timestamp seen so far; there is no
  per-partition watermark or idle-source handling. For the single-stream, single-reader model this is exactly right,
  but it is not the multi-partition watermark merging a distributed engine does.

- **Percentile is exact, not streaming.** p95 is computed from the window's buffered values (exact), not via a
  streaming sketch (t-digest/DDSketch). That trades memory for exactness, which suits bounded windows.
