from brain_vocal import stream


def test_partial_field_waits_for_whole_characters():
    assert stream.partial_field('{"action":"reply","text":"Bon', "text") == "Bon"
    assert stream.partial_field('{"action":"reply","text":"a\\', "text") == "a"
    assert stream.partial_field('{"text":"caf\\u00', "text") == "caf"
    assert stream.partial_field('{"text":"caf\\u00e9 noir"', "text") == "café noir"
    assert stream.partial_field('{"text":"il dit \\"oui\\" ici', "text") == 'il dit "oui" ici'
    assert stream.partial_field('{"action":"reply","te', "text") is None


def test_action_once_complete():
    assert stream.action('{"action":"del') is None
    assert stream.action('{"action":"delegate","') == "delegate"


def test_ready_sentences():
    assert stream.ready_sentences("Bonjour. Comment", 0) == (["Bonjour."], 9)
    assert stream.ready_sentences("Bonjour. Comment vas-tu ? Moi", 9) == (["Comment vas-tu ?"], 26)
    assert stream.ready_sentences("Il fait 3.", 0) == ([], 0)


def test_first_chunk_may_end_on_a_comma_after_25_characters():
    text = "Alors voilà ce que je pense de tout ça, en gros"
    assert stream.ready_sentences(text, 0) == (["Alors voilà ce que je pense de tout ça,"], 40)
    assert stream.ready_sentences("Oui, bien sûr", 0) == ([], 0)


def test_final():
    assert stream.final('```json\n{"action":"reply","text":"x"}\n```') == {"action": "reply", "text": "x"}
    assert stream.final("pas du JSON") == {"action": "reply", "text": "pas du JSON"}
