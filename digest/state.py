"""Seen-paper state. A plain JSON file so the daily commit is readable in a diff."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .models import Paper


class State:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.seen: dict[str, str] = {}
        self.last_run: str | None = None
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.seen = data.get("seen", {})
            self.last_run = data.get("last_run")

    def is_new(self, paper: Paper) -> bool:
        return paper.arxiv_id not in self.seen

    def mark(self, papers: list[Paper], now: datetime | None = None) -> None:
        stamp = (now or datetime.now(timezone.utc)).date().isoformat()
        for paper in papers:
            self.seen.setdefault(paper.arxiv_id, stamp)
        self.last_run = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "last_run": self.last_run,
            "count": len(self.seen),
            "seen": dict(sorted(self.seen.items(), reverse=True)),
        }
        self.path.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    def __len__(self) -> int:
        return len(self.seen)
