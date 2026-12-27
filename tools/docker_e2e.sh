#!/usr/bin/env bash
# End to end for the streamstat image: version, then aggregate a small stream (read-only mount, output to stdout).
set -euo pipefail
IMG="${1:-streamstat}"

test "$(docker run --rm "$IMG" --version)" = "streamstat 1.0.0"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
printf '%s\n' \
  '{"ts":0,"key":"web","value":10}' \
  '{"ts":1,"key":"web","value":20}' \
  '{"ts":3,"key":"api","value":5}' \
  '{"ts":6,"key":"web","value":30}' > "$tmp/s.jsonl"

out="$(docker run --rm -v "$tmp/s.jsonl:/data/s.jsonl:ro" "$IMG" aggregate /data/s.jsonl --size 5 -f json)"
echo "$out" | grep -q '"windows": 2' || { echo "unexpected: $out"; exit 1; }
echo "$out" | grep -q '"events": 4' || { echo "unexpected: $out"; exit 1; }

# a missing file is a usage error (exit 2)
set +e
docker run --rm "$IMG" aggregate /data/missing.jsonl --size 5 >/dev/null 2>&1
test $? -eq 2 || { echo "expected exit 2 for missing file"; exit 1; }
set -e

echo "docker e2e ok"
