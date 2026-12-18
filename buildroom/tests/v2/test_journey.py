"""Synthetic test for a first visit, interrupted draft, local use and approved batch edit."""
from datetime import date, timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
for skill in ("os", "autopilot"):
    sys.path.insert(0, str(ROOT / "skills" / ("buildroom-" + skill) / "scripts"))
import answer
import member_home as home


class Journey(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.bf = self.root / answer.BF
        self.bf.write_text("**Business:** Northline <Demo>\n"+answer.FIELD+"\n")
        self.state = home.load(self.root)
        self.name = "Drafts/Referral.md"
        self.draft = self.root/self.name
        self.draft.parent.mkdir()
        self.draft.write_text("Draft")
        self.url = "https://example.org/book"
        self.run = self.root/answer.RUN
        self.run.parent.mkdir()
        (self.run.parent/"drafts").mkdir()
        self.paths = []
        steps = []
        for n in range(6):
            f = f"autopilot/drafts/{n}.md"
            path = self.root/f
            path.write_text(f"Hand edit {n}\r\n[needs you: A booking link]\r\n")
            self.paths.append(path)
            steps.append(dict(outputs=[f], gaps=["A booking link","Other"], status="partial"))
        self.run.write_text(json.dumps(dict(approved={"date":"2026-12-01"}, steps=steps)))

    def test_resume(self):
        self.assertIn("6 drafts",home.recommendation(self.root,self.state))
        home.save_event(self.root,self.state,self.name,"draft","Check <opening>","No discount")
        restored = home.load(self.root)
        self.assertEqual(home.recommendation(self.root,restored),"Check <opening>")
        home.render(self.root,restored,True)
        text=(self.root/".buildroom/Home.html").read_text()
        self.assertIn("Tu próxima decisión",text)
        self.assertIn("&lt;opening&gt;",text)
        self.assertIn("Northline &lt;Demo&gt;",text)
        self.assertNotIn("<script",text)
        self.draft.unlink()
        self.assertIn("current copy",home.recommendation(self.root,restored))

    def test_checkin(self):
        old = date.today()-timedelta(days=7)
        home.save_event(self.root,self.state,self.name,"used","Check",today=old)
        home.save_event(self.root,self.state,self.name,"ready","Check")
        self.assertEqual(home.weekly(self.state)["used"],0)
        for outcome in ("One reply","Two replies"):
            home.save_event(self.root,self.state,self.name,"used","Review",result=outcome)
        self.assertEqual(home.weekly(self.state)["used"],1)
        with self.assertRaises(ValueError):
            home.save_event(self.root,self.state,"autopilot/drafts/0.md","draft","Check")
        home.save_event(self.root,self.state,"autopilot/drafts/0.md","blocked","Review",switch=True)
        self.assertEqual(len(home.weekly(self.state)["blocked"]),1)
        self.assertEqual(len(home.load(self.root)["items"]),2)

    def test_six_files_and_undo(self):
        originals={p:p.read_bytes() for p in self.paths+[self.bf,self.run]}
        token,manifest,_=answer.changes(self.root,self.url)
        self.assertEqual(len(manifest["files"]),8)
        self.assertTrue(all(p.read_bytes()==v for p,v in originals.items()))
        with self.assertRaises(ValueError):
            answer.apply(self.root,self.url,"no")
        answer.apply(self.root,self.url,token)
        for i,p in enumerate(self.paths):
            self.assertEqual(p.read_bytes(),f"Hand edit {i}\r\n{self.url}\r\n".encode())
        self.assertIn(self.url,self.bf.read_text())
        self.assertTrue(all(x["gaps"]==["Other"] for x in json.loads(self.run.read_text())["steps"]))
        answer.undo(self.root,token)
        self.assertTrue(all(p.read_bytes()==v for p,v in originals.items()))

    def test_preserve_conflicts(self):
        token,_,_=answer.changes(self.root,self.url)
        self.paths[0].write_text("https://example.com/old [needs you: booking link]")
        with self.assertRaises(ValueError):
            answer.apply(self.root,self.url,token)
        token,manifest,_=answer.changes(self.root,self.url)
        self.assertEqual(manifest["held"],["autopilot/drafts/0.md"])
        answer.apply(self.root,self.url,token)
        self.paths[1].write_text("Manual edit")
        with self.assertRaises(ValueError):
            answer.undo(self.root,token)
        self.assertEqual(self.paths[1].read_text(),"Manual edit")
        self.assertIn(self.url,self.paths[2].read_text())

    def test_interruption(self):
        token,_,_=answer.changes(self.root,self.url)
        replace=answer.replace
        def fail(path,body):
            if path==self.paths[2]:
                raise OSError("Simulated write failure")
            replace(path,body)
        with patch.object(answer,"replace",fail), self.assertRaises(OSError):
            answer.apply(self.root,self.url,token)
        self.assertTrue(all("needs you" in p.read_text() for p in self.paths))

    def test_vault_exclusions(self):
        (self.root/"VAULT.md").write_text("- Never read: autopilot, .buildroom")
        with self.assertRaises(ValueError):
            answer.changes(self.root,self.url)
        with self.assertRaises(ValueError):
            home.load(self.root)

    def test_unsafe_urls(self):
        for url in ("http://example.org","https://example.org/mcp/private","https://a@b.com","https://foo.net/?token=secret"):
            with self.assertRaises(ValueError):
                answer.changes(self.root,url)


if __name__ == "__main__":
    unittest.main()
