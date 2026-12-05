import subprocess


def run(args: list[str], timeout: float) -> str:
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def first_name() -> str:
    name = run(["git", "config", "--global", "user.name"], 5).split()
    return name[0] if name else ""


def subjects() -> str:
    return run(["paul", "subjects"], 5)


# Called on every sentence: a slow paul must not delay the answer.
def memo(text: str, session: str) -> str:
    return run(["paul", "memo", "--prompt", text, "--session", session], 2)
