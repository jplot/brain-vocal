import subprocess
from pathlib import Path


def run(args: list[str], timeout: float, cwd: Path | None = None) -> str:
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def first_name() -> str:
    name = run(["git", "config", "--global", "user.name"], 5).split()
    return name[0] if name else ""


def subjects() -> str:
    return run(["paul", "subjects"], 5)


# Called on every sentence: a slow paul must not delay the answer. paul takes the reach of the folder it runs
# in, and a vocal conversation belongs to no repository: cwd is the data folder.
def memo(text: str, session: str, cwd: Path) -> str:
    return run(["paul", "memo", "--prompt", text, "--session", session], 2, cwd)


def locate(subject: str) -> str:
    return run(["paul", "locate", subject], 5)
