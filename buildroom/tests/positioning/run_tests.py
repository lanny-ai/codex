#!/usr/bin/env python3
"""Positioning fields: market sophistication and the belief to move (Business File §4, version 1.11).

Usage:  python3 buildroom/tests/positioning/run_tests.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))


def main():
    rd = lambda p: (ROOT / p).read_text(encoding="utf-8")  # noqa: E731
    tpl = rd("templates/BUILDROOM_BUSINESS_FILE.md")
    s4 = tpl[tpl.index("## 4. Positioning"):tpl.index("## 5. Offer Page")]
    check("template: §4 has market sophistication and the belief to move", "**Market sophistication**" in s4 and "**Belief to move**" in s4)
    check("template: they sit before the Messaging Bible link", s4.index("**Belief to move**") < s4.index("Full Messaging Bible"))
    check("template: §2 still holds the awareness stage, once", tpl.count("Awareness stage (Schwartz)") == 1)
    for skill in sorted(p.name for p in (ROOT / "skills").iterdir() if (p / "references/business-file-template.md").exists()):
        if rd(f"skills/{skill}/references/business-file-template.md") != tpl:
            check(f"{skill}: template copy matches", False)
    check("every skill's template copy carries the new fields", all(
        "**Market sophistication**" in rd(f"skills/{p.name}/references/business-file-template.md")
        for p in (ROOT / "skills").iterdir() if (p / "references/business-file-template.md").exists()))
    pos = rd("skills/buildroom-positioning-messaging/SKILL.md")
    ref = rd("skills/buildroom-positioning-messaging/references/market-sophistication.md")
    check("positioning: the reference is in the foundation list and has a phase", "references/market-sophistication.md" in pos and "Phase 5b" in pos)
    pre = pos.split("## Prerequisites")[1].split("## Session Flow")[0]
    check("order: the positioning session needs the avatar only; it no longer demands the offer first",
          "**Requires §2 (Ideal Client Avatar).**" in pre and "Requires §2 (ICA) and §3" not in pos and "It does not require it." in pre and "If either is missing" not in pre)
    check("order: with no offer built yet it works from §1 and the discovery ledger, asks what remains, and never sends the member away",
          "not being built yet is the normal case" in pre and "§1" in pre and "discovery/ledger.json" in pre and "Do not send the member away to build the offer first" in pre
          and "Never invent an offer detail" in pre and "does not make §4 `provisional` on its own" in pre)
    check("order: it states the foundation order, and its honesty rules are still there", "Ideal Client Avatar, then Positioning & Messaging, then Signature Offer" in pre
          and "never present a `[hypothesis]` line as something a client said" in pos and "Invent proof." in pos and "could a competitor say this?" in pos)
    check("order: positioning closes by naming Signature Offer when §3 is not built, and Offer Page Copy when it is",
          '"Next session: **Signature Offer**.' in pos and "§3 not built yet (the normal case)" in pos and '"Next session: **Offer Page Copy**.' in pos)
    pps = rd("skills/buildroom-positioning-messaging/references/prompt-system.md")
    check("order: its prompt file no longer says positioning is built on top of the offer", "built on top of a specific offer" not in pps and "Without Weeks 1 and 2" not in pps and "You do not need it." in pps)
    off = rd("skills/buildroom-signature-offer/SKILL.md")
    check("order: the offer session reads §4 when it is built, so the offer agrees with the positioning", "**When §4 (Positioning & Messaging) is built**" in off
          and "the positioning statement, the core differentiator" in off and "the value proposition sentence" in off and "never quietly write an offer that disagrees with their positioning" in off)
    check("order: the offer session closes with the right next step either way, and no longer calls positioning the next session",
          '§4 not built: "Next session: **Positioning & Messaging**. Bring this file."' in off and '"Next session: **Offer Page Copy**.' in off
          and '4. Close: "Next session: **Positioning & Messaging**' not in off and "positioning (next session)" not in off and "Week 3 uses this offer" not in rd("skills/buildroom-signature-offer/references/prompt-system.md"))
    ica = rd("skills/buildroom-ideal-client-avatar/SKILL.md")
    check("order: the avatar session hands on to positioning, not to the offer", '"Next session in the sequence: **Positioning & Messaging**. Bring this file."' in ica and '"Next session in the sequence: **Signature Offer**' not in ica)
    road, nav = rd("skills/buildroom-os/references/roadmap.md"), rd("skills/buildroom-os/SKILL.md")
    check("order: the roadmap runs avatar, positioning, offer, and positioning requires §2 only",
          road.index("| 2 | Positioning & Messaging | `buildroom-positioning-messaging` | §4 | §2 (") < road.index("| 3 | Signature Offer | `buildroom-signature-offer` | §3 | §2 (")
          and "| §4 | §2 §3 |" not in road and "avatar → positioning → offer" in road and "avatar → offer → positioning" not in road
          and "Run in order: Ideal Client Avatar, then Positioning & Messaging, then Signature Offer." in road)
    check("order: the section numbers are stated as unchanged", "§3 is still Signature Offer and §4 is still Positioning & Messaging" in road
          and "## 3. Signature Offer" in tpl and "## 4. Positioning & Messaging" in tpl and tpl.index("## 3. Signature Offer") < tpl.index("## 4. Positioning & Messaging"))
    check("order: by hand, the navigator sends a member with an avatar to positioning before the offer",
          "Ideal Client Avatar (§2), then Positioning & Messaging (§4), then Signature Offer (§3)" in nav and "is sent to Positioning & Messaging, not to Signature Offer" in nav
          and "Say **'Help me position my business'** to start." in nav)
    check("positioning: §4 update writes both fields", "market sophistication (stage and evidence), the belief to move" in pos)
    check("reference: five stages and five starting points", all(f"| {n} |" in ref for n in "12345") and all(
        x in ref for x in ("Unaware", "Problem-aware", "Solution-aware", "Product-aware", "Most aware")))
    check("reference: a judgement from evidence, not a measurement", "not measurements" in ref and "evidence" in ref)
    check("reference: no competitor page is described from memory", "from memory" in ref)
    check("reference: a stage never justifies a bigger claim", "more specific, not more inflated" in ref)
    check("reference: no percentages or invented figures", "%" not in ref)
    copy = rd("skills/buildroom-copy-engine/SKILL.md")
    check("copy engine: the fact sheet reads both fields and falls back to §2", "§4 market sophistication" in copy and "§4 belief to move" in copy
          and "§2's awareness stage" in copy)
    ads = rd("skills/buildroom-ad-studio/SKILL.md") + rd("skills/buildroom-ad-studio/references/concept-matrix.md")
    check("ad studio: sophistication sets the hook", "market sophistication" in ads and "The stage never changes a claim" in ads)
    lc = rd("skills/buildroom-lead-capture/SKILL.md")
    kb = rd("skills/buildroom-lead-capture/references/knowledge-base.md")
    ph0 = lc.split("### Phase 0")[1].split("### Phase 1")[0]
    check("lead capture: Phase 0 reads the §2 awareness stage and §4 belief to move", "§2 *Awareness stage*" in ph0 and "§4 *Belief to move*" in ph0
          and "ICA awareness stage (§2)" in ph0)
    check("lead capture: an empty stage gets one question or the Ideal Client Avatar session, never a block",
          "Where do most of your buyers start:" in ph0 and "Ideal Client Avatar" in ph0 and "Never block on it" in ph0)
    check("lead capture: the headline, the lead magnet and the thank-you next step fit the stage",
          "Fit with the awareness stage" in lc.split("### Phase 1")[1].split("### Phase 2a")[0]
          and "Fit every option to the awareness stage" in lc.split("### Phase 2 ")[1].split("### Phase 3")[0]
          and "fitted to the awareness stage" in lc.split("### Phase 3")[1].split("### Phase 4")[0])
    match = kb.split("MATCH THE AWARENESS STAGE:")[1].split("ONE PAGE PER SOURCE:")[0] if "MATCH THE AWARENESS STAGE:" in kb else ""
    check("lead capture: the knowledge base credits Schwartz and covers all five stages",
          "Eugene Schwartz" in match and all(x in match for x in ("UNAWARE", "PROBLEM-AWARE", "SOLUTION-AWARE", "PRODUCT-AWARE", "MOST AWARE"))
          and all(x in match for x in ("Headline:", "Lead magnet:", "Thank-you next step:")) and not any(c in match for c in "\u2013\u2014"))
    check("spec: the two fields are recorded under version 1.11", "*Market sophistication* and *Belief to move*" in rd("BUSINESS-FILE-SPEC.md"))
    check("viewer: the sample file carries the fields", "**Market sophistication**" in rd("rollout/Business_File_Viewer.html"))
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
