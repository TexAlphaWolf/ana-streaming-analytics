"""The committed docs agree with the code: README numbers come from measure.json, and measure.md matches."""

from __future__ import annotations

import json
import re

from conftest import ROOT
from streamstat import measure

RESULTS = ROOT / "docs" / "results"
M = json.loads((RESULTS / "measure.json").read_text(encoding="utf-8"))
README = re.sub(r"\s+", " ", (ROOT / "README.md").read_text(encoding="utf-8"))


def test_measure_md_is_rendered_from_json() -> None:
    assert (RESULTS / "measure.md").read_text(encoding="utf-8") == measure.to_markdown(M)
    assert (RESULTS / "measure.png").stat().st_size > 5000


def test_version() -> None:
    assert M["streamstat"] == "1.0.0"


def test_correctness_matches_readme() -> None:
    c = M["correctness"]
    assert c["ok"] and c["mismatches"] == 0
    assert c["aggregates"] == c["reference_aggregates"] == 36
    assert "36 (window, key) groups" in README
    assert "0 mismatches" in README


def test_lateness_matches_readme() -> None:
    la = M["lateness"]
    assert la["ok"] and la["late"] == la["expected_late"] == 2
    assert "2 of 2" in README


def test_trap_matches_readme() -> None:
    t = M["trap"]
    assert t["ok"] and t["passed"] == t["cases"] == 4
    assert "4/4" in README


def test_throughput_present() -> None:
    assert M["throughput"]["events_per_sec"] > 0


def test_machine_recorded() -> None:
    assert (RESULTS / "machine.txt").read_text(encoding="utf-8").strip()
