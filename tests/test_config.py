import stat

from brain_vocal import config


def test_defaults_without_file(tmp_path):
    c = config.load(tmp_path / "config.toml", data=tmp_path)
    assert c.voice is None and c.language is None
    assert c.vocabulary == []


def test_reads_toml(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    path = tmp_path / "config.toml"
    path.write_text('voice = "~/voix.safetensors"\nvocabulary = ["verger"]\nlanguage = "en"\n')
    c = config.load(path, data=tmp_path)
    assert c.voice == str(tmp_path / "voix.safetensors")
    assert c.vocabulary == ["verger"]
    assert c.language == "en"


def test_data_dir_is_private(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    d = config.data_dir()
    assert d == tmp_path / ".local/share/brain-vocal"
    assert stat.S_IMODE(d.stat().st_mode) == 0o700
