import shutil

from brain_vocal import paul

XCODE = "xcode-select --install"
INSTALL = {
    "uv": "curl -LsSf https://astral.sh/uv/install.sh | sh",
    "claude": "curl -fsSL https://claude.ai/install.sh | bash",
    "paul": "claude plugin marketplace add jplot/brain && claude plugin install paul@jplot",
    "git": XCODE,
    "swiftc": XCODE,
}
PAUL = (0, 1, 6)


def paul_too_old() -> bool:
    try:
        version = tuple(int(n) for n in paul.run(["paul", "--version"], 5).split()[-1].split("."))
    except (IndexError, ValueError):
        return False
    return version < PAUL


def missing(aec: bool) -> list[tuple[str, str]]:
    tools = {}
    for name in ["uv", "claude", "paul", "git"] + (["swiftc"] if aec else []):
        if shutil.which(name) is None:
            tools.setdefault(INSTALL[name], []).append(name)
    if shutil.which("paul") and paul_too_old():
        tools["claude plugin update paul@jplot"] = ["paul " + ".".join(map(str, PAUL))]
    return [(", ".join(names), command) for command, names in tools.items()]
