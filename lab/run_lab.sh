#!/usr/bin/env bash
# Inside the lab: wait for Redpanda, produce the demo stream to a topic, consume it back, aggregate and assert.
set -euo pipefail

BOOT="${BOOTSTRAP:-redpanda:9092}"
TOPIC="${TOPIC:-demo}"
OUT="/out/${RUN:-run1}"
mkdir -p "$OUT"
host="${BOOT%%:*}"
port="${BOOT##*:}"

echo "== waiting for Redpanda at $BOOT =="
for _ in $(seq 1 60); do
    (echo > "/dev/tcp/${host}/${port}") >/dev/null 2>&1 && break
    sleep 1
done

echo "== produce the demo stream =="
streamstat produce /lab/stream.jsonl --bootstrap "$BOOT" --topic "$TOPIC"

echo "== consume it back and aggregate (10s tumbling windows) =="
streamstat consume --bootstrap "$BOOT" --topic "$TOPIC" --max 180 --timeout 15000 \
    --size 10 -f json -o "$OUT/aggregate.json"
streamstat consume --bootstrap "$BOOT" --topic "$TOPIC" --max 180 --timeout 15000 --size 10

echo "== assert all 180 events round-tripped and were aggregated =="
python3 - "$OUT/aggregate.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
s = d["summary"]
assert s["events"] == 180, s
assert s["keys"] == 3 and s["windows"] == 6, s
print(f"round-tripped {s['events']} events into {len(d['aggregates'])} aggregates")
PY
echo "== wrote $OUT =="
