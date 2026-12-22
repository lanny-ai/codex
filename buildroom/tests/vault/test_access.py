"""Exercise file opens, including excluded notes that would otherwise rank first."""
import contextlib
import io
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
for skill in ("book-builder", "discovery-engine", "os", "event-launcher", "autopilot", "website-design-studio"):
    sys.path.insert(0, str(ROOT / "skills" / ("buildroom-" + skill) / "scripts"))
import book_plan
import book_check
import vault_notes
import discover
import launch_tracker
import taste_vault
import autopilot


class Consent(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rules = self.root / "VAULT.md"
        self.rules.write_text("- Never read: Finance\n- Session notes: off")
        self.bad = self.root / "Finance" / "Sales call.md"
        self.bad.parent.mkdir()
        self.bad.write_text("accounting bookkeeping receipts invoice payments " * 45)
        self.good = self.root / "Sales call.md"
        self.good.write_text(self.bad.read_text())
        (self.root / "Sales alias.md").symlink_to(self.bad)
        self.book = self.root / "book"
        self.book.mkdir()

    def scan(self, approved=()):
        return book_plan.scan_vault(self.book, self.root, "accounting bookkeeping receipts", 30, approved)

    def test_actual_access(self):
        accesses = []
        def audit(event, args):
            if event in ("open", "os.scandir") and isinstance(args[0], (str, bytes)):
                accesses.append(Path(os.fsdecode(args[0])).resolve())
        sys.addaudithook(audit)
        self.assertEqual(self.scan()["notes_read"], 0)
        with contextlib.redirect_stdout(io.StringIO()):
            for module, args in [(vault_notes, ["list", str(self.root), "--session", "sales-script"]),
                                 (discover, ["inventory", str(self.root)])]:
                with patch.object(sys, "argv", ["test", *args]):
                    module.main()
        (self.root/".obsidian").mkdir()
        args = SimpleNamespace(vault=self.root, author=[], include_test=False, approved=None)
        launch = self.root/"Webinar debrief.md"
        launch.write_text("# Webinar debrief")
        self.assertNotIn(self.bad.parent, accesses)
        self.assertNotIn(self.bad, accesses)
        self.assertNotIn(self.good, accesses)
        accesses.clear()
        self.assertIn(str(launch),launch_tracker.cmd_obsidian_read(args)["candidates"])
        self.assertNotIn(launch, accesses)
        self.assertNotIn(self.good, accesses)
        args.approved = [str(launch), str(self.bad)]
        launch_tracker.cmd_obsidian_read(args)
        self.assertIn(launch, accesses)
        self.assertNotIn(self.good, accesses)
        self.assertEqual(self.scan([self.good, self.bad])["notes_read"], 1)
        self.assertIn(self.good, accesses)
        (self.book / "sources.json").write_text(book_plan.bl.json.dumps({"sources": [{"ref": str(self.bad)}]}))
        self.assertNotIn("receipts", book_check.known_text(self.book, None))
        self.rules.write_text("- Sessions may read my notes: never")
        self.assertEqual(self.scan([self.good])["notes_read"], 0)
        self.assertNotIn(self.bad, accesses)
        self.assertNotIn(self.bad.parent, accesses)

    def test_standing_budget(self):
        self.rules.write_text("- Sessions may read my notes: always\n- Never read: Finance")
        (self.root/".obsidian").mkdir()
        for n in range(20):
            (self.root/f"Sales call webinar debrief {n}.md").write_text("## Lessons")
        with patch.object(vault_notes, "head_of", wraps=vault_notes.head_of) as opened:
            vault_notes.scan(self.root, vault_notes.TOPICS["sales-script"], set(), False, vault_notes.date.today(), 3)
            self.assertEqual(opened.call_count, 3)
        with patch.object(launch_tracker, "frontmatter", wraps=launch_tracker.frontmatter) as parsed:
            launch_tracker.find_launch_notes(self.root)
            self.assertEqual(parsed.call_count, 8)
        self.assertEqual(self.scan()["notes_read"], 8)

    def test_shortcuts(self):
        """A vault reached through a shortcut still works; a shortcut inside it is not followed."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        real = home / "real vault"
        (real / "Finance").mkdir(parents=True)
        (real / "VAULT.md").write_text("- Never read: Finance")
        (real / "Notes").mkdir()
        for f in ("Notes/ok.md", "Finance/no.md"):
            (real / f).write_text("x")
        (real / "Notes" / "alias.md").symlink_to(real / "Notes" / "ok.md")
        (home / "synced").symlink_to(real, target_is_directory=True)
        for base in (real, home / "synced"):
            for module in (book_plan.bl, discover, vault_notes, launch_tracker, taste_vault):
                self.assertFalse(module.vault_blocked(base / "Notes/ok.md"), (module.__name__, base))
                self.assertTrue(module.vault_blocked(base / "Finance/no.md"), (module.__name__, base))
                self.assertTrue(module.vault_blocked(base / "Notes/alias.md"), (module.__name__, base))
        plain = home / "link.md"
        plain.symlink_to(self.bad)
        self.assertTrue(vault_notes.vault_blocked(plain))

    def test_careless_rules_fail_closed(self):
        for line in ("- Never read Finance", "- Never read: ../x", "- Never read: Fin*"):
            self.rules.write_text(line)
            self.assertTrue(vault_notes.vault_blocked(self.good), line)

    def test_the_members_own_work(self):
        """work=True opens the member's own drafts when only their notes are off limits, and nothing else."""
        blocked = vault_notes.vault_blocked
        self.rules.write_text("- Sessions may read my notes: never\n- Session notes: off\n- Never read: Finance")
        self.assertTrue(blocked(self.good))
        self.assertTrue(blocked(self.good, writing=True))
        self.assertFalse(blocked(self.good, work=True))
        self.assertFalse(blocked(self.good, writing=True, work=True))
        self.assertTrue(blocked(self.bad, work=True))
        self.assertTrue(blocked(self.root / "Sales alias.md", work=True))
        for line in ("- Never read Finance", "- Never read: ../x", "- Never read: Fin*"):
            self.rules.write_text(line)
            self.assertTrue(blocked(self.good, work=True), line)
        self.rules.write_bytes(b"\xff\xfe\x00bad")
        self.assertTrue(blocked(self.good, work=True))
        self.rules.write_text("- Never read: Finance")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        synced = Path(tmp.name) / "synced"
        synced.symlink_to(self.root, target_is_directory=True)
        self.assertFalse(blocked(synced / "Sales call.md", work=True))
        self.assertTrue(blocked(synced / "Finance" / "Sales call.md", work=True))

    def test_who_uses_it(self):
        """Only helpers that touch the member's own drafts and the board minutes, book, launch or project they are working on, never one that looks through notes."""
        users = sorted(p.name for p in (ROOT / "skills").glob("*/scripts/*.py") if "work=True)" in p.read_text().split("# END vault policy")[-1])
        self.assertEqual(users, ["answer.py", "board_minutes.py", "book_page.py", "launch_page.py", "my_work.py", "project_page.py"])

    def test_shared_source(self):
        for module in (book_plan.bl, discover, vault_notes, launch_tracker, taste_vault):
            self.assertIn((ROOT / "shared/vault_policy.py").read_text(), Path(module.__file__).read_text())


if __name__ == "__main__":
    unittest.main()
