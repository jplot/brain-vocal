import stat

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
