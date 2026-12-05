from brain_vocal.turns import Sentence


def block_of_end(pieces, vad, blocks=60):
    s = Sentence(silence=0.8, incomplete=2.5)
    for p in pieces:
        assert s.step(p, vad) is None
    for n in range(1, blocks):
        if (got := s.step(None, vad)) is not None:
            return n, got


def test_finished_sentence_with_voice_activity_ends_after_the_silence():
    assert block_of_end([" Bonjour", "."], vad=0.9) == (10, "Bonjour.")


def test_finished_sentence_without_voice_activity_waits_twice_as_long():
    assert block_of_end([" Bonjour", "."], vad=0.1) == (20, "Bonjour.")


def test_unfinished_sentence_waits_for_the_long_silence():
    assert block_of_end([" accès", " à", " la"], vad=0.9) == (32, "accès à la")


def test_a_new_word_pushes_the_end_back():
    s = Sentence(silence=0.8, incomplete=2.5)
    s.step(" Bonjour.", 0.9)
    for _ in range(8):
        assert s.step(None, 0.9) is None
    assert s.step(" Ça", 0.9) is None
    for _ in range(31):
        assert s.step(None, 0.9) is None
    assert s.step(None, 0.9) == "Bonjour. Ça"


def test_nothing_said_ends_nothing():
    s = Sentence(silence=0.8, incomplete=2.5)
    assert all(s.step(None, 0.9) is None for _ in range(100))


def test_pending_text_is_what_was_heard_so_far():
    s = Sentence(silence=0.8, incomplete=2.5)
    s.step(" full", 0.9)
    s.step(" du", 0.9)
    assert s.pending() == "full du"


def test_resume_continues_the_sentence_already_sent():
    s = Sentence(silence=0.8, incomplete=2.5)
    s.resume("full du")
    s.step(" Plex", 0.9)
    s.step(" ?", 0.9)
    assert [s.step(None, 0.9) for _ in range(10)][-1] == "full du Plex ?"


def test_last_silence_dates_the_end_of_speech():
    s = Sentence(silence=0.8, incomplete=2.5)
    s.step(" Bonjour.", 0.9)
    while s.step(None, 0.9) is None:
        pass
    assert round(s.last_silence, 2) == 0.8
