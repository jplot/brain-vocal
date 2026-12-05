import pytest

from brain_vocal import paul


@pytest.fixture
def bin_dir(tmp_path, monkeypatch):
    d = tmp_path / "bin"
    d.mkdir()
    monkeypatch.setenv("PATH", str(d))
    return d


def tool(bin_dir, name, body):
    p = bin_dir / name
    p.write_text("#!/bin/sh\n" + body + "\n")
    p.chmod(0o755)


def test_first_name(bin_dir):
    tool(bin_dir, "git", 'echo "Camille Martin"')
    assert paul.first_name() == "Camille"


def test_first_name_without_git(bin_dir):
    assert paul.first_name() == ""


def test_subjects_and_memo(bin_dir, tmp_path):
    args = tmp_path / "args"
    tool(bin_dir, "paul", f'echo "$@" >> {args}; echo "verger [jardin]"')
    assert paul.subjects() == "verger [jardin]"
    assert paul.memo("les jetons", "s-1", tmp_path) == "verger [jardin]"
    assert args.read_text().splitlines() == ["subjects", "memo --prompt les jetons --session s-1"]


@pytest.mark.parametrize("body", ["exit 1", "/bin/sleep 3; echo tard"])
def test_paul_failing_or_slow_gives_nothing(bin_dir, body, tmp_path):
    tool(bin_dir, "paul", body)
    assert paul.memo("les jetons", "s-1", tmp_path) == ""


def test_paul_missing_gives_nothing(bin_dir, tmp_path):
    assert paul.subjects() == ""
    assert paul.memo("les jetons", "s-1", tmp_path) == ""


def test_locate(bin_dir):
    tool(bin_dir, "paul", 'test "$2" = verger && echo /depots/verger || exit 1')
    assert paul.locate("verger") == "/depots/verger"
    assert paul.locate("jardin") == ""


def test_memo_runs_from_the_given_folder(bin_dir, tmp_path):
    tool(bin_dir, "paul", "pwd")
    assert paul.memo("les jetons", "s-1", tmp_path) == str(tmp_path.resolve())
