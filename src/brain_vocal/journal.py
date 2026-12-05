import itertools
import json
import os
from datetime import UTC, datetime
from pathlib import Path

TITLE = "Conversation vocale"


def default_path() -> Path:
    return Path(os.environ.get("PAUL_HOME", Path.home() / ".claude/paul")) / "journals/vocal.jsonl"


class Journal:
    # paul never re-indexes a forgotten session, so lines are only ever appended.
    def __init__(self, path: Path, session: str):
        self.path, self.session = path, session
        self.ids = itertools.count(1)
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, role: str, text: str) -> None:
        ts = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        line = {"v": 1, "id": f"{self.session}:{next(self.ids)}", "session": self.session, "ts": ts,
                "role": role, "text": text, "title": TITLE}
        with self.path.open("a") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
