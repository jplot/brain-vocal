import json
import re

from brain_vocal.journal import Journal


def lines(path):
    return [json.loads(l) for l in path.read_text().splitlines()]


def test_journal_lines(tmp_path):
    path = tmp_path / "journals/vocal.jsonl"
    j = Journal(path, "s-1", "Conversation vocale")
    j.write("user", "bonjour")
    j.write("claude", "salut")
    got = lines(path)
    assert [(l["v"], l["session"], l["role"], l["text"], l["title"]) for l in got] == [
        (1, "s-1", "user", "bonjour", "Conversation vocale"),
        (1, "s-1", "claude", "salut", "Conversation vocale"),
    ]
    assert len({l["id"] for l in got}) == 2
    assert all(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", l["ts"]) for l in got)


def test_journal_appends(tmp_path):
    path = tmp_path / "vocal.jsonl"
    Journal(path, "s-1", "t").write("user", "un")
    Journal(path, "s-2", "t").write("user", "deux")
    assert [l["text"] for l in lines(path)] == ["un", "deux"]
    assert len({l["id"] for l in lines(path)}) == 2
