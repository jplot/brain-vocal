import subprocess
from pathlib import Path


def build(src: Path, out: Path, compiler: str = "swiftc") -> Path:
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    subprocess.run([compiler, "-swift-version", "5", "-O", str(src), "-o", str(out)], check=True)
    return out
