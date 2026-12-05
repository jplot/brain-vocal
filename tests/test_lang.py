from brain_vocal import lang


def test_option_wins_over_configuration_and_system():
    assert lang.resolve("en", "fr", {"LANG": "fr_FR.UTF-8"}) == "en"
    assert lang.resolve(None, "en", {"LANG": "fr_FR.UTF-8"}) == "en"
    assert lang.resolve(None, "fr", {"LANG": "en_US.UTF-8"}) == "fr"


def test_system_language_follows_the_libc_order():
    assert lang.resolve(None, None, {"LC_ALL": "en_GB.UTF-8", "LC_MESSAGES": "fr_FR", "LANG": "fr_FR"}) == "en"
    assert lang.resolve(None, None, {"LC_ALL": "", "LC_MESSAGES": "fr_FR", "LANG": "en_US"}) == "fr"
    assert lang.resolve(None, None, {"LANG": "fr_CA.UTF-8"}) == "fr"


def test_other_languages_fall_back_to_english():
    for env in ({"LANG": "de_DE.UTF-8"}, {"LC_ALL": "C"}, {}):
        assert lang.resolve(None, None, env) == "en"


def test_both_languages_have_the_same_texts():
    assert lang.TEXT["fr"].keys() == lang.TEXT["en"].keys()
