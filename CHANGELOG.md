# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses semantic versioning.

## [1.0.0] - 2026-12-27

### Added

- First stable release.
- `streamstat` CLI: `aggregate`, `dashboard`, `produce`, `consume`, `measure`.
- Event-time tumbling and sliding windows, keyed, with a watermark and allowed-lateness policy that drops and counts
  late events.
- Aggregates: count, sum, min, max, mean and p95 per window per key.
- Output as text, JSON, CSV, markdown, or a self-contained HTML dashboard (inline SVG, no dependencies).
- Optional Kafka/Redpanda source and sink (kafka extra).
- Measurement: aggregate correctness vs an independent reference, late-event handling, throughput, and a regression
  trap, with a summary figure.
- Docker image, a containerised Redpanda round-trip lab, and CI across Python 3.11-3.14 on Linux and Windows.
