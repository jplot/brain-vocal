import os

from brain_vocal import audio


def fake_compiler(tmp_path):
    calls = tmp_path / "calls"
    c = tmp_path / "swiftc"
    c.write_text(f'#!/bin/sh\necho x >> {calls}\nfor a; do last="$a"; done\ntouch "$last"\n')
    c.chmod(0o755)
    return str(c), calls


def test_audio_is_built_when_missing_or_older_than_its_source(tmp_path):
    compiler, calls = fake_compiler(tmp_path)
    src, out = tmp_path / "audio.swift", tmp_path / "data/audio"
    src.write_text("// source")
    audio.build(src, out, compiler)
    audio.build(src, out, compiler)
    assert calls.read_text().count("x") == 1
    os.utime(src, (out.stat().st_mtime + 10, out.stat().st_mtime + 10))
    audio.build(src, out, compiler)
    assert calls.read_text().count("x") == 2
