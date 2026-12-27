"""Kafka/Redpanda source and sink. Optional: needs the `kafka` extra (kafka-python). Exercised by the live lab."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from typing import Any

from streamstat.model import Event
from streamstat.sources import parse_event


def _import_kafka() -> Any:
    try:
        import kafka
    except ImportError as e:  # pragma: no cover - guarded import
        raise RuntimeError("the 'kafka' extra is required: pip install 'streamstat[kafka]'") from e
    return kafka


def produce(bootstrap: str, topic: str, events: Iterable[dict[str, Any]], acks: str | int = "all") -> int:
    """Publish raw event dicts as JSON to a topic. Returns the number sent."""
    kafka = _import_kafka()
    producer = kafka.KafkaProducer(
        bootstrap_servers=bootstrap,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        acks=acks,
    )
    n = 0
    try:
        for obj in events:
            producer.send(topic, obj)
            n += 1
        producer.flush()
    finally:
        producer.close()
    return n


def consume(bootstrap: str, topic: str, max_messages: int, timeout_ms: int = 10000) -> Iterator[Event]:
    """Read up to max_messages events from the start of a topic, stopping after timeout_ms of silence."""
    kafka = _import_kafka()
    consumer = kafka.KafkaConsumer(
        topic,
        bootstrap_servers=bootstrap,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=timeout_ms,
        value_deserializer=lambda b: json.loads(b.decode("utf-8")),
    )
    try:
        for count, message in enumerate(consumer, start=1):
            yield parse_event(message.value)
            if count >= max_messages:
                break
    finally:
        consumer.close()
