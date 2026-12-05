import json
import os
import queue
import subprocess
import threading
import time

import pytest

from brain_vocal import agents, main, paul, stream


class FakeVoice:
    def __init__(self):
        self.lines = []
        self.stdin = self

    def write(self, line):
        self.lines.append(json.loads(line))

    def flush(self):
        pass

    def close(self):
        pass

    def wait(self, timeout=None):
        return 0

    def said(self):
        return [l["text"] for l in self.lines if "text" in l]


class FakeChat:
    """Answers each message with {"action": "reply", "text": "Écho <n>."} after `delay` seconds."""

    def __init__(self, delay=0.0, dies=False):
        self.delay, self.dies = delay, dies
        self.sent = []
        self.out = queue.Queue()
        self.stdin = self
        self.stdout = self.lines()

    def write(self, line):
        self.sent.append(json.loads(line)["message"]["content"])
        if self.dies:
            self.out.put(None)
            return
        text = json.dumps({"action": "reply", "text": f"Écho {len(self.sent)}."}, ensure_ascii=False)
        threading.Timer(self.delay, self.answer, args=(text,)).start()

    def answer(self, text):
        self.out.put(json.dumps({"type": "stream_event", "event": {"delta": {"type": "text_delta", "text": text}}}))
        self.out.put(json.dumps({"type": "result"}))

    def flush(self):
        pass

    def terminate(self):
        self.out.put(None)

    def lines(self):
        while (line := self.out.get()) is not None:
            yield line


def until(condition, timeout=5):
    end = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.02)


@pytest.fixture
def conv(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PAUL_HOME", str(tmp_path / "paul"))
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LC_MESSAGES", raising=False)
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    monkeypatch.setattr(paul, "memo", lambda *a: "")
    monkeypatch.setattr(agents, "folder", lambda subject, data: tmp_path)

    def make(chat, *argv):
        c = main.Conversation(main.parse(list(argv)))
        c.voice, c.chat = FakeVoice(), chat
        threading.Thread(target=c.answer, daemon=True).start()
        return c

    return make


def journal(tmp_path):
    return [json.loads(l) for l in (tmp_path / "paul/journals/vocal.jsonl").read_text().splitlines()]


def test_resume_cancels_the_resumed_sentence_not_the_turn_in_progress(conv, monkeypatch, tmp_path):
    monkeypatch.setattr(agents, "run", lambda *a, **k: "le verger est taillé")
    chat = FakeChat(delay=0.4)
    c = conv(chat)
    c.delegate("cherche le verger", "haiku", None)
    until(lambda: len(chat.sent) == 1)
    c.on_sentence("full du")
    c.on_piece(" Plex ?")
    c.on_sentence("full du Plex ?")
    until(lambda: len(c.voice.said()) == 2)
    time.sleep(0.6)
    assert chat.sent[1:] == ["full du Plex ?"]
    assert c.voice.said() == ["Écho 1.", "Écho 2."]
    assert [l["text"] for l in journal(tmp_path) if l["role"] == "claude"] == ["Écho 1.", "Écho 2."]


def test_nothing_is_said_for_a_cut_off_turn(conv):
    c = conv(FakeChat(), "--headphones")
    turn = c.post("user", "bonjour", "bonjour")
    c.turn = turn
    c.speaking.set()
    c.on_piece(" non")
    c.speak("Encore une phrase.", 1, turn)
    assert c.voice.lines == [{"stop": True}]


def test_waiting_for_the_voice_stops_when_a_process_dies():
    ready = threading.Event()
    dead = subprocess.Popen(["sh", "-c", "exit 1"])
    begin = time.monotonic()
    assert main.wait_ready(ready, [dead]) is False
    assert time.monotonic() - begin < 3
    ready.set()
    assert main.wait_ready(ready, [subprocess.Popen(["sleep", "5"])]) is True


def test_the_conversation_stops_when_the_interlocutor_dies(conv):
    c = conv(FakeChat(dies=True))
    c.on_sentence("bonjour")
    until(c.stopped.is_set)


def test_an_answer_that_is_not_an_object_is_spoken_text():
    assert stream.final('"juste une chaîne"') == {"action": "reply", "text": '"juste une chaîne"'}


def test_a_failing_agent_is_counted_out_and_reported(conv, monkeypatch, tmp_path):
    def broken(*a, **k):
        raise OSError("claude introuvable")

    monkeypatch.setattr(agents, "run", broken)
    chat = FakeChat()
    c = conv(chat)
    c.delegate("cherche le verger", "haiku", None)
    assert c.agents_running == 0
    until(lambda: len(chat.sent) == 1)
    assert "L'agent a échoué" in chat.sent[0]


def test_agent_session_is_named_shown_and_journaled(conv, monkeypatch, tmp_path):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0, "fait", "")

    monkeypatch.setattr(agents.subprocess, "run", fake_run)
    chat = FakeChat()
    c = conv(chat)
    c.delegate("cherche le verger", "haiku", None)
    session = seen["cmd"][seen["cmd"].index("--session-id") + 1]
    tool = [l["text"] for l in journal(tmp_path) if l["role"] == "tool"]
    assert len(tool) == 2 and all(session in t for t in tool)


