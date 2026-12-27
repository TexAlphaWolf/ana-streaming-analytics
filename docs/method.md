# Method

streamstat is measured four ways, all reproducible with `tools/run_real.ps1` (or `streamstat measure`). The demo
stream has fixed contents, so the correctness, lateness and trap numbers are identical on every run; only throughput
varies by machine.

## 1. Aggregate correctness

The engine aggregates a deterministic 180-event stream (3 keys over 60 seconds) into 5-second tumbling windows, with
lateness set high enough that nothing is dropped. The result is compared, **exactly**, against an independent
reference aggregator that groups events by window and key and computes count/sum/min/max/mean/p95 a second, simpler
way. Over the 36 (window, key) groups there are **0 mismatches** — the windowing and the statistics agree with a
from-scratch computation.

## 2. Late-event handling

A small crafted stream sends two events, then a far-future event that advances the watermark past the first window,
then two stragglers that belong to the now-closed first window. With an allowed lateness of one second, exactly those
**two stragglers are dropped**, and the first window's sum reflects only the events that arrived in time. This is the
behaviour that separates an event-time processor from a naive `GROUP BY floor(ts)`.

## 3. Throughput

The engine aggregates a large synthetic stream and reports events per second. It is single-threaded and
machine-dependent, so the committed figure comes from the reference machine (`docs/results/machine.txt`); it is
reported to show the engine is not pathologically slow, not as a benchmark claim.

## 4. Regression trap

Four edge cases, each a tiny hand-checked scenario: an event exactly on a window boundary lands in the later window
(half-open `[start, end)`); an out-of-order event still within the allowed lateness is kept, not dropped; a single
event in a sliding configuration lands in both overlapping windows; and the p95 of a single value is that value. A
regression in any of these turns the trap red.

## The live lab

Separately from the numbers, the `lab/` compose stack proves the Kafka path end to end: a Redpanda broker starts,
the runner **produces** the 180-event demo stream to a topic, **consumes** it back and **aggregates** it, asserting
all 180 events round-tripped into the expected 6 windows across 3 keys. CI runs this on every push.
