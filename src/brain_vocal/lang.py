import json
from collections.abc import Mapping


# Claude Code's own "language" setting outranks any instruction to answer in another language.
def settings(language: str) -> str:
    return json.dumps({"language": TEXT[language]["claude"]})


# Speech recognition (Kyutai stt-1b-en_fr) only understands French and English.
def resolve(option: str | None, configured: str | None, env: Mapping[str, str]) -> str:
    for value in (option, configured, env.get("LC_ALL"), env.get("LC_MESSAGES"), env.get("LANG")):
        if value:
            return "fr" if value.lower().startswith("fr") else "en"
    return "en"


TEXT = {
    "fr": {
        "model": "french",
        "claude": "French",
        "voice": "estelle",
        "title": "Conversation vocale",
        "loading_voice": "Chargement de la voix…",
        "voice_failed": "La voix n'a pas démarré : vérifie la voix de config.toml, l'accès au micro et le réseau au premier lancement.",
        "first_word": "   [premier mot entendu {delay:.1f} s après la fin de ta phrase]",
        "on_it": "Je m'en occupe.",
        "answer": "Réponse : ",
        "gone": "   [l'interlocuteur s'est arrêté]",
        "agent_started": "   [agent {model} lancé, session {session} : {task}]",
        "agent_started_journal": "Agent {model} lancé (session {session}) : {task}",
        "agent_failed": "L'agent a échoué : {error}",
        "agent_done": "   [agent {model} terminé en {seconds:.0f} s, session {session}]",
        "agent_result_journal": "Résultat de l'agent (session {session}) : {result}",
        "loading_ear": "Chargement de l'oreille…",
        "listening": "Je t'écoute.",
        "barge_in": " Tu peux me couper la parole.",
        "no_barge_in": " Je ne t'entends pas pendant que je parle.",
        "ctrl_c": " Ctrl+C pour arrêter.",
        "cut": "   [tu m'as coupé]",
        "you": "Toi : ",
        "bye": "Au revoir.",
        "missing": "brain-vocal a besoin de ce qui suit ; installe-le, puis relance :",
        "item": "  {tools} : {command}",
        "paul_note": "La commande paul apparaît dans ~/.local/bin au lancement suivant de Claude Code.",
    },
    "en": {
        "model": "english",
        "claude": "English",
        "voice": "alba",
        "title": "Voice conversation",
        "loading_voice": "Loading the voice…",
        "voice_failed": "The voice did not start: check the voice in config.toml, microphone access, and the network on the first run.",
        "first_word": "   [first word heard {delay:.1f} s after the end of your sentence]",
        "on_it": "On it.",
        "answer": "Answer: ",
        "gone": "   [the interlocutor stopped]",
        "agent_started": "   [agent {model} started, session {session}: {task}]",
        "agent_started_journal": "Agent {model} started (session {session}): {task}",
        "agent_failed": "The agent failed: {error}",
        "agent_done": "   [agent {model} done in {seconds:.0f} s, session {session}]",
        "agent_result_journal": "Agent result (session {session}): {result}",
        "loading_ear": "Loading speech recognition…",
        "listening": "Listening.",
        "barge_in": " You can interrupt me.",
        "no_barge_in": " I can't hear you while I speak.",
        "ctrl_c": " Ctrl+C to stop.",
        "cut": "   [you interrupted me]",
        "you": "You: ",
        "bye": "Goodbye.",
        "missing": "brain-vocal needs the following; install it, then start again:",
        "item": "  {tools}: {command}",
        "paul_note": "The paul command appears in ~/.local/bin at the next Claude Code session.",
    },
}
