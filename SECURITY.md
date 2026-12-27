# Security Policy

## Scope

streamstat reads event data from a JSONL file or a Kafka/Redpanda topic and writes aggregates or an HTML dashboard.
It does not execute event content; values are parsed as numbers and keys as strings.

## The HTML dashboard

The dashboard escapes keys and the title before embedding them, to avoid HTML injection from event data. It is a
self-contained file with no external scripts or network calls.

## Reporting a vulnerability

If you find a security issue in streamstat itself, please open a private security advisory on the GitHub repository
rather than a public issue. Include the version, how to reproduce it, and the impact. You will get an initial
response within a few days.

## Supported versions

The latest released version on the default branch is supported.
