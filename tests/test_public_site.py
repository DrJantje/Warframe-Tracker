from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_public_site import build_public_site, verify_public_site  # noqa: E402

# Independent expected contract: expanding the builder must require review here.
EXPECTED_FILES = {
    ".nojekyll", "index.html", "app.js", "styles.css",
    "assets/arsenal-mark.png", "assets/og.png",
    "data/warframe.json", "data/availability.json",
    "data/nightwave-items.json", "data/live.json", "data/account-sync.json",
}
PRIVATE_SENTINEL = b"SYNTHETIC_PRIVATE_ACCOUNT_CONTENT_DO_NOT_PUBLISH"


class PublicSiteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for relative in EXPECTED_FILES:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"Public fixture: {relative}\n".encode())

    def add_private(self, relative: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(PRIVATE_SENTINEL)

    def test_only_reviewed_files_are_staged_without_changing_bytes(self) -> None:
        for relative in (
            "data/account/currencies.json", "data/account/manifest.json",
            "data/sessions/index.json", "data/sessions/20990101-000000.json",
            "data/chatgpt-context.json", "chatgpt-context.md", "llms.txt",
            "account.html", "account.js", "account.css", "assets/unreviewed.json",
            "data/unreviewed.json", ".env", ".git/config", "scripts/private.py",
            "tests/__pycache__/private.pyc", "Update_Tracker.bat",
        ):
            self.add_private(relative)
        before = {name: (self.root / name).read_bytes() for name in EXPECTED_FILES}
        stage = build_public_site(self.root)
        actual = {p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file()}
        self.assertEqual(actual, EXPECTED_FILES)
        for name, contents in before.items():
            self.assertEqual((stage / name).read_bytes(), contents)
            self.assertEqual((self.root / name).read_bytes(), contents)
            self.assertNotIn(PRIVATE_SENTINEL, (stage / name).read_bytes())

    def test_stale_staging_contents_are_removed(self) -> None:
        self.add_private(".site-package-stage/data/account/loadouts.json")
        self.add_private(".site-package-stage/.hidden")
        stage = build_public_site(self.root)
        verify_public_site(stage)
        self.assertFalse((stage / "data/account").exists())
        self.assertFalse((stage / ".hidden").exists())

    def test_missing_required_file_fails(self) -> None:
        (self.root / "data/account-sync.json").unlink()
        with self.assertRaises(ValueError):
            build_public_site(self.root)
        self.assertFalse((self.root / ".site-package-stage").exists())

    def test_directory_in_place_of_file_fails(self) -> None:
        path = self.root / "app.js"
        path.unlink()
        path.mkdir()
        with self.assertRaises(ValueError):
            build_public_site(self.root)

    def test_symlinked_file_fails(self) -> None:
        self.add_private("secret")
        path = self.root / "data/account-sync.json"
        path.unlink()
        path.symlink_to(self.root / "secret")
        with self.assertRaises(ValueError):
            build_public_site(self.root)

    def test_symlinked_parent_fails(self) -> None:
        (self.root / "data").rename(self.root / "other-data")
        (self.root / "data").symlink_to(self.root / "other-data", target_is_directory=True)
        with self.assertRaises(ValueError):
            build_public_site(self.root)

    def test_hardlinked_file_fails(self) -> None:
        self.add_private("secret")
        path = self.root / "app.js"
        path.unlink()
        os.link(self.root / "secret", path)
        with self.assertRaises(ValueError):
            build_public_site(self.root)

    def test_symlinked_destination_is_not_followed(self) -> None:
        outside = self.root / "unrelated"
        outside.mkdir()
        sentinel = outside / "keep"
        sentinel.write_bytes(PRIVATE_SENTINEL)
        (self.root / ".site-package-stage").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            build_public_site(self.root)
        self.assertEqual(sentinel.read_bytes(), PRIVATE_SENTINEL)

    def test_file_destination_is_not_removed(self) -> None:
        self.add_private(".site-package-stage")
        with self.assertRaises(ValueError):
            build_public_site(self.root)
        self.assertEqual((self.root / ".site-package-stage").read_bytes(), PRIVATE_SENTINEL)

    def test_verification_rejects_injected_file(self) -> None:
        stage = build_public_site(self.root)
        (stage / "private.json").write_bytes(PRIVATE_SENTINEL)
        with self.assertRaises(ValueError):
            verify_public_site(stage)

    def test_verification_rejects_missing_file(self) -> None:
        stage = build_public_site(self.root)
        (stage / "app.js").unlink()
        with self.assertRaises(ValueError):
            verify_public_site(stage)

    def test_verification_rejects_added_symlink(self) -> None:
        stage = build_public_site(self.root)
        (stage / "escape").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            verify_public_site(stage)


if __name__ == "__main__":
    unittest.main()
