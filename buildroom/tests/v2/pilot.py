"""Build an offline, fictional, disposable review folder. No credentials or network."""
import argparse
import json
from datetime import date
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
for name in ("os","autopilot"):
    sys.path.insert(0, str(ROOT / "skills" / ("buildroom-"+name) / "scripts"))
import member_home as home
import answer
import handover


def create(root):
    root.mkdir(parents=True,exist_ok=False)
    folder = root/"autopilot"
    (folder/"drafts").mkdir(parents=True)
    (root / answer.BF).write_text("**Business:** Northline Bookkeeping (fictional)\n"+answer.FIELD+"\n")
    texts = {
        "offer-page-copy": "Get your books ready for tax season. Book a conversation here",
        "funnel-map": "After the checklist, invite the reader to schedule a call here",
        "lead-capture": "Want to discuss what came up as you worked through the checklist? Pick a time here",
        "sales-script": "If a follow-up makes sense, we can choose a time together here",
        "decision-machine": "If you still want to talk through the estimate, you can choose a time here",
        "leadgen": "If you know a dentist catching up on bookkeeping, would you feel comfortable introducing us? Here’s where they can reach me"
    }
    steps=[]
    for slug,body in texts.items():
        name=f"autopilot/drafts/{slug}.md"
        (root/name).write_text(body+"\n\n[needs you: A booking link]\n",encoding="utf8")
        steps.append({"slug":slug,"stage":"auto","outputs":[name],"gaps":["A booking link"],"status":"drafted"})
    run={"steps":steps,"approved":{"date":str(date.today()),"words":"Fictional example approved for this exercise only."},
         "started":str(date.today()),"scope":"rest","readiness":"by hand"}
    (root/answer.RUN).write_bytes(home.encode(run))
    (folder/"Your_Build.html").write_text(handover.build(run,root,folder,"Northline (fictional)"),encoding="utf8")
    state=home.load(root)
    home.save_event(root,state,"autopilot/Your_Build.html","draft","Which booking link should we use in six drafts?",
                    "Review the referral email first. Nothing has been sent.")
    home.render(root,state)
    shutil.copy(root/".buildroom/Home.html",root/"autopilot/Home.html")
    _, _, proposal = answer.changes(root, "https://example.org/book")
    labels = {"leadgen":"Referral email", "offer-page-copy":"Offer page", "funnel-map":"Funnel map",
              "lead-capture":"Checklist follow-up","sales-script":"Sales call","decision-machine":"Quote follow-up"}
    rows = [[label, *(v.decode() for v in proposal[f"autopilot/drafts/{slug}.md"])] for slug,label in labels.items()]
    template = Path(__file__).with_name("walkthrough.html").read_text(encoding="utf8")
    page = template.replace("__DRAFTS__", json.dumps(rows).replace("<", r"\u003c"))
    (root/"START-HERE.html").write_text(page,encoding="utf8")
    for module in (answer,home):
        shutil.copy(module.__file__,root)
    (root/"START-HERE.txt").write_text("""BUILD ROOM OS 2.0   /   OFFLINE EXERCISE

Open START-HERE.html for the interactive simulation.
Open autopilot/Home.html in a browser for the actual generated snapshot. Follow Your_Build.html to see the first decision.
All data is fictional. This is a snapshot. It never sends anything or connects to a service.

Optional command-line exercise from this folder
1. python3 answer.py preview --url https://example.org/book
2. Read the preview. To approve it for this fictional business, replace ID with the returned preview ID.
   python3 answer.py apply --url https://example.org/book --approve ID
3. Open autopilot/drafts/leadgen.md in a text editor. Inspect the other five drafts.
4. python3 answer.py undo --approve ID
5. python3 member_home.py record --file autopilot/drafts/leadgen.md --switch --status ready --next "Have you tried the referral email?"
6. python3 member_home.py show
7. python3 member_home.py week

The helper writes a new private snapshot at .buildroom/Home.html. The original example pages remain unchanged.
Never copy this fictional folder over your own workspace. Production is separate.
""",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path,help="new folder")
    create(parser.parse_args().destination)
