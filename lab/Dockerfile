# The lab runner: produces the demo stream into Redpanda, consumes it back, aggregates and asserts. Self-contained.
FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[kafka]"

COPY bench/stream.jsonl /lab/stream.jsonl
COPY lab/run_lab.sh /usr/local/bin/run_lab.sh
RUN chmod +x /usr/local/bin/run_lab.sh

WORKDIR /work
CMD ["/usr/local/bin/run_lab.sh"]
