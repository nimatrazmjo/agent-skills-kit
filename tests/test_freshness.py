"""scripts/check_freshness.py with upstream responses stubbed."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_freshness as cf  # noqa: E402

EOL = {
    "https://endoflife.date/api/nodejs.json": [
        {"cycle": "26", "latest": "26.1.0", "eol": "2029-04-30"},
        {"cycle": "24", "latest": "24.25.0", "eol": "2028-04-30"},
    ],
    "https://endoflife.date/api/angular.json": [
        {"cycle": "23", "latest": "23.0.0", "eol": "2028-12-01"},
        {"cycle": "22", "latest": "22.3.4", "eol": "2028-06-30"},
        {"cycle": "21", "latest": "21.2.28", "eol": "2020-01-01"},
    ],
}


def test_reports_drift(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    facts = tmp_path / "facts.json"
    facts.write_text(
        json.dumps(
            {
                "facts": [
                    {
                        "id": "node",
                        "source": "eol:nodejs",
                        "cycle": "24",
                        "stated": "24.24.0",
                        "files": ["skills/docker"],
                    },
                    {
                        "id": "angular-supported",
                        "source": "eol-supported:angular",
                        "stated": ["21", "22"],
                        "files": ["skills/angular"],
                    },
                    {"id": "react", "source": "npm:react", "stated": "19.3.1", "files": ["skills/react"]},
                ]
            }
        )
    )
    monkeypatch.setattr(cf, "FACTS", facts)

    def fake_get(url: str) -> Any:
        if url in EOL:
            return EOL[url]
        if url == "https://registry.npmjs.org/react/latest":
            return {"version": "19.3.1"}
        raise AssertionError(url)

    monkeypatch.setattr(cf, "get", fake_get)
    assert cf.main() == 1
    out = capsys.readouterr().out
    assert "2 of 3 facts drifted" in out
    assert "| node | `24.24.0` | `24.25.0` |" in out
    assert "['22', '23']" in out
    assert "react" not in out.split("|---|")[1]


def test_all_current(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    facts = tmp_path / "facts.json"
    facts.write_text(json.dumps({"facts": [{"id": "react", "source": "npm:react", "stated": "19.3.1", "files": []}]}))
    monkeypatch.setattr(cf, "FACTS", facts)
    monkeypatch.setattr(cf, "get", lambda url: {"version": "19.3.1"})
    assert cf.main() == 0
