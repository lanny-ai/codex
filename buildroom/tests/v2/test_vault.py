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
import answer
import member_home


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
        lines = autopilot.vault_lines({"vault":{"read":["Finance/Sales call.md"]}}, self.root)
        self.assertIn("Open no notes",lines[0])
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

    def test_shared_source(self):
        for module in (book_plan.bl, discover, vault_notes, launch_tracker, autopilot, member_home, answer, taste_vault):
            self.assertIn((ROOT / "shared/vault_policy.py").read_text(), Path(module.__file__).read_text())


if __name__ == "__main__":
    unittest.main()
