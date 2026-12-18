import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import pilot

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"connector"))
import server


class Pilot(unittest.TestCase):
    def test_worksheet(self):
        score=runpy.run_path(str(ROOT/"rollout/pilot-score.py"))
        header=(ROOT/"rollout/pilot-template.csv").read_text()
        data=header+"""baseline,codex,en,folder,call,new,320,no,no,no
v2,codex,en,folder,call,new,130,yes,yes,no
v2,codex,en,folder,call,new,dropout,na,unknown,no
v2,claude,es,chat,intro,returning,170,no,yes,yes
"""
        result=score["report"](list(score["read"](io.StringIO(data))))["all"]
        self.assertEqual(result["change_percentage_points"],50)
        self.assertEqual(result["v2"],dict(participants=3,median_seconds=150,dropouts=1,
            resumed_within_60s=1,attempts=2,confirmed_use=1,new_joiners=2,no_response=1,incidents=1))
        with self.assertRaises(ValueError):
            list(score["read"](io.StringIO(data.replace("unknown","free text"))))

    def test_walkthrough(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"northline"
            pilot.create(folder)
            def run(*args):
                return json.loads(subprocess.check_output([sys.executable,"-B",*args],cwd=folder))
            def snapshot():
                return {p:p.read_bytes() for p in folder.rglob("*") if p.is_file() and "answer-backups" not in p.parts}
            before=snapshot()
            url="https://example.org/book"
            proposal=run("answer.py","preview","--url",url)
            self.assertEqual(before,snapshot())
            token=proposal["preview"]
            self.assertEqual(len(run("answer.py","apply","--url",url,"--approve",token)["changed"]),8)
            self.assertEqual(sum(url in p.read_text() for p in (folder/"autopilot/drafts").glob("*.md")),6)
            run("answer.py","undo","--approve",token)
            self.assertEqual(before,snapshot())
            run("member_home.py","record","--file","autopilot/drafts/leadgen.md","--switch",
                "--status","ready","--next","Have you tried the referral email?")
            self.assertEqual(run("member_home.py","show")["next"],"Have you tried the referral email?")
            self.assertEqual(run("member_home.py","week")["used"],0)

    def test_metric(self):
        app=server.build_app("/no-members",ROOT/"skills",ROOT/"rollout/releases/README.md",None)
        def send(n):
            return app.call_tool({"email":"test@example.org"},"buildroom_report",
                dict(skill="buildroom-os",event="finished",numbers=dict(work_used_week=n)))
        with patch.object(app,"sharing",return_value={}):
            self.assertTrue(send(1)["isError"])
        with patch.object(app,"sharing",return_value={"test@example.org":{"on":True}}):
            for value in ("words",-1,1.5,False,1001):
                self.assertTrue(send(value)["isError"])
            self.assertFalse(send(1).get("isError"))

    def test_viewer(self):
        subprocess.run([sys.executable, str(ROOT/"sync-viewer.py"),"--check"],check=True)
