import argparse
import itertools
import json
import os
import queue
import subprocess
import threading
import time
import uuid
import wave
from datetime import date
from importlib import resources

import numpy as np

from brain_vocal import agents, audio, config, journal, paul, prompt, stream, turns

STEP = turns.STEP


def parse(argv=None):
    p = argparse.ArgumentParser(prog="brain-vocal", description="Talk with Claude in French; Ctrl+C stops.")
    p.add_argument("--headphones", action="store_true", help="no echo cancellation, keeps listening while the voice speaks")
    p.add_argument("--no-aec", action="store_true", help="no macOS echo cancellation: the microphone is muted while the voice speaks")
    p.add_argument("--silence", type=float, default=0.8, help="seconds without a new word before a sentence ending with a period is sent")
    p.add_argument("--silence-incomplete", type=float, default=2.5,
                   help="seconds before a sentence without a final period is sent: at 2 s, a first try split \"accès à la\" from \"mémoire\"")
    p.add_argument("--voice", help="estelle, or the path of an exported voice (default: config.toml, then estelle)")
    p.add_argument("--file", help="test: reads this 24 kHz WAV instead of the microphone")
    p.add_argument("--wav", help="test: writes the voice to this file")
    return p.parse_args(argv)


def show(text):
    print("\r\033[K" + text, flush=True)


