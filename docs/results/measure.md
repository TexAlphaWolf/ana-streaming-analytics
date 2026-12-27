# Measurement

streamstat 1.0.0, on a deterministic 180-event stream.

## Aggregate correctness

Engine aggregates are compared, exactly, against an independent reference aggregator over 36 (window, key) groups: **0 mismatches**.

## Late-event handling

On a crafted stream with two stragglers past the watermark, **2 of 2** late events are dropped and the open window's sum stays correct.

## Throughput

Aggregating 60,000 events took 0.0338s - **1,772,685 events/s** (single-threaded, machine-dependent; see machine.txt).

## Regression trap

**4/4** edge cases pass: window-boundary placement, out-of-order within lateness, sliding-window overlap, single-value p95.

