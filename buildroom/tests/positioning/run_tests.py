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
    quality_pass(rd)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")


def quality_pass(rd):
    """The 2026-12-19 quality pass: a useful draft fast, corrected guidance, and no program calendar."""
    import re
    skills = ROOT / "skills"

    # ---- Copy Engine: the draft comes first
    copy = rd("skills/buildroom-copy-engine/SKILL.md")
    ph0 = copy.split("### Phase 0")[1].split("### Phase 1")[0]
    ph1 = copy.split("### Phase 1")[1].split("### Phase 2")[0]
    check("copy engine: at most two questions, and only when the draft cannot be written without them",
          "Ask at most two questions, and only if the draft cannot be written without them" in ph0 and "one question at a time, only what no section answers" not in copy)
    check("copy engine: the reply after the confirm holds the three-line plan and the full draft, with no yes asked in between",
          "The reply after the member confirms (or answers the last question) holds the whole first deliverable" in ph1 and "**The plan, three lines.**" in ph1
          and "**The full draft**" in ph1 and 'No "shall I go ahead?"' in ph1 and "get a yes before drafting" not in copy)
    check("copy engine: revisions are an optional follow-on that stops after two rounds",
          "### Phase 3 — Optional revisions (a follow-on)" in copy and "**Stop after two rounds:**" in copy and "Iterate until it's ready to ship" not in copy)
    done = copy.split("## When the Session Is Complete")[1]
    check("copy engine: the finished point is the draft with its notes, and the report says so",
          "That is the reply that delivers the draft and its notes." in done and "`finished` there, with the step `draft`" in done and "change neither" in done)
    check("copy engine: composites are not written, even with a label",
          "**No composites:**" in copy and "A composite keeps its" not in copy and "composite result based on typical client outcomes" not in copy)
    ch = rd("skills/buildroom-copy-engine/references/channel-rules.md")
    check("copy engine: the channel rules are in the foundation list and cover email, phone pages and single ads",
          "references/channel-rules.md" in copy.split("## Prerequisites")[0] and "**Subject and preview, as a pair.**" in ch
          and "**Write the first screen on a phone first.**" in ch and "[first phone screen ends here]" in ch and "**Personal attributes.**" in ch
          and "Business owners over 45 who are tired of chasing leads" in ch.split("## 4.")[1] and "all fail" in ch)
    src = ch.split("## Sources")[1]
    check("copy engine: the email, ad-policy and endorsement facts carry their sources in the reference, not in the copy",
          all(u in src for u in ("https://support.google.com/mail/answer/81126", "https://support.google.com/mail/answer/14229414",
                                 "https://senders.yahooinc.com/best-practices", "https://transparency.meta.com/policies/ad-standards/objectionable-content/privacy-violations-personal-attributes/",
                                 "https://www.law.cornell.edu/cfr/text/16/255.2", "https://www.law.cornell.edu/cfr/text/16/465.2", "https://www.law.cornell.edu/cfr/text/16/233.1"))
          and "http" not in ch.split("## Sources")[0] and not re.search("[\u2013\u2014]", ch))
    hal = sorted(skills.glob("*/references/halbert-writing-system.md"))
    h = hal[0].read_text(encoding="utf-8") if hal else ""
    check("halbert: every copy is the same file", len(hal) >= 10 and len({p.read_bytes() for p in hal}) == 1, len(hal))
    check("halbert: no example models invented proof or an age call-out",
          not any(x in h for x in ("97%", "$47,000", "over 45", "between 45 and 65", "$127,843", "2,347", "$2.3M", "7 new clients", "45-65", "Brian Kurtz says")))
    check("halbert: the 4 U's are credited to Masterson and Bonner (AWAI), not to Halbert, with the source",
          "not Halbert's own: it comes from Michael Masterson and Bill Bonner" in h and "https://www.awai.com/2001/06/a-review-of-the-4-us/" in h)
    check("halbert: no composite clients, and a dollar value needs a real basis",
          "No composites:" in h and "has actually sold that piece on its own at that price" in h and 'Total the value: "That\'s a total value of $X,XXX"' not in h)
    check("kern: the invented statistic is gone from every copy",
          all("437,892" not in p.read_text(encoding="utf-8") for p in skills.glob("*/references/kern-framework.md")))

    # ---- Signature Offer: a one-page draft right after intake
    off = rd("skills/buildroom-signature-offer/SKILL.md")
    ops = rd("skills/buildroom-signature-offer/references/prompt-system.md")
    okb = rd("skills/buildroom-signature-offer/references/knowledge-base.md")
    check("signature offer: the one-page draft arrives by the member's third reply when §1 and §2 are filled",
          "**When the file has §1 and §2, the one-page draft arrives by the member's third reply**" in off and "### Phase 1 — The one-page offer draft" in off
          and "PROMPT 1 · THE ONE-PAGE OFFER DRAFT (right after intake)" in ops and "keep\ngoing: don't stop to ask" in ops)
    check("signature offer: the five gated walls are cut, with the extras on request",
          not any(x in ops for x in ("every single reason", "10 OUTCOME PROMISE VARIATIONS", "Design 3 tiers", "Design 3 guarantee options", "Write 3 versions:"))
          and "Tiers only if I ask" in ops and "More versions only if I ask" in ops and "only if I ask." in ops.split("PROMPT 6")[1])
    check("signature offer: Prospect Theory was 1979 and Kahneman's Nobel 2002",
          "Nobel Prize 1979" not in okb and "Kahneman's Nobel Prize in Economic Sciences came in 2002" in okb and "https://www.nobelprize.org/prizes/economic-sciences/2002/press-release/" in okb)
    check("signature offer: a pricier tier is anchoring; a decoy is an option nobody should prefer",
          "decoy effect in action" not in ops and "THE DECOY EFFECT (Ariely" not in okb and "(decoy effect in action)" not in ops
          and "that is anchoring. A decoy is an option nobody should\nprefer; never design one." in ops and "ANCHORING WITH A HIGHER TIER (not a decoy)" in okb
          and "Huber, Payne & Puto" in okb and "decoy effect" not in off)
    check("signature offer: no unsourced research or 'proven' claims, and the invented case study is gone",
          not any(x in okb for x in ("Hormozi's research", "Counter-intuitive but proven", "The proven template", "CASE STUDY 3: The Decoy Effect", "Setsail")))
    check("signature offer: no invented client result, and no dollar value per deliverable without a real basis",
          "a real result (or realistic result)" not in ops and "[name] went from" not in ops and "Perceived standalone value ($)" not in ops
          and "Write a dollar figure only with that basis" in ops and "16 CFR Part 233" in okb and "https://www.law.cornell.edu/cfr/text/16/233.1" in okb)
    check("signature offer: delivery economics are checked against the income goal",
          "PROMPT 2 · DELIVERY ECONOMICS" in ops and "THE INCOME CHECK" in ops and "§26 *Goals*" in off and "never pad the value stack instead" in off
          and "DELIVERY ECONOMICS (five numbers, before the price is final)" in okb)
    check("signature offer: a first offer is usually one offer; tiers are optional",
          "A first offer is usually one offer; tiers only on request." in off and "A first offer is usually one offer at one price." in okb)
    check("signature offer: real buyers test it before §3 is complete, and until then it is provisional",
          "### Phase 3 — Test with real buyers" in off and "§3 is marked `complete` only after the test" in off and "Until then §3 is `provisional`" in off
          and "PROMPT 7 · TEST IT WITH REAL BUYERS" in ops and "**Coming back with buyer results.**" in off)
    check("signature offer: the finished point is the document and the file update",
          "`finished` there, with the step `offer`" in off and "with the step `draft`" in off)

    # ---- Positioning & Messaging: Moore's template, evidence first, a few taglines, the sales story
    pos = rd("skills/buildroom-positioning-messaging/SKILL.md")
    pps = rd("skills/buildroom-positioning-messaging/references/prompt-system.md")
    pkb = rd("skills/buildroom-positioning-messaging/references/knowledge-base.md")
    check("positioning: the statement is Geoffrey Moore's template, with its Unlike clause, and no longer called Dunford's format",
          "Dunford format" not in pps + pkb + pos and "Geoffrey Moore's template, from Crossing the Chasm" in pps
          and "Unlike [the primary competitive alternative, from Component 1],\nwe [the primary differentiation]." in pps
          and "Never drop the \"Unlike\" line" in pps and "Unlike\n[the primary competitive alternative], we [the primary differentiation]." in pkb
          and 'its "Unlike [the competitive alternative]" clause' in pos)
    check("positioning: it starts from what the best clients compared the member with and why they chose them",
          "**Start from evidence, not first instinct.**" in pos and "what their best clients compared them with and why they chose them" in pos
          and "the vault step" in pos and "WHAT MY BEST CLIENTS COMPARED ME WITH, AND WHY THEY CHOSE ME:" in pps
          and "Understand the customers who\n  love your product" in pkb)
    check("positioning: a few taglines, not fifteen",
          "15 options" not in pps and "15 tagline" not in pos and "THE TAGLINE (3 options, one from each angle):" in pps and "three tagline candidates" in pos)
    check("positioning: the Bible carries a sales-call story built from the positioning",
          "PART B — THE SALES-CALL STORY" in pps and "11. Sales-Call Story" in pps and "LEVEL 6 — THE SALES-CALL STORY" in pkb and "sales-call story" in pos
          and "Never describe a competitor's offer from memory." in pps)
    check("positioning: the honesty rules stay", "Never describe a competitor's page from memory" in pos and "never present a `[hypothesis]` line as something a client said" in pos
          and "`finished` there, with the step `bible`" in pos)

    # ---- the program calendar is gone
    core = ("buildroom-copy-engine", "buildroom-signature-offer", "buildroom-positioning-messaging")
    shared = ("business-file-protocol.md", "business-file-template.md")
    left = [f"{p.relative_to(skills)}" for s in core for p in sorted((skills / s).rglob("*.md"))
            if p.name not in shared and re.search(r"\bWeeks? [0-9]|\bWEEKS? [0-9]", p.read_text(encoding="utf-8"))]
    check("calendar: no numbered week is left in the three reworked sessions", not left, left)
    cal = re.compile(r"April, Week|\b(?:APR|SEP|AUTOMATION) WEEK \d|Funnels Month \| Week|FUNNELS MONTH · WEEK|Wednesday's (?:Build )?[Ss]ession|Build Session"
                     r"|loaded into Claude Cowork|Paste this into Claude Cowork|STEP[12]_(?:Prompt_System|Knowledge_Base)\.txt|MONTH'S PAYOFF|month's payoff"
                     r"|Operations month|Obsidian KB month|Next month builds|rest of the year|from Week \d|Week \d builds|\(Week \d\)|in Weeks \d-\d|Weeks \d-\d of")
    skip = ("buildroom-os", "buildroom-discovery-engine")       # kept by another change; their own suites cover them
    real = {"buildroom-funnel-map/references/prompt-system.md",  # the member's own four-week build plan ("Week 1 (this week)")
            "buildroom-obsidian/references/obsidian-guide.md"}   # dated notes on when a method was taught, with line references
    hits = [f"{p.relative_to(skills)}: {m.group(0)}" for p in sorted(skills.rglob("*.md")) if p.parts[len(skills.parts)] not in skip and p.name not in shared
            and p.relative_to(skills).as_posix() not in real for m in [cal.search(p.read_text(encoding="utf-8"))] if m]
    check("calendar: no prompt, knowledge base or session in any other tool still runs on program weeks", not hits, hits[:6])
    # ---- proof: Offer Page Copy and the Proof Engine never write a composite or invented testimonial, quote, result or case
    PH = "[Client result goes here: get permission first]"
    opc, opp = rd("skills/buildroom-offer-page-copy/SKILL.md"), rd("skills/buildroom-offer-page-copy/references/prompt-system.md")
    pe, pep, peb = rd("skills/buildroom-proof-engine/SKILL.md"), rd("skills/buildroom-proof-engine/references/proof-playbook.md"), rd("skills/buildroom-proof-engine/references/proof-bank.md")
    offer_proof = opc + opp
    check("offer page: no composite or labeled illustration is allowed anywhere in the session or its prompts",
          "composite result based on typical client outcomes" not in offer_proof and "Composites exist" not in offer_proof and "composites labeled" not in offer_proof
          and "describe a realistic, representative result" not in offer_proof and "Paraphrase their experience" not in offer_proof)
    check("offer page: a missing result is the marked placeholder, in the session, the input template and the proof prompt",
          PH in opc.split("### Phases 1")[1].split("### Phase 6")[0] and PH in opc.split("## What This Skill Does NOT Do")[1]
          and PH in opp.split("SOCIAL PROOF YOU HAVE:")[1].split("YOUR CREDIBILITY ANCHOR:")[0] and PH in opp.split("PROMPT 4")[1].split("PROMPT 5")[0])
    p4 = opp.split("PROMPT 4")[1].split("PROMPT 5")[0]
    check("offer page: what a client said is their own words with permission, results are never called typical without numbers, and no invented figure models the credibility line",
          "Their own words, exactly as they said or wrote them" in p4 and "Never call a result typical unless I have the numbers to show it." in p4
          and "Frame the results below as typical" not in p4 and "47" not in p4 and "with my real numbers only" in p4)
    check("proof engine: no composite origin, no labeled composite, and the placeholder where a story is missing",
          "**X** not used." in pep and "No composites, labelled or not." in pep and "Composites (X)" not in pep and "Composites are always labelled" not in pep
          and "composite result based on typical client outcomes" not in pe + pep + peb and PH in pep and PH in peb and PH in pe
          and "(A, B, D, E, H, R, U; never X)" in pe and "# A B D E H R U" in peb and "generic or composite proof block" not in pe + pep)
    check("proof engine: it never writes a testimonial, quote, result or case nobody gave",
          "any testimonial, quote, result or case nobody gave, labeled or not" in pe.split("## What This Skill Does NOT Do")[1])
    tpl_proof = [l for l in rd("templates/BUILDROOM_BUSINESS_FILE.md").splitlines() if "Proof assets used" in l]
    check("template: the offer page's proof line no longer invites composites", tpl_proof == ["- **Proof assets used (real results and testimonials, with permission; placeholders marked):**"], tpl_proof)
    check("proof: no long dashes in the lines that changed", not re.search("[\u2013\u2014]", PH + "".join(tpl_proof) + p4.split("[SECTION: TRANSFORMATION PROOF BLOCKS]")[1].split("[SECTION: YOUR CREDIBILITY]")[0]))
    lc = rd("skills/buildroom-lead-capture/references/prompt-system.md")
    check("calendar: Lead Capture names the sessions it builds on", "You built the funnel (the Funnel Map session)." in lc
          and "You built the follow-up automation (the Decision Machine session)." in lc and "BUILD ROOM · AI MOMENTUM LABS · LEAD CAPTURE · STEP 2 OF 2" in lc)
    ica = rd("skills/buildroom-ideal-client-avatar/references/prompt-system.md")
    check("calendar: the avatar session hands on by session name", "Next comes the Positioning & Messaging session." in ica and "Wednesday" not in ica)
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