class Conversation:
    def __init__(self, args):
        self.args = args
        self.cfg = config.load()
        self.session = str(uuid.uuid4())
        self.journal = journal.Journal(journal.default_path(), self.session)
        self.aec = not (args.headphones or args.no_aec or args.file)
        self.barge_in = self.aec or args.headphones
        self.speaking = threading.Event()
        self.speech_end = 0.0
        self.sent_at = {}
        self.mailbox = queue.Queue()
        self.waiting = None
        self.turn = {"cancelled": False}
        self.agents_running = 0
        self.lock = threading.Lock()
        self.sentence = turns.Sentence(args.silence, args.silence_incomplete)
        self.ids = itertools.count(1)
        self.ended_at = 0.0
        self.audio = None

    def start_voice(self):
        fifo = self.cfg.data / "playback.fifo"
        if self.aec:
            if not fifo.exists():
                os.mkfifo(fifo, 0o600)
            with resources.as_file(resources.files("brain_vocal") / "audio.swift") as src:
                program = audio.build(src, self.cfg.data / "audio")
            self.audio = subprocess.Popen([str(program), str(fifo)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with resources.as_file(resources.files("brain_vocal") / "voice.py") as script:
            cmd = ["uv", "run", "--quiet", "--script", str(script), "--voice", self.args.voice or self.cfg.voice]
        cmd += (["--wav", self.args.wav] if self.args.wav else []) + (["--fifo", str(fifo)] if self.aec else [])
        self.voice = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        print("Chargement de la voix…", flush=True)
        ready = threading.Event()
        threading.Thread(target=self.voice_events, args=(ready,), daemon=True).start()
        if self.audio:
            threading.Thread(target=self.audio_events, daemon=True).start()
        ready.wait()

    def voice_events(self, ready):
        for line in self.voice.stdout:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e["ev"] == "ready":
                ready.set()
            elif e["ev"] == "first_sound" and e.get("id") in self.sent_at:
                delay = time.monotonic() - self.sent_at.pop(e["id"])
                show(f"   [premier mot entendu {delay:.1f} s après la fin de ta phrase]")
            elif e["ev"] == "empty" and not self.aec:
                self.speech_end = time.monotonic()
                self.speaking.clear()

    def audio_events(self):
        for line in self.audio.stderr:
            if line.strip() == b"empty":
                self.speech_end = time.monotonic()
                self.speaking.clear()

    def say(self, text, ident):
        self.speaking.set()
        self.voice.stdin.write(json.dumps({"text": text, "id": ident}, ensure_ascii=False) + "\n")
        self.voice.stdin.flush()

    def stop_voice(self):
        self.voice.stdin.write(json.dumps({"stop": True}) + "\n")
        self.voice.stdin.flush()
        if self.audio:
            time.sleep(0.05)
            self.audio.stdin.write(b"stop\n")
            self.audio.stdin.flush()

    def start_interlocutor(self):
        system = prompt.system(paul.first_name(), date.today(), paul.subjects(), self.cfg.vocabulary)
        cmd = ["claude", "-p", "--safe-mode", "--model", "haiku", "--tools", "", "--no-session-persistence", "--input-format", "stream-json",
               "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--system-prompt", system]
        self.chat = subprocess.Popen(cmd, cwd=self.cfg.data, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, bufsize=1)
        threading.Thread(target=self.answer, daemon=True).start()

    def answer(self):
        while True:
            kind, text, message = self.mailbox.get()
            # An agent's result waits until the user has finished speaking.
            while kind == "agent" and self.sentence.pending():
                time.sleep(0.2)
            self.turn = turn = {"cancelled": False}
            ident = next(self.ids)
            if kind == "user":
                self.sent_at[ident] = self.ended_at
                message = prompt.user_turn(text, paul.memo(text, self.session, self.cfg.data))
            self.chat.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": message}}) + "\n")
            self.chat.stdin.flush()
            buffer, said = "", 0
            for line in self.chat.stdout:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if o.get("type") == "result":
                    break
                delta = o.get("event", {}).get("delta", {}) if o.get("type") == "stream_event" else {}
                if delta.get("type") != "text_delta":
                    continue
                buffer += delta.get("text", "")
                if stream.action(buffer) in (None, "delegate") or turn["cancelled"]:
                    continue
                spoken = stream.partial_field(buffer, "text")
                if spoken is None:
                    continue
                sentences, said = stream.ready_sentences(spoken, said)
                for s in sentences:
                    self.speak(s, ident)
            final = stream.final(buffer)
            if turn["cancelled"]:
                continue
            if final.get("action") == "delegate" and kind == "user":
                self.speak("Je m'en occupe.", ident)
                self.journal.write("claude", "Je m'en occupe.")
                threading.Thread(target=self.delegate, args=(str(final.get("task") or text), final.get("model"), final.get("subject")),
                                 daemon=True).start()
                continue
            rest = str(final.get("text", ""))[said:].strip()
            if rest:
                self.speak(rest, ident)
            self.journal.write("claude", str(final.get("text", "")))

    def speak(self, text, ident):
        self.waiting = None
        show("Réponse : " + text)
        self.say(text, ident)

    def delegate(self, task, model, subject):
        with self.lock:
            self.agents_running += 1
        show(f"   [agent {model} lancé : {task[:90]}]")
        self.journal.write("tool", f"Agent {model} lancé : {task}")
        t0 = time.monotonic()
        result = agents.run(task, model, agents.folder(subject, self.cfg.data))
        show(f"   [agent {model} terminé en {time.monotonic() - t0:.0f} s]")
        self.journal.write("tool", f"Résultat de l'agent : {result}")
        self.mailbox.put(("agent", result, prompt.agent_turn(task, result)))
        with self.lock:
            self.agents_running -= 1

    def blocks(self, ear_module):
        blocks = queue.Queue()
        if self.args.file:
            def replay():
                with wave.open(self.args.file, "rb") as w:
                    data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
                for i in range(0, len(data) - ear_module.BLOCK, ear_module.BLOCK):
                    blocks.put(data[i:i + ear_module.BLOCK][:, None])
                    time.sleep(STEP)
                for _ in range(int(4 / STEP)):
                    blocks.put(ear_module.SILENCE)
                    time.sleep(STEP)
                blocks.put(None)
            threading.Thread(target=replay, daemon=True).start()
        elif self.audio:
            def read():
                while len(d := self.audio.stdout.read(ear_module.BLOCK * 4)) == ear_module.BLOCK * 4:
                    blocks.put(np.frombuffer(d, dtype=np.float32).copy()[:, None])
                blocks.put(None)
            threading.Thread(target=read, daemon=True).start()
        else:
            import sounddevice as sd

            self.mic = sd.InputStream(channels=1, dtype="float32", samplerate=24000, blocksize=ear_module.BLOCK,
                                      callback=lambda d, _f, _t, _s: blocks.put(d.copy()))
            self.mic.start()
        return blocks

    def listen(self):
        print("Chargement de l'oreille…", flush=True)
        from brain_vocal import ear as ear_module

        ear = ear_module.Ear()
        blocks = self.blocks(ear_module)
        print("\nJe t'écoute." + (" Tu peux me couper la parole." if self.barge_in else " Je ne t'entends pas pendant que je parle.")
              + " Ctrl+C pour arrêter.\n", flush=True)
        while (block := blocks.get()) is not None:
            if not self.barge_in and (self.speaking.is_set() or time.monotonic() - self.speech_end < 0.3):
                block = ear_module.SILENCE
            piece, vad = ear.step(block)
            if piece:
                if not self.sentence.pending() and self.waiting:
                    self.sentence.resume(self.waiting)
                    self.waiting = None
                    self.turn["cancelled"] = True
                    show("   [tu continues ta phrase]")
                if self.barge_in and self.speaking.is_set():
                    self.stop_voice()
                    self.turn["cancelled"] = True
                    self.speaking.clear()
                    show("   [tu m'as coupé]")
            print("\r\033[KToi : " + (self.sentence.pending() + (piece or ""))[-110:], end="", flush=True)
            if (text := self.sentence.step(piece, vad)) is not None:
                show("Toi : " + text)
                self.journal.write("user", text)
                self.ended_at = time.monotonic() - self.sentence.last_silence
                self.waiting = text
                self.mailbox.put(("user", text, text))

    def close(self):
        if getattr(self, "mic", None):
            self.mic.stop()
        if self.args.file:
            time.sleep(5)
            while self.agents_running or not self.mailbox.empty() or self.speaking.is_set():
                time.sleep(0.2)
            # The last answer is still being written when the mailbox empties.
            time.sleep(8)
            while self.speaking.is_set():
                time.sleep(0.2)
        self.voice.stdin.close()
        self.voice.wait(timeout=20)
        if self.audio:
            self.audio.stdin.close()
            self.audio.wait(timeout=5)
        self.chat.terminate()
        print("\nAu revoir.")


def main(argv=None):
    c = Conversation(parse(argv))
    c.start_voice()
    c.start_interlocutor()
    try:
        c.listen()
    except KeyboardInterrupt:
        pass
    finally:
        c.close()
