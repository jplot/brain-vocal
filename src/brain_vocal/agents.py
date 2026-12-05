import subprocess
import uuid
from pathlib import Path

from brain_vocal import lang, paul

READ = ["Read", "Grep", "Glob", "Bash(paul search *)", "Bash(paul souvenirs *)", "Bash(paul session *)", "Bash(paul day *)",
        "Bash(paul subjects *)", "Bash(git log *)", "Bash(git status *)", "Bash(git diff *)", "Bash(git show *)", "Bash(gh pr view *)"]
INSTRUCTIONS = {
    "fr": ("Tu réponds à un interlocuteur vocal. Lecture seule. Pour retrouver une ancienne conversation : "
           "`paul search <mots>`, `paul day <AAAA-MM-JJ>`, `paul session <id>`, `paul souvenirs <mots>`. "
           "Sois bref : cinq phrases au plus, en français, avec la date et le sujet de ce que tu retrouves.",
           "L'agent n'a pas fini en dix minutes.", "L'agent n'a rien renvoyé."),
    "en": ("You answer a voice interlocutor. Read only. To find a past conversation: "
           "`paul search <words>`, `paul day <YYYY-MM-DD>`, `paul session <id>`, `paul souvenirs <words>`. "
           "Be brief: five sentences at most, in English, with the date and the subject of what you find.",
           "The agent did not finish within ten minutes.", "The agent returned nothing."),
}


def folder(subject: str | None, data: Path) -> Path:
    if subject and (found := paul.locate(subject)):
        return Path(found)
    work = data / "work" / uuid.uuid4().hex
    work.mkdir(mode=0o700, parents=True)
    return work


# --safe-mode leaves out the user's settings, so no allow rule of theirs can widen a read-only agent.
def run(task: str, model: str, cwd: Path, session: str, language: str) -> str:
    instructions, too_long, nothing = INSTRUCTIONS[language]
    model = model if model in ("haiku", "sonnet", "opus") else "sonnet"
    cmd = ["claude", "-p", task, "--session-id", session, "--safe-mode", "--model", model, "--permission-mode", "dontAsk",
           "--tools", "Read,Grep,Glob,Bash", "--allowedTools", *READ, "--append-system-prompt", instructions, "--settings", lang.settings(language)]
    try:
        done = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return too_long
    return done.stdout.strip() or nothing
