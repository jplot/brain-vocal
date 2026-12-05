import subprocess


def test_help_lists_the_options():
    out = subprocess.run(["uv", "run", "paul-voice", "--help"], capture_output=True, text=True).stdout
    for option in ["--headphones", "--no-aec", "--silence", "--silence-incomplete", "--voice", "--file", "--wav", "--language"]:
        assert option in out
