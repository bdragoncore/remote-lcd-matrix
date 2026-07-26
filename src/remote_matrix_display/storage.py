from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


class LcdStateStore:
    def __init__(self, path: str) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict:
        if not self._path.exists():
            return {"line1": "", "line2": "", "updated_at": _now_iso()}
        try:
            with self._path.open() as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            return {"line1": "", "line2": "", "updated_at": _now_iso()}
        data.setdefault("line1", "")
        data.setdefault("line2", "")
        data.setdefault("updated_at", _now_iso())
        return data

    def save(self, line1: str, line2: str) -> dict:
        record = {
            "line1": line1,
            "line2": line2,
            "updated_at": _now_iso(),
        }
        self._path.write_text(json.dumps(record, indent=2))
        return record


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()
