import subprocess
import uuid
from pathlib import Path

from brain_vocal import paul

READ = ["Read", "Grep", "Glob", "Bash(paul search *)", "Bash(paul souvenirs *)", "Bash(paul session *)", "Bash(paul day *)",
        "Bash(paul subjects *)", "Bash(git log *)", "Bash(git status *)", "Bash(git diff *)", "Bash(git show *)", "Bash(gh pr view *)"]
INSTRUCTIONS = ("Tu réponds à un interlocuteur vocal. Lecture seule. Pour retrouver une ancienne conversation : "
                "`paul search <mots>`, `paul day <AAAA-MM-JJ>`, `paul session <id>`, `paul souvenirs <mots>`. "
                "Sois bref : cinq phrases au plus, en français, avec la date et le sujet de ce que tu retrouves.")


def folder(subject: str | None, data: Path) -> Path:
    if subject and (found := paul.locate(subject)):
        return Path(found)
    work = data / "work" / uuid.uuid4().hex
    work.mkdir(mode=0o700, parents=True)
    return work


# --safe-mode leaves out the user's settings, so no allow rule of theirs can widen a read-only agent.
def run(task: str, model: str, cwd: Path, session: str) -> str:
    model = model if model in ("haiku", "sonnet", "opus") else "sonnet"
    cmd = ["claude", "-p", task, "--session-id", session, "--safe-mode", "--model", model, "--permission-mode", "dontAsk",
           "--tools", "Read,Grep,Glob,Bash", "--allowedTools", *READ, "--append-system-prompt", INSTRUCTIONS]
    try:
        done = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return "L'agent n'a pas fini en dix minutes."
    return done.stdout.strip() or "L'agent n'a rien renvoyé."
