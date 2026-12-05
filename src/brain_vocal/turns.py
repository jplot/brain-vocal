STEP = 0.08


class Sentence:
    def __init__(self, silence: float, incomplete: float):
        self.silence, self.incomplete = silence, incomplete
        self.text, self.quiet = "", 0
        self.last_silence = 0.0

    def pending(self) -> str:
        return self.text.strip()

    # A pause of 0.8 s split "full du" from "Plex ?" on the first try: the sentence goes on.
    def resume(self, text: str) -> None:
        self.text, self.quiet = text, 0

    def step(self, piece: str | None, vad: float) -> str | None:
        if piece:
            self.text += piece
            self.quiet = 0
            return None
        self.quiet += 1
        text, quiet = self.text.strip(), self.quiet * STEP
        if not text:
            return None
        finished = text[-1] in ".?!…"
        if finished and (quiet >= self.silence and vad > 0.5 or quiet >= 2 * self.silence) or quiet >= self.incomplete:
            self.text, self.quiet = "", 0
            self.last_silence = quiet
            return text
        return None
