"""Stage only the reviewed public tracker files for GitHub Pages.

This is a file publication boundary, not a sanitizer for the approved JSON
payloads. Keep their existing bytes and mastery semantics unchanged.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE_NAME = ".site-package-stage"
PUBLIC_FILES = (
    ".nojekyll",
    "index.html",
    "app.js",
    "styles.css",
    "assets/arsenal-mark.png",
    "assets/og.png",
    "data/warframe.json",
    "data/availability.json",
    "data/nightwave-items.json",
    "data/live.json",
    "data/account-sync.json",
)


def regular_file(root: Path, relative: str) -> Path:
    """Reject links (including parent directories) and non-regular inputs."""
    path = root
    for component in Path(relative).parts:
        path = path / component
        if path.is_symlink():
            raise ValueError(f"Publication input must not be a symlink: {relative}")
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError(f"Publication input must be a regular, unlinked file: {relative}")
    return path


def verify_public_site(stage: Path) -> None:
    if stage.is_symlink() or not stage.is_dir():
        raise ValueError("Publication directory must be a real directory")
    entries = list(stage.rglob("*"))
    if any(path.is_symlink() for path in entries):
        raise ValueError("Publication directory must not contain symlinks")
    actual = {path.relative_to(stage).as_posix() for path in entries if not path.is_dir()}
    if actual != set(PUBLIC_FILES):
        raise ValueError("Publication files differ from the reviewed allowlist")
    for relative in PUBLIC_FILES:
        regular_file(stage, relative)


def build_public_site(root: Path = ROOT) -> Path:
    root = root.resolve(strict=True)
    # Validate every input before replacing our dedicated generated directory.
    sources = {relative: regular_file(root, relative) for relative in PUBLIC_FILES}
    stage = root / STAGE_NAME
    if stage.is_symlink() or (stage.exists() and not stage.is_dir()):
        raise ValueError("Staging destination must be a real directory")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    for relative, source in sources.items():
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    verify_public_site(stage)
    return stage


if __name__ == "__main__":
    build_public_site()
    print(f"Staged {len(PUBLIC_FILES)} reviewed public files in {STAGE_NAME}.")
