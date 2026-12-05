# brain-vocal

A full-duplex voice conversation in French or English, in the terminal. It answers small questions itself and hands the rest to Claude Code agents. Its memory is [paul](https://github.com/jplot/brain).

You can cut the voice off by speaking, without headphones: macOS echo cancellation keeps the voice out of the microphone.

## Requirements

- macOS on Apple Silicon: speech recognition runs on MLX.
- `uv`, `claude`, `paul` (0.1.6 or later), `git`, and the Xcode command line tools (`swiftc`). brain-vocal checks them when it starts, and gives the command that installs what is missing.

## Install

```
uv tool install git+https://github.com/jplot/brain-vocal
```

The first run downloads the speech models (Kyutai `stt-1b-en_fr`, Pocket TTS) and compiles the audio program.

## Use

```
brain-vocal                 talk; Ctrl+C stops
  --headphones              no echo cancellation, keeps listening while the voice speaks
  --no-aec                  no echo cancellation: the microphone is muted while the voice speaks
  --silence 0.8             seconds without a new word before a sentence ending with a period is sent
  --silence-incomplete 2.5  seconds before a sentence without a final period is sent
  --voice estelle           a Pocket TTS voice, or the path of an exported voice
  --language fr             fr or en; by default, the system language (LC_ALL, LC_MESSAGES, LANG), English if it is neither
  --file <wav>              test: reads a 24 kHz WAV instead of the microphone
  --wav <wav>               test: writes the voice to a file
```

For now, agents only read: files, repositories, and past conversations through `paul`.

## Configuration

Optional, in `~/.local/share/brain-vocal/config.toml`:

```toml
voice = "~/.local/share/brain-vocal/my-voice.safetensors"
vocabulary = ["worktree"]          # words the transcription gets wrong
language = "fr"                    # fr or en, instead of the system language
```

Without `voice`, the default voice is `estelle` in French and `alba` in English. A voice exported with the French model has not been tried in English.

## Memory

Each conversation is written to `~/.claude/paul/journals/vocal.jsonl` (or `$PAUL_HOME/journals/`), in paul's journal format v1, and paul indexes it like any other conversation. Before each sentence, the interlocutor receives the memories paul finds close to it.
