from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BASELINE_PATH = DATA / "baseline.json"
SPREAD_PATH = DATA / "spread_latest.json"
JOURNAL_DIR = DATA / "journal"


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_baseline() -> dict[str, Any]:
    return load_json(BASELINE_PATH)


def load_spread() -> dict[str, Any]:
    if not SPREAD_PATH.exists():
        return {}
    return load_json(SPREAD_PATH)
