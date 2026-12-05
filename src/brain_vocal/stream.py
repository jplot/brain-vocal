import json
import re


def partial_field(buffer: str, name: str) -> str | None:
    m = re.search(rf'"{name}"\s*:\s*"', buffer)
    if not m:
        return None
    raw, i = [], m.end()
    while i < len(buffer):
        if buffer[i] == "\\":
            if i + 1 >= len(buffer) or (buffer[i + 1] == "u" and i + 5 >= len(buffer)):
                break
            n = 6 if buffer[i + 1] == "u" else 2
            raw.append(buffer[i:i + n])
            i += n
        elif buffer[i] == '"':
            break
        else:
            raw.append(buffer[i])
            i += 1
    try:
        return json.loads('"' + "".join(raw).replace("\n", " ") + '"')
    except ValueError:
        return None


def action(buffer: str) -> str | None:
    m = re.search(r'"action"\s*:\s*"(\w+)"', buffer)
    return m.group(1) if m else None


def ready_sentences(text: str, said: int) -> tuple[list[str], int]:
    out = []
    while True:
        f = re.search(r"[.!?…]+(\s|$)", text[said:])
        # The voice starts sooner when a long first sentence can be cut at a comma.
        if said == 0 and not f:
            f = re.search(r".{25,}?[,:;]\s", text)
        # "3." at the very end may still be "3.5".
        if not f or (f.end() == len(text[said:]) and f.re.groups and f.group(1) == ""):
            return out, said
        sentence = text[said:said + f.end()].strip()
        said += f.end()
        if sentence:
            out.append(sentence)


def final(buffer: str) -> dict:
    try:
        found = json.loads(buffer.strip().removeprefix("```json").removesuffix("```").strip())
    except ValueError:
        found = None
    return found if isinstance(found, dict) else {"action": "reply", "text": buffer.strip()}
