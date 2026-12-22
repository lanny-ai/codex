#!/usr/bin/env python3
"""Event Launcher pages: the launch at a glance, and the run sheet to host from.

Usage
    launch_page.py plan --launch launches/<slug> [--business "Name"] [--headline "..."] [--lede "..."] [--date YYYY-MM-DD] [--out FILE.html]
        The dates that matter with today marked, what this list usually brings against the goal, what holds the gate, and what
        goes out next. Read from plan.json and, when it is there, tracker.json. Writes Launch Plan.html in the launch folder.
    launch_page.py room --launch launches/<slug> [--day N] [--business "Name"] [--headline "..."] [--lede "..."] [--out FILE.html]
        One live day from runsheet.json: big start times, what is on now and what is next by the room's own clock, every link,
        and a list to tick for each role. Made to be read in a dark room and on a phone. Writes Run Sheet Day N.html.

Both take --language en|es. They read the launch's own files and change none of them. A headline in the builder's own words is
better than the one worked out here; pass it with --headline. Needs launch_plan.py, launch_tracker.py, run_sheet.py and
show_page.py beside it. Standard library only; Python 3.9 or later.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, datetime as dt, json, re  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

T = {"en": dict(tool="Event Launcher", h_far="{t} is {d}. Next: {n}, {when}.", h_reach="Your list can carry this. Day 1 is {d}.", h_not="This list usually brings {a}. Your goal is {b}.", h_after="The event is over. Next: {n}, {when}.", h_end="Every date on this plan has passed.", buyer="one buyer", buyers="about {n} buyers", nobody="no buyers", goal1="one", l_not="A typical list of {l} does not reach {b} by itself. Bring in partners, add ads, take more time, or lower the goal.",
                l_ok="The next date below is the one that matters. Everything after it waits for that.", key="Only the dates that decide things. The full calendar is in calendar.md.", gate_go="Ready: GO", gate_hold="{n} open before {w}", fun="What a list this size usually brings", fun_i="Typical numbers for this kind of event, not a promise. Your goal needs {r} people to register.",
                st=("On your list", "Register", "Come live on Day 1", "There for the offer", "Buy"), gate="Still open before {w}", gate_i="{a} of {b} are passed. Say \"is my launch ready\" and we go through them one at a time.", item="What", state="Where it stands", opn="Open", failed="Failed", old="Passed too early, check again", none_held="Nothing holds this stage.", nxt="Going out next", dates="The dates that decide it", day="Day", what="What", note="Good to know", goal="Goal", buyers_l="buyers", regs="Registered so far", need="to register", est="to reach the goal",
                stage={"pre_invite": "the first email goes out", "day_before": "Day 1", "close_morning": "the offer is made", "cart": "the last emails go out"}, room="Day {n} starts at {s} and ends at {e}.", roomw="{t} starts at {s} and ends at {e}.", rl="Tap a start time when that part begins. The rest of the times move with you.", ofd="Day {n} of {m}", bad="{n} checks to fix", bad1="One check to fix", roles={"host": "Host", "moderator": "Moderator", "tech": "Tech", "closer": "Closer"}, does="Who does what", does_i="Each list is in clock order.", fix="Fix before the doors open", again="Links to keep open", tabs="Open each one in its own tab before people arrive.", nolink="No link yet"),
     "es": dict(tool="Lanzador de eventos", h_far="{t} es el {d}. Sigue: {n}, {when}.", h_reach="Tu lista alcanza. El día 1 es el {d}.", h_not="Esta lista suele traer {a}. Tu meta es {b}.", h_after="El evento ya pasó. Sigue: {n}, {when}.", h_end="Todas las fechas de este plan ya pasaron.", buyer="un comprador", buyers="unos {n} compradores", nobody="ningún comprador", goal1="uno", l_not="Una lista típica de {l} no llega sola a {b}. Suma socios, agrega anuncios, toma más tiempo o baja la meta.",
                l_ok="La próxima fecha de abajo es la que importa. Lo demás espera a esa.", key="Solo las fechas que deciden algo. El calendario completo está en calendar.md.", gate_go="Listo: ADELANTE", gate_hold="{n} pendientes antes de {w}", fun="Lo que suele traer una lista de este tamaño", fun_i="Números típicos de este tipo de evento, no una promesa. Tu meta necesita {r} personas registradas.",
                st=("En tu lista", "Se registran", "Vienen en vivo el día 1", "Están en la oferta", "Compran"), gate="Pendiente antes de {w}", gate_i="{a} de {b} ya pasaron. Di \"¿está listo mi lanzamiento?\" y los vemos uno por uno.", item="Qué", state="Cómo va", opn="Pendiente", failed="No pasó", old="Pasó muy temprano, revísalo otra vez", none_held="Nada detiene esta etapa.", nxt="Lo que sale después", dates="Las fechas que lo deciden", day="Día", what="Qué", note="Conviene saber", goal="Meta", buyers_l="compradores", regs="Registrados hasta hoy", need="por registrar", est="para llegar a la meta",
                stage={"pre_invite": "el primer correo", "day_before": "el día 1", "close_morning": "la oferta", "cart": "los últimos correos"}, room="El día {n} empieza a las {s} y termina a las {e}.", roomw="{t} empieza a las {s} y termina a las {e}.", rl="Toca la hora cuando empiece cada parte. Las demás horas se mueven contigo.", ofd="Día {n} de {m}", bad="{n} revisiones por arreglar", bad1="Una revisión por arreglar", roles={"host": "Anfitrión", "moderator": "Moderador", "tech": "Técnico", "closer": "Cierre"}, does="Quién hace qué", does_i="Cada lista va en orden de hora.", fix="Arregla esto antes de abrir", again="Enlaces que debes tener abiertos", tabs="Abre cada uno en su pestaña antes de que llegue la gente.", nolink="Sin enlace")}
KEYS = ("decide", "gate_pre_invite", "belief_1", "invite_1", "gate_day_before", "day1", "cart_close", "followup_end", "debrief")
MAX_LINE = 236


def stop(msg):
    print("STOP  " + msg)
    raise SystemExit(1)


def mods():
    try:
        import launch_tracker, run_sheet, show_page
        return launch_tracker, run_sheet, show_page
    except ImportError as e:
        stop(f"{e.name}.py has to be in the same folder as this script. Save it there from this session's files, then run this again.")


def read(p, lt):
    if lt.vault_blocked(p, work=True):
        stop(f"{p} is off limits: VAULT.md says never to read it, or it is a shortcut. Nothing was read.")
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        return d if isinstance(d, dict) else stop(f"{p} does not hold what this page needs.")
    except (ValueError, UnicodeError) as e:
        stop(f"{p} could not be read ({e}).")
    except OSError:
        return None


def plan(a, lt, sp, today):
    t, folder = T[a.language], Path(a.launch)
    d = read(folder / "plan.json", lt)
    if not d:
        stop(f"there is no plan.json in {folder}. The plan comes first: \"plan my launch.\"")
    tr = read(folder / "tracker.json", lt) or {}
    math, tl = d.get("math") or {}, d.get("timeline") or {}
    ms = [m for m in tl.get("milestones") or [] if sp.to_day(m.get("date"))]
    if not ms:
        stop("plan.json has no dates yet. Run launch_plan.py timeline with the event date first.")
    clean = lambda s: re.sub(r"\s*[\u2013\u2014]\s*", " to ", re.sub(r"(?<=\d)[\u2013\u2014](?=\d)", " to ", str(s or "")))
    strip = lambda s: re.sub(r"\s*\((?:before|24 hours|three sends|unique)[^)]*\)", "", clean(s)).replace("Gate: pre_invite", "Launch check, before any email").replace("Gate: day_before", "Launch check, the day before").replace("Gate: close_morning", "Launch check, close morning").replace("Gate: cart", "Launch check, last emails")
    last = max(int(tl.get("days") or 1), 1)
    pick = [m for m in ms if m["id"] in KEYS or m["id"] == f"day{last}"]
    ahead = [m for m in ms if sp.to_day(m["date"]) >= today]
    nxt = next((m for m in ahead if m in pick), ahead[0] if ahead else None)
    day1 = sp.to_day(tl.get("event_date")) or sp.to_day(next(m["date"] for m in ms))
    seen, steps = set(), []
    for m in pick:
        n = strip(m["title"])
        if (m["date"], n) not in seen:
            seen.add((m["date"], n))
            steps.append({"name": n[:118], "on": m["date"]})
    exp, need, goal = (math.get("typical") or {}).get("expected_from_list") or {}, (math.get("typical") or {}).get("needed_for_goal") or {}, (math.get("goal") or {}).get("buyers")
    size = (math.get("inputs") or {}).get("list_size")
    got = round(exp["buyers"]) if exp.get("buyers") is not None else None
    when = lambda m: sp.when(m["date"], a.language)
    lede = t["l_ok"]
    if not nxt:
        head, tone = t["h_end"], "calm"
    elif today > (sp.to_day(tl.get("final_day")) or day1):
        head, tone = t["h_after"].format(n=strip(nxt["title"]), when=when(nxt)), "calm"
    elif goal and got is not None and got < goal:
        head = t["h_not"].format(a=t["nobody"] if not got else t["buyer"] if got == 1 else t["buyers"].format(n=got), b=t["goal1"] if goal == 1 else sp.num(goal))
        lede, tone = t["l_not"].format(l=sp.num(size), b=sp.num(goal)), "warn"
    elif goal and got is not None:
        head, tone = t["h_reach"].format(d=sp.when(day1, a.language)), "good"
    else:
        head, tone = t["h_far"].format(t="Day 1" if a.language == "en" else "El día 1", d=sp.when(day1, a.language), n=strip(nxt["title"]), when=when(nxt)), "calm"
    secs, status, figs, fun = [], "", [], None
    if goal:
        figs.append({"label": t["goal"], "value": sp.num(goal), "note": t["buyers_l"]})
    if need.get("registrants"):
        figs.append({"label": t["need"][0].upper() + t["need"][1:], "value": sp.num(need["registrants"]), "note": t["est"]})
    if tr.get("registrations"):
        figs.append({"label": t["regs"], "value": lt.total_regs(tr)})
    chain = [size, exp.get("registrants"), (exp.get("day_live") or [None])[0], exp.get("present_at_close"), exp.get("buyers")]
    if all(isinstance(x, (int, float)) for x in chain):
        c = [round(x) for x in chain]
        c = [min(c[:i + 1]) for i in range(len(c))]
        b = {"block": "funnel", "title": t["fun"], "intro": t["fun_i"].format(r=sp.num(need.get("registrants", 0))), "stages": [dict({"name": n, "count": v}, **({"exact": round(x, 3)} if v == round(x) != x else {})) for n, v, x in zip(t["st"], c, chain)]}
        if c[-1] > 0:
            b["try"] = True
        fun = b
    if tr.get("gate"):
        g = lt.gate_view(tr, today.isoformat(), str(folder / "tracker.json"))
        s = g["next_stage"]
        if s is None:
            status = t["gate_go"]
        else:
            v = lt.stage_view(tr, s, today.isoformat(), str(folder / "tracker.json"))
            held = [x for x in v["items"] if x["critical"] and not x["ok_for_stage"]]
            crit = [x for x in v["items"] if x["critical"]]
            status = t["gate_hold"].format(n=len(held), w=t["stage"][s])
            say = lambda x: t["failed"] if x["status"] == "fail" else t["old"] if x["status"] == "pass" else ""
            if held:
                secs.append({"block": "text", "title": t["gate"].format(w=t["stage"][s]), "intro": t["gate_i"].format(a=len(crit) - len(held), b=len(crit)), "text": "\n".join(f"- {re.sub(chr(92) + 'bna' + chr(92) + 'b', 'not needed', clean(x['check']))}." + (f" **{say(x)}.**" if say(x) else "") for x in held)})
    soon = [m for m in ahead if m["kind"] in ("send", "event")][:8]
    if soon:
        secs.append({"block": "table", "title": t["nxt"], "columns": [t["day"], t["what"]], "rows": [[when(m), strip(m["title"])] for m in soon]})
    known = {m["id"]: strip(m["title"]) for m in ms}

    def words_of(w):
        """A planner's warning in the owner's words: names for codes, and dates the way people write them."""
        w = re.sub(r"\b[a-z]+(?:_[a-z0-9]+)+\b|\bprework\b", lambda m: known.get(m.group(0), m.group(0)), clean(w))
        return re.sub(r"\b(?:Mon |Tue |Wed |Thu |Fri |Sat |Sun )?(20\d\d-\d\d-\d\d)\b", lambda m: sp.when(m.group(1), a.language) if sp.to_day(m.group(1)) else m.group(0), w)
    warn = [words_of(w) for w in (tl.get("warnings") or [])][:6]
    if warn:
        secs.append({"block": "text", "title": t["note"], "text": "\n".join(f"- {w[0].upper()}{w[1:]}" for w in warn)})
    title = a.business or tr.get("name") or folder.name
    dates = {"block": "path", "steps": steps[:30], "key": t["key"]}
    if fun and head.split()[0] in (t["h_not"].split()[0], t["h_reach"].split()[0]) and today < day1:             # the picture has to show what the headline says
        pic, key = {k: v for k, v in fun.items() if k not in ("title", "intro")}, fun["intro"]
        secs.insert(0, dict(dates, title=t["dates"]))
        pic["key"] = key
    else:
        pic = dates
        secs += [fun] if fun and today < day1 else []
    return dict({"tool": t["tool"], "business": title[:90], "language": a.language, "date": today.isoformat(), "headline": a.headline or head, "lede": a.lede or lede, "tone": tone, "figures": figs[:3], "picture": pic, "sections": secs}, **({"status": status} if status else {})), "Launch Plan.html"


def room(a, lt, rs, sp, today):
    t, folder = T[a.language], Path(a.launch)
    spec = read(folder / "runsheet.json", lt)
    if not spec:
        stop(f"there is no runsheet.json in {folder}. Write the run sheet first: \"run sheet for day 1.\"")
    if not isinstance(spec.get("days"), list) or not spec["days"]:
        stop("runsheet.json has no days in it.")
    days = rs.resolve(spec)
    n = a.day or next((d["n"] for d in days if d["date"] >= today), days[-1]["n"])
    if not 1 <= n <= len(days):
        stop(f"there is no day {n}. This run sheet has {len(days)}.")
    d, links, roles = days[n - 1], rs.norm_links(spec), spec.get("roles") or {}
    plan_ = read(folder / "plan.json", lt)
    checks = rs.run_checks(spec, days, None)
    about = lambda c: re.findall(r"\bday (\d+)", c["detail"], re.I)
    held = [c for c in checks if c["level"] == "must" and not c["ok"] and (not about(c) or str(n) in about(c))]           # another day's trouble belongs on that day's page
    start = d["t0"] - dt.timedelta(minutes=d["lobby"])
    parts, tidy = [], lambda s: re.sub(r"\s*[\u2013\u2014]\s*", ", ", re.sub(r"(?<=\d)[\u2013\u2014](?=\d)", " to ", str(s)))
    for s in d["segments"]:
        who = roles.get(s["owner"].lower()) if s["owner"].lower() in rs.ROLES else s["owner"]
        got = [(x, rs.link_value(x, links)) for x in s["links"]]
        good = [{"label": x.replace("_", " ")[:78] if x != u else u[:78], "url": u} for x, u in got if u and re.match(r"(?i)https?://", u)]
        note = "\n".join(x for x in (tidy(s["notes"])[:430], ", ".join(f"{x.replace('_', ' ')}: {t['nolink']}" for x, u in got if not (u and re.match(r"(?i)https?://", u)))) if x)
        parts.append(dict({"min": s["min"], "name": (tidy(s["title"]) or s["kind"])[:138], "kind": s["kind"]}, **({"who": str(who)[:78]} if who and not rs.blank(who) else {}), **({"note": note} if note else {}), **({"links": good[:8]} if good else {})))
    hm = lambda m: sp.HOUR(int(m[:2]) * 60 + int(m[3:5]))
    groups = []
    for r, xs in rs.checklists(spec, days, rs.deadline_text(spec, None, plan_)).items():
        name = lambda x: re.sub(r"\b(" + "|".join(map(re.escape, sorted(links, key=len, reverse=True))) + r")\b(?=[:, ])(?! until)", lambda m: m.group(0).replace("_", " "), x) if links else x
        mine = [tidy(re.sub(r"\b([01]\d|2[0-3]):[0-5]\d\b", lambda m: hm(m.group(0)), name(x[len(f"Day {n} "):]))) for x in xs if x.startswith(f"Day {n} ") and not any(f" {q['title']} ({q['kind']}, until " in x for q in d["segments"])]
        if mine:
            nm = roles.get(r)
            cut = lambda x: (x, "") if len(x) <= MAX_LINE else (x[:x.rfind(" ", 0, MAX_LINE)], x[x.rfind(" ", 0, MAX_LINE) + 1:][:298])
            groups.append({"name": t["roles"].get(r, r) + (f", {nm}" if nm and not rs.blank(nm) else ""), "items": [dict({"do": cut(x)[0]}, **({"note": cut(x)[1]} if cut(x)[1] else {})) for x in mine[:60]]})
    secs = []
    if held:
        secs.append({"block": "text", "title": t["fix"], "text": "\n".join(f"- {c['detail'][:1].upper()}{tidy(c['detail'][1:])}" for c in held)})
    if groups:
        secs.append({"block": "checklist", "title": t["does"], "intro": t["does_i"], "groups": groups})
    if links:
        open_ = [{"label": k.replace("_", " ")[:118], "url": v["url"]} for k, v in links.items() if re.match(r"(?i)https?://", v["url"]) and len(v["url"]) <= 600]
        none = [k.replace("_", " ") for k, v in links.items() if not re.match(r"(?i)https?://", v["url"])]
        secs.append({"block": "text", "title": t["again"], "text": "\n\n".join(x for x in (t["tabs"] if open_ else "", f'**{t["nolink"]}:** {", ".join(none)}' if none else "") if x), "links": open_[:20]})
    end = start + dt.timedelta(minutes=sum(p["min"] for p in parts))
    said = (t["roomw"].format(t=(d["webinar"] if isinstance(d["webinar"], str) else spec.get("title", ""))[:80], s=hm(d["t0"].strftime("%H:%M")), e=hm(end.strftime("%H:%M"))) if len(days) == 1 and spec.get("title") else t["room"].format(n=n, s=hm(d["t0"].strftime("%H:%M")), e=hm(end.strftime("%H:%M"))))
    chip = ". ".join(x for x in (t["ofd"].format(n=n, m=len(days)) if len(days) > 1 else "", (t["bad1"] if len(held) == 1 else t["bad"].format(n=len(held))) if held else "") if x)
    return dict({"tool": t["tool"], "business": (a.business or spec.get("title") or folder.name)[:90], "language": a.language, "date": d["date"].isoformat(), "headline": a.headline or said, "lede": a.lede or t["rl"], "tone": "warn" if held else "calm",
                 "picture": dict({"block": "clock", "start": start.strftime("%H:%M"), "date": d["date"].isoformat(), "parts": parts}, **({"tz": d["tz"]} if d["tz"] else {})), "sections": secs}, **({"status": chip} if chip else {})), f"Run Sheet Day {n}.html"


def main(argv=None):
    for x in (sys.stdout, sys.stderr):
        if hasattr(x, "reconfigure"):
            x.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("plan", "room"):
        q = sub.add_parser(n)
        q.add_argument("--launch", required=True)
        for f in ("--business", "--headline", "--lede", "--date", "--out"):
            q.add_argument(f)
        q.add_argument("--language", choices=("en", "es"), default="en")
        if n == "room":
            q.add_argument("--day", type=int)
    a = ap.parse_args(argv)
    lt, rs, sp = mods()
    today = sp.to_day(a.date) or dt.date.today()
    d, name = plan(a, lt, sp, today) if a.cmd == "plan" else room(a, lt, rs, sp, today)
    fix, _ = sp.check(d)
    if fix:
        stop("the launch files hold something this page cannot show: " + "; ".join(fix))
    out = Path(a.out) if a.out else Path(a.launch) / name
    if lt.vault_blocked(out, writing=True, work=True):
        stop(f"{out} is in a place VAULT.md keeps closed. Nothing was written.")
    out.write_text(sp.build(d), encoding="utf-8")
    print(f"Page made: {out}\nHeadline: {d['headline']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