def test_ctrl_c_from_the_terminal_reaches_neither_the_voice_nor_the_audio(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(main.audio, "build", lambda src, out: out)
    started, real = [], subprocess.Popen

    def popen(cmd, **kw):
        started.append(real(["sh", "-c", 'echo \'{"ev": "ready"}\'; cat >/dev/null'], **kw))
        return started[-1]

    monkeypatch.setattr(main.subprocess, "Popen", popen)
    c = main.Conversation(main.parse([]))
    c.start_voice()
    try:
        assert len(started) == 2
        assert all(os.getpgid(p.pid) != os.getpgrp() for p in started)
    finally:
        for p in started:
            p.kill()


def test_closing_while_the_voice_speaks_stops_it(conv):
    c = conv(FakeChat(), "--headphones")
    c.speaking.set()
    c.close()
    assert c.voice.lines == [{"stop": True}]


def test_a_conversation_in_english(conv, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(agents, "run", lambda *a, **k: "the orchard is pruned")

    class Delegating(FakeChat):
        def write(self, line):
            self.sent.append(json.loads(line)["message"]["content"])
            text = '{"action": "delegate", "model": "haiku", "subject": null, "task": "check the orchard"}' if len(self.sent) == 1 else '{"action": "reply", "text": "Done."}'
            threading.Timer(0, self.answer, args=(text,)).start()

    chat = Delegating()
    c = conv(chat, "--language", "en")
    c.on_sentence("check the orchard")
    until(lambda: len(chat.sent) == 2)
    assert chat.sent[1].startswith("Agent result")
    until(lambda: "Done." in c.voice.said())
    assert c.voice.said()[0] == "On it."
    assert {l["title"] for l in journal(tmp_path)} == {"Voice conversation"}
    shown = capsys.readouterr().out
    assert "You: check the orchard" in shown and "Toi" not in shown


def test_the_voice_follows_the_language(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    monkeypatch.delenv("LC_ALL", raising=False)
    monkeypatch.delenv("LC_MESSAGES", raising=False)
    started, real = [], subprocess.Popen

    def popen(cmd, **kw):
        started.append(cmd)
        return real(["sh", "-c", 'echo \'{"ev": "ready"}\'; cat >/dev/null'], **kw)

    monkeypatch.setattr(main.subprocess, "Popen", popen)
    c = main.Conversation(main.parse(["--headphones"]))
    c.start_voice()
    c.voice.kill()
    cmd = started[0]
    assert cmd[cmd.index("--language") + 1] == "english"
    assert cmd[cmd.index("--voice") + 1] == "alba"


def test_claude_is_told_the_language(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(paul, "first_name", lambda: "")
    monkeypatch.setattr(paul, "subjects", lambda: "")
    started, real = [], subprocess.Popen

    def popen(cmd, **kw):
        started.append(cmd)
        return real(["cat"], **kw)

    monkeypatch.setattr(main.subprocess, "Popen", popen)
    c = main.Conversation(main.parse(["--language", "en"]))
    c.start_interlocutor()
    c.chat.kill()
    assert json.loads(started[0][started[0].index("--settings") + 1]) == {"language": "English"}
