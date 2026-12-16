"""Finished quizzes and study sessions, one JSON object per line."""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional


class ActivityLog:
    PATH = os.path.join("data", "activity.jsonl")

    def __init__(self, path: Optional[str] = None):
        self.path = path or self.PATH

    def add(self, kind: str, **fields) -> Dict:
        entry = {"kind": kind, "date": datetime.now().isoformat(timespec="seconds"), **fields}
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        return entry

    def entries(self, kind: Optional[str] = None) -> List[Dict]:
        try:
            with open(self.path, encoding="utf-8") as f:
                lines = f.readlines()
        except FileNotFoundError:
            return []
        out = []
        for line in lines:
            try:
                entry = json.loads(line)
                datetime.fromisoformat(entry["date"])
            except (ValueError, KeyError, TypeError):
                continue  # a line cut short by a crash shouldn't hide the rest
            if kind is None or entry.get("kind") == kind:
                out.append(entry)
        return out


def review_entries(engine) -> List[Dict]:
    """Reviews from the spaced repetition history, shaped like log entries."""
    out = []
    for item in engine.items.values():
        for h in item.history:
            out.append({"kind": "review", "topic": item.topic_name, "date": h["date"],
                        "success": h.get("success")})
    return out
