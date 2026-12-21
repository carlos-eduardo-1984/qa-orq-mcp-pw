import os

from .config import settings


def command(*args: str) -> list[str]:
    executable = settings.root / "node_modules" / ".bin" / (
        "playwright.cmd" if os.name == "nt" else "playwright"
    )
    if os.name == "nt":
        return ["cmd", "/c", str(executable), *args]
    return [str(executable), *args]
