"""Rendering aggregates as text, JSON, CSV, markdown, or a self-contained HTML dashboard (inline SVG, no deps)."""

from __future__ import annotations

import html
import io
import json
from typing import Any

from streamstat import __version__
from streamstat.engine import AggregationResult
from streamstat.model import WindowSpec

FORMATS = ("text", "json", "csv", "markdown")
_METRICS = ("count", "sum", "min", "max", "mean", "p95")


def _summary(result: AggregationResult, spec: WindowSpec) -> dict[str, Any]:
    return {
        "events": result.total,
        "kept": result.kept,
        "late": result.late,
        "windows": result.windows,
        "keys": result.keys,
        "window": {"size": spec.size, "slide": spec.slide, "allowed_lateness": spec.allowed_lateness},
    }


def render(result: AggregationResult, spec: WindowSpec, fmt: str) -> str:
    if fmt == "json":
        payload = {
            "tool": f"streamstat {__version__}",
            "summary": _summary(result, spec),
            "aggregates": [a.to_dict() for a in result.aggregates],
        }
        return json.dumps(payload, indent=2) + "\n"
    if fmt == "csv":
        buf = io.StringIO()
        buf.write("window_start,window_end,key,count,sum,min,max,mean,p95\n")
        for a in result.aggregates:
            buf.write(f"{a.window_start},{a.window_end},{a.key},{a.count},{a.sum},{a.min},{a.max},{a.mean},{a.p95}\n")
        return buf.getvalue()
    if fmt == "markdown":
        out = [
            "# Aggregates",
            "",
            f"{result.total} events, {result.kept} kept, {result.late} late; "
            f"{result.windows} windows, {result.keys} keys.",
            "",
            "| Window start | Key | Count | Sum | Min | Max | Mean | p95 |",
            "|---:|---|---:|---:|---:|---:|---:|---:|",
        ]
        for a in result.aggregates:
            out.append(
                f"| {a.window_start:g} | {a.key} | {a.count} | {a.sum:g} | {a.min:g} | {a.max:g} | "
                f"{a.mean:.3f} | {a.p95:.3f} |"
            )
        return "\n".join(out) + "\n"
    # text
    lines = [
        f"{result.total} events, {result.kept} kept, {result.late} late; {result.windows} windows, {result.keys} keys"
    ]
    for a in result.aggregates:
        lines.append(
            f"[{a.window_start:g},{a.window_end:g}) {a.key}: n={a.count} sum={a.sum:g} "
            f"mean={a.mean:.3f} p95={a.p95:.3f}"
        )
    return "\n".join(lines) + "\n"


def dashboard_html(
    result: AggregationResult, spec: WindowSpec, metric: str = "sum", title: str = "Stream analytics"
) -> str:
    """A self-contained HTML dashboard: a summary, a per-key bar chart over windows (inline SVG), and a table."""
    if metric not in _METRICS:
        raise ValueError(f"unknown metric {metric!r}; choose from {_METRICS}")
    starts = sorted({a.window_start for a in result.aggregates})
    keys = sorted({a.key for a in result.aggregates})
    by: dict[tuple[float, str], float] = {(a.window_start, a.key): float(getattr(a, metric)) for a in result.aggregates}
    peak = max(by.values(), default=1.0) or 1.0

    palette = ["#2563eb", "#16a34a", "#d97706", "#9333ea", "#dc2626", "#0891b2", "#4f46e5", "#ca8a04"]
    bar_w, gap, h = 26, 10, 160
    rows = []
    for ki, key in enumerate(keys):
        color = palette[ki % len(palette)]
        bars = []
        for si, start in enumerate(starts):
            v = by.get((start, key), 0.0)
            bh = (v / peak) * (h - 20)
            x = si * (bar_w + gap)
            bars.append(
                f'<rect x="{x}" y="{h - bh:.1f}" width="{bar_w}" height="{bh:.1f}" fill="{color}">'
                f"<title>{html.escape(key)} @ {start:g}: {v:g}</title></rect>"
            )
        width = max(len(starts) * (bar_w + gap), bar_w)
        rows.append(
            f'<div class="chart"><div class="lab"><span class="dot" style="background:{color}"></span>'
            f"{html.escape(key)}</div>"
            f'<svg width="{width}" height="{h}" role="img">{"".join(bars)}</svg></div>'
        )

    table = ["<tr><th>Window start</th><th>Key</th><th>Count</th><th>Sum</th><th>Mean</th><th>p95</th></tr>"]
    for a in result.aggregates:
        table.append(
            f"<tr><td>{a.window_start:g}</td><td>{html.escape(a.key)}</td><td>{a.count}</td>"
            f"<td>{a.sum:g}</td><td>{a.mean:.3f}</td><td>{a.p95:.3f}</td></tr>"
        )

    s = _summary(result, spec)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  :root {{
    color-scheme: light dark;
    --fg:#0f172a; --muted:#64748b; --bg:#ffffff; --card:#f8fafc; --line:#e2e8f0;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --fg:#e2e8f0; --bg:#0f172a; --card:#1e293b; --line:#334155; --muted:#94a3b8; }}
  }}
  body {{ font-family: system-ui, sans-serif; margin: 0; padding: 24px; background: var(--bg); color: var(--fg); }}
  h1 {{ font-size: 1.3rem; margin: 0 0 4px; }}
  .sub {{ color: var(--muted); margin-bottom: 20px; }}
  .cards {{ display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 24px; }}
  .kpi {{
    background: var(--card); border: 1px solid var(--line);
    border-radius: 10px; padding: 12px 18px; min-width: 90px;
  }}
  .kpi b {{ display: block; font-size: 1.5rem; }}
  .kpi span {{ color: var(--muted); font-size: .8rem; }}
  .chart {{ margin: 10px 0; overflow-x: auto; }}
  .lab {{ font-size: .85rem; margin-bottom: 2px; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 20px; font-size: .85rem; }}
  th, td {{ text-align: right; padding: 4px 10px; border-bottom: 1px solid var(--line); }}
  th:nth-child(2), td:nth-child(2) {{ text-align: left; }}
</style></head>
<body>
  <h1>{html.escape(title)}</h1>
  <div class="sub">metric: {metric} · window {spec.size:g}s/{spec.slide:g}s · streamstat {__version__}</div>
  <div class="cards">
    <div class="kpi"><b>{s["events"]}</b><span>events</span></div>
    <div class="kpi"><b>{s["kept"]}</b><span>kept</span></div>
    <div class="kpi"><b>{s["late"]}</b><span>late (dropped)</span></div>
    <div class="kpi"><b>{s["windows"]}</b><span>windows</span></div>
    <div class="kpi"><b>{s["keys"]}</b><span>keys</span></div>
  </div>
  {"".join(rows)}
  <table>{"".join(table)}</table>
</body></html>
"""
