import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    voice: str = "estelle"
    vocabulary: list[str] = field(default_factory=list)
    test_commands: list[str] = field(default_factory=list)
    reserved: list[str] = field(default_factory=list)
    data: Path = Path()


def data_dir() -> Path:
    d = Path.home() / ".local/share/brain-vocal"
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    return d


def load(path: Path | None = None, data: Path | None = None) -> Config:
    data = data or data_dir()
    path = path or data / "config.toml"
    raw = tomllib.loads(path.read_text()) if path.exists() else {}
    c = Config(data=data, **{k: raw[k] for k in ("vocabulary", "test_commands", "reserved") if k in raw})
    if "voice" in raw:
        c.voice = os.path.expanduser(raw["voice"])
    return c
