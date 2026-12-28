"""Your own notes, kept per topic in data/topic_notes.json.

Topic names match without regard to case, like the review schedule. The notes
also feed `quiz --topic`, which then works without a Gemini key.
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional


class TopicNotes:
    PATH = os.path.join("data", "topic_notes.json")

    def __init__(self, path: Optional[str] = None):
        self.path = path or self.PATH

    def _load(self) -> Dict[str, Dict]:
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _save(self, data: Dict[str, Dict]) -> None:
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self.path)

    @staticmethod
    def _key(topic: str) -> str:
        return " ".join(topic.split()).lower()

    def add(self, topic: str, text: str) -> int:
        """Append a note; returns how many notes the topic has now."""
        topic, text = " ".join(topic.split()), text.strip()
        if not topic or not text:
            raise ValueError("Both a topic and some text are needed.")
        data = self._load()
        key = self._key(topic)
        entry = data.get(key)
        if not isinstance(entry, dict) or not isinstance(entry.get("notes"), list):
            entry = {"topic": topic, "notes": []}
            data[key] = entry
        entry["notes"].append({"text": text, "added": datetime.now().isoformat(timespec="seconds")})
        self._save(data)
        return len(entry["notes"])

    def get(self, topic: str) -> List[Dict]:
        entry = self._load().get(self._key(topic))
        if not isinstance(entry, dict) or not isinstance(entry.get("notes"), list):
            return []
        return [n for n in entry["notes"] if isinstance(n, dict) and "text" in n]

    def text(self, topic: str) -> str:
        return "\n\n".join(n["text"] for n in self.get(topic))

    def topics(self) -> List[Dict]:
        """[{topic, count, last}] with the most recently noted first."""
        out = []
        for key, e in self._load().items():
            if not isinstance(e, dict) or not isinstance(e.get("notes"), list):
                continue
            notes = [n for n in e["notes"] if isinstance(n, dict) and "text" in n]
            if notes:
                out.append({"topic": e.get("topic", key), "count": len(notes),
                            "last": max((n.get("added", "") for n in notes), default="")})
        return sorted(out, key=lambda t: t["last"], reverse=True)

    def delete(self, topic: str, index: Optional[int] = None) -> bool:
        """Delete note number `index` (1-based), or all of the topic's notes."""
        data = self._load()
        key = self._key(topic)
        entry = data.get(key)
        notes = entry.get("notes", []) if isinstance(entry, dict) and isinstance(entry.get("notes"), list) else []
        if not notes:
            return False
        if index is None:
            del data[key]
        elif 1 <= index <= len(notes):
            notes.pop(index - 1)
            if not notes:
                del data[key]
        else:
            return False
        self._save(data)
        return True

    def to_markdown(self, topic: Optional[str] = None) -> str:
        wanted = [t for t in self.topics() if topic is None or self._key(t["topic"]) == self._key(topic)]
        parts = []
        for t in sorted(wanted, key=lambda t: t["topic"].lower()):
            parts.append(f"## {t['topic']}\n")
            parts += [n["text"] + "\n" for n in self.get(t["topic"])]
        return "\n".join(parts)
