"""Suite versions in v0.x.y format, one folder per version in suites/."""
import re

from .config import settings

_RE = re.compile(r"^v0\.(\d+)\.(\d+)$")


def list_versions() -> list[str]:
    if not settings.suites_dir.exists():
        return []
    found = [(int(m.group(1)), int(m.group(2)), d.name)
             for d in settings.suites_dir.iterdir()
             if d.is_dir() and (m := _RE.match(d.name))]
    return [n for *_, n in sorted(found)]


def list_generated_versions() -> list[str]:
    return [
        version
        for version in list_versions()
        if (settings.suites_dir / version / "generated").is_dir()
    ]


def next_version(bump: str = "patch") -> str:
    versions = list_versions()
    if not versions:
        return "v0.1"
    minor, patch = map(int, _RE.match(versions[-1]).groups())
    return f"v0.{minor + 1}" if bump == "minor" else f"v0.{minor}.{patch + 1}"
