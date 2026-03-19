from __future__ import annotations

from pathlib import Path


def _repo_root() -> Path:
    # utils/ is at repo_root/utils/
    return Path(__file__).resolve().parents[1]


def load_prompt(relative_path: str) -> str:
    path = _repo_root() / relative_path
    return path.read_text(encoding="utf-8")

