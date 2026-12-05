import pytest

from brain_vocal import checks, main

XCODE = "xcode-select --install"


@pytest.fixture
def bin_dir(tmp_path, monkeypatch):
    d = tmp_path / "bin"
    d.mkdir()
    monkeypatch.setenv("PATH", str(d))
    return d


def tool(bin_dir, name, body="true"):
    p = bin_dir / name
    p.write_text("#!/bin/sh\n" + body + "\n")
    p.chmod(0o755)


def all_tools(bin_dir, paul="echo paul 0.1.6"):
    for name in ("uv", "claude", "git", "swiftc"):
        tool(bin_dir, name)
    tool(bin_dir, "paul", paul)


def test_nothing_missing(bin_dir):
    all_tools(bin_dir)
    assert checks.missing(aec=True) == []


def test_missing_tools_come_with_their_install_command(bin_dir):
    assert checks.missing(aec=True) == [
        ("uv", "curl -LsSf https://astral.sh/uv/install.sh | sh"),
        ("claude", "curl -fsSL https://claude.ai/install.sh | bash"),
        ("paul", "claude plugin marketplace add jplot/brain && claude plugin install paul@jplot"),
        ("git, swiftc", XCODE),
    ]


def test_swiftc_is_needed_only_for_echo_cancellation(bin_dir):
    all_tools(bin_dir)
    (bin_dir / "swiftc").unlink()
    assert checks.missing(aec=False) == []
    assert checks.missing(aec=True) == [("swiftc", XCODE)]


def test_paul_too_old(bin_dir):
    all_tools(bin_dir, paul="echo paul 0.1.4")
    assert checks.missing(aec=True) == [("paul 0.1.6", "claude plugin update paul@jplot")]


def test_an_unreadable_paul_version_does_not_block(bin_dir):
    all_tools(bin_dir, paul="echo paul dev")
    assert checks.missing(aec=True) == []


def test_brain_vocal_says_what_is_missing_and_stops(bin_dir, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    all_tools(bin_dir)
    (bin_dir / "paul").unlink()
    with pytest.raises(SystemExit) as stop:
        main.main(["--language", "en"])
    assert stop.value.code == 1
    out = capsys.readouterr().out
    assert "brain-vocal needs" in out
    assert "  paul: claude plugin marketplace add jplot/brain && claude plugin install paul@jplot" in out
    assert "next Claude Code session" in out


def test_french_typography(bin_dir, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    with pytest.raises(SystemExit):
        main.main(["--language", "fr"])
    assert "  uv : curl" in capsys.readouterr().out
