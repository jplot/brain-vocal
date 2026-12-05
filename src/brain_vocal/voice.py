# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = ["pocket-tts", "sounddevice", "numpy"]
# ///
# Runs in its own uv environment: every moshi_mlx pins sentencepiece 0.2 and pocket-tts needs 0.2.1 or later.
import argparse
import json
import queue
import sys
import threading
import time
import wave

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("--wav", help="writes to this file instead of playing")
parser.add_argument("--voice", default="estelle")
parser.add_argument("--language", default="french")
parser.add_argument("--fifo", help="sends the sound to the audio program instead of playing it")
args = parser.parse_args()


def event(name, **data):
    print(json.dumps({"ev": name, **data}), flush=True)


from pocket_tts import TTSModel

model = TTSModel.load_model(language=args.language)
state = model.get_state_for_audio_prompt(args.voice)
rate = model.sample_rate

if args.wav:
    out = wave.open(args.wav, "wb")
    out.setnchannels(1)
    out.setsampwidth(2)
    out.setframerate(rate)

    def play(chunk):
        out.writeframes((np.clip(chunk, -1, 1) * 32767).astype(np.int16).tobytes())
elif args.fifo:
    pipe = open(args.fifo, "wb", buffering=0)

    def play(chunk):
        pipe.write(chunk.astype(np.float32).tobytes())
else:
    import sounddevice as sd

    stream = sd.OutputStream(samplerate=rate, channels=1, dtype="float32")
    stream.start()

    def play(chunk):
        stream.write(chunk)

work = queue.Queue()
halt = threading.Event()


def read_commands():
    for line in sys.stdin:
        c = json.loads(line)
        if c.get("stop"):
            halt.set()
            while not work.empty():
                work.get_nowait()
                work.task_done()
        else:
            work.put(c)
    work.put(None)


threading.Thread(target=read_commands, daemon=True).start()
event("ready", rate=rate)

while True:
    c = work.get()
    if c is None:
        break
    halt.clear()
    t0 = time.monotonic()
    first = True
    for chunk in model.generate_audio_stream(state, c["text"], stop=halt):
        if halt.is_set():
            break
        if first:
            event("first_sound", id=c.get("id"), after=round(time.monotonic() - t0, 3))
            first = False
        play(chunk.squeeze().numpy().astype(np.float32))
    work.task_done()
    if work.empty():
        event("empty")

if args.wav:
    out.close()
