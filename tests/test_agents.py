import stat
import subprocess

from brain_vocal import agents


def test_folder_of_a_known_repository(monkeypatch, tmp_path):
    monkeypatch.setattr(agents.paul, "locate", lambda s: "/depots/verger" if s == "verger" else "")
    assert str(agents.folder("verger", tmp_path)) == "/depots/verger"


def test_folder_without_repository_is_a_private_work_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(agents.paul, "locate", lambda s: "")
    for subject in ("jardin", None):
        work = agents.folder(subject, tmp_path)
        assert work.parent == tmp_path / "work"
        assert stat.S_IMODE(work.stat().st_mode) == 0o700


def test_agent_instructions_follow_the_language(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(agents.subprocess, "run", lambda cmd, **kw: seen.append(cmd) or subprocess.CompletedProcess(cmd, 0, "", ""))
    assert agents.run("read the README", "haiku", tmp_path, "s-1", "en") == "The agent returned nothing."
    assert "in English" in seen[0][seen[0].index("--append-system-prompt") + 1]
    assert seen[0][seen[0].index("--settings") + 1] == '{"language": "English"}'
