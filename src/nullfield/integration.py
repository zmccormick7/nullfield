"""Install the same portable research skill into either host."""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import sys
from importlib.resources import files
from pathlib import Path

from . import __version__
from .store import ResearchError, atomic_text

SKILL_NAME = "nullfield"
# Records what nullfield wrote, so a later install can tell its own files from a user's.
MANIFEST = ".nullfield-install.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def installed_files(root: Path) -> dict | None:
    """The file digests nullfield recorded when it last installed into this directory, if it did."""
    try:
        recorded = json.loads((root / MANIFEST).read_text(encoding="utf-8"))["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return recorded if isinstance(recorded, dict) else None


def install_skill(agent: str, target: Path | str | None = None, force: bool = False,
                  name: str = SKILL_NAME) -> list[str]:
    if target and agent == "both":
        raise ResearchError("Use --target with a single agent, or install both into their default locations.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name):
        raise ResearchError("A skill name is 1–64 lowercase letters, numbers, or hyphens.")
    agents = ("codex", "claude") if agent == "both" else (agent,)
    source = files("nullfield").joinpath("skills/research")
    content = source.joinpath("SKILL.md").read_text(encoding="utf-8")
    content = content.replace(f"name: {SKILL_NAME}\n", f"name: {name}\n", 1)
    command = shlex.join([sys.executable, "-m", "nullfield"])
    content = content.replace(
        "# Research\n",
        "# Research\n\n## Installed CLI\n\n"
        f"Use `{command}` in place of `nullfield` in the examples below. This absolute\n"
        "command works even when the host did not inherit the installation's PATH.\n",
        1,
    )
    bundle = {Path("SKILL.md"): content}
    for reference in sorted(source.joinpath("references").iterdir(), key=lambda p: p.name):
        if reference.is_file() and reference.name.endswith(".md"):
            bundle[Path("references") / reference.name] = reference.read_text(encoding="utf-8")
    manifest = json.dumps({"nullfield_version": __version__, "skill": name,
                           "files": {relative.as_posix(): digest(text.encode("utf-8"))
                                     for relative, text in bundle.items()}}, indent=2) + "\n"
    roots = []
    for host in agents:
        base = Path(target).expanduser() if target else Path.home() / (".agents/skills" if host == "codex" else ".claude/skills")
        root = base.resolve() / name
        recorded = installed_files(root)
        # A file that differs from the packaged one is replaced only if it is still exactly
        # what nullfield installed: an upgrade. Anything else belongs to the user.
        changed = []
        for relative, text in bundle.items():
            destination = root / relative
            if not destination.exists():
                continue
            current = destination.read_bytes()
            if current != text.encode("utf-8") and (recorded or {}).get(relative.as_posix()) != digest(current):
                changed.append(str(destination))
        if changed and not force:
            listing = "\n- ".join(changed)
            if recorded is None:
                raise ResearchError(
                    f"{root} already holds a skill that nullfield did not install:\n- {listing}\n"
                    "Nothing was written. Install under another name with --name NAME, "
                    "or pass --force to replace these files.")
            raise ResearchError(
                f"These skill files were edited after nullfield installed them:\n- {listing}\n"
                "Nothing was written. Pass --force to replace them with the packaged versions.")
        roots.append(root)
    # Every host is checked before any is written; each entrypoint and its manifest are published last.
    written = []
    for root in roots:
        for relative, text in sorted(bundle.items(), key=lambda item: item[0].name == "SKILL.md"):
            atomic_text(root / relative, text)
        atomic_text(root / MANIFEST, manifest)
        written.extend(str(root / relative) for relative in bundle)
    return written
