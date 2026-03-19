from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class StoredAnalysis:
    created_at_iso: str
    target_role: str | None
    result: dict[str, Any]


class MemoryStore:
    def __init__(self, base_dir: str | None = None) -> None:
        if base_dir is None:
            base_dir = str(Path(__file__).resolve().parents[2] / ".data" / "memory")
        self._base = Path(base_dir)
        self._base.mkdir(parents=True, exist_ok=True)

    def _path(self, user_id: str) -> Path:
        safe = "".join(ch for ch in user_id if ch.isalnum() or ch in {"-", "_"})
        if not safe:
            safe = "anonymous"
        return self._base / f"{safe}.json"

    def load(self, user_id: str) -> list[StoredAnalysis]:
        p = self._path(user_id)
        if not p.exists():
            return []
        data = json.loads(p.read_text(encoding="utf-8"))
        out: list[StoredAnalysis] = []
        for item in data.get("items", []):
            out.append(
                StoredAnalysis(
                    created_at_iso=str(item.get("created_at_iso", "")),
                    target_role=item.get("target_role"),
                    result=dict(item.get("result", {})),
                )
            )
        return out

    def append(self, user_id: str, analysis: StoredAnalysis) -> None:
        p = self._path(user_id)
        existing = {"items": []}
        if p.exists():
            existing = json.loads(p.read_text(encoding="utf-8"))
        existing.setdefault("items", []).append(asdict(analysis))
        # Keep last 20
        existing["items"] = existing["items"][-20:]
        p.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")

