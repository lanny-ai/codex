#!/usr/bin/env python3
"""Your business on one page: the page a builder gets at the end of their first session.

  onepage.py check LEDGER.json [--words WORDS.json] [--business-file FILE] [--lang es]
  onepage.py build LEDGER.json OUT.html [--words WORDS.json] [--business-file FILE] [--next "sentence to say next"] [--why "what that session does, in plain words"] [--lang es]

The page shows what the builder said, in their own words, from the ledger's builder and Studio File findings.
Nothing found on a page or in a file, and nothing guessed, is shown as theirs.

WORDS.json is optional: three ways to say what they do, written by the session from the builder's words only.
  {"sentence": "...", "paragraph": "...", "bio": "..."}
They are shown as drafted, never as the builder's words, and are refused if they carry a number the builder
did not give (in digits or in words), a claim about them they did not make (certified, insured, trusted, best),
a guarantee or a promise of an outcome, or a line the builder retired. A bio is refused unless
the builder has given their background or their story.

--lang es writes the page in Spanish, for a builder who speaks Spanish, and makes the check also read Spanish numbers,
claims and promises. The builder's own words are shown as they gave them, in either language.

One self-contained file. It works offline and prints cleanly. Standard library only.
"""
import html, importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("discover_helper", HERE / "discover.py")
dz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dz)
E = html.escape

FIGURE = re.compile(r"[$€£]\s?\d[\d,.]*|\d[\d,.]*\s?(?:%|percent\b|per cent\b)|\b\d+(?:\.\d+)?x\b|\b\d[\d,]*\b", re.I)
PROMISE = re.compile(r"\b(guarantee[ds]?|money[- ]back|refund(s|ed)?|or (you|they) pay nothing|or it'?s free|or your money|risk[- ]free|pay nothing|(do not|don'?t|won'?t) pay|giv(e|es|ing) (you )?back|(fee|money|payment) (is |will be )?returned|every penny|i promise|we promise|doubl(e|ed|es|ing)(?![- ]?(check|book|click|sided))|tripl(e|ed|es|ing))\b", re.I)
NUMBER_WORD = re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|fortnight|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|"
                         r"millions?|dozens?|decades?|several|countless|many years)\b", re.I)
# Words that claim something about the builder. A draft may use one only if the builder used it.
CLAIM_WORD = re.compile(r"\b(certified|licen[cs]ed|insured|bonded|accredited|award[- ]?winning|awards?|trusted|best|leading|top|expert|experts|premier|number one|#1|"
                        r"renowned|proven|world[- ]class|experienced|qualified|specialists?|professional|years of experience|results)\b", re.I)
LIMITS = {"sentence": 220, "paragraph": 700, "bio": 600}
LABELS = {"sentence": ("In one sentence", "For when someone asks what you do."),
          "paragraph": ("In one paragraph", "For a flyer, a card or a note to a new client."),
          "bio": ("A short bio", "For a profile or anywhere someone asks about you.")}
HEAD = ("1.what_i_do", "1.who_i_serve", "1.core_result")
# The same checks for a draft written in Spanish (--lang es). They are added to the English ones, never in place of them.
NUMBER_WORD_ES = re.compile(r"\b(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|"
                            r"cien|cientos|mil|miles|millones?|docenas?|d[eé]cadas?|varios|varias|incontables|muchos a[nñ]os)\b", re.I)
CLAIM_WORD_ES = re.compile(r"\b(certificad[oa]s?|licenciad[oa]s?|asegurad[oa]s?|acreditad[oa]s?|premiad[oa]s?|premios?|confiables?|de confianza|mejor(es)?|l[ií]der(es)?|"
                           r"expert[oa]s?|especialistas?|profesional(es)?|comprobad[oa]s?|de clase mundial|n[uú]mero uno|experimentad[oa]s?|calificad[oa]s?|"
                           r"a[nñ]os de experiencia|resultados)\b", re.I)
PROMISE_ES = re.compile(r"\b(garant[ií]as?|garantizad[oa]s?|garantiz\w*|reembolso\w*|devoluci[oó]n|te devuelvo|le devolvemos|te devolvemos|sin riesgo|no pagas|"
                        r"no paga nada|te lo prometo|prometo|prometemos|duplica\w*|triplica\w*)\b", re.I)
COMMON_ES = set("""para personas persona cuando donde porque sobre todos todas cada desde hasta entre durante mientras tambien siempre nunca nuestro nuestra
nuestros nuestras ellos ellas usted ustedes trabajo trabaja trabajar negocio negocios hacer hacen tiene tienen tengo puedo puede pueden quiero quieren
necesitan necesita alguien mucho mucha muchos muchas otro otra otros otras mismo misma tiempo meses semana semanas ayudo ayuda ayudar ayudamos
cliente clientes llamar llama dueños dueñas gente""".split())
# Everything the page says, in English and in Spanish. The builder's own words are never translated.
PAGE = {
    "en": {"lang": "en", "title": "{name} on one page", "eyebrow": "AI Momentum Studio · Your business on one page", "h1": "{name},<br><em>in your own words.</em>",
           "cover": "The boxes are what you said or confirmed, in your words. Anything written for you is marked as a draft.", "asof": " As of {date}.",
           "head": {"1.what_i_do": "What I do", "1.who_i_serve": "Who it is for", "1.core_result": "What they get"},
           "count": {1: "One way", 2: "Two ways", 3: "Three ways"}, "ways": "{count} to say what you do",
           "drafts": "Written only from what you told me. They are drafts: change anything that does not sound like you.",
           "nobio": " A short bio comes later, once you have said something about your background.",
           "tag": "Drafted for you", "copy": "Copy", "copied": "Copied", "mine": " (my wording; you said it looks right)", "none": "None",
           "titles": {"Your offer": "What you sell", "Your client": "Who you sell to", "You and your business": "You and your business"},
           "comes": "What comes next", "told": "You have told me {n} things about your business so far. That is enough to start. ",
           "next_works": "The next build works out {what}.", "later": "Later sessions fill in the rest, one piece at a time.", "and": " and ",
           "you": {"2.profile": "who your best client is", "2.pains": "what they struggle with", "2.dream": "what they want", "2.objections": "why they hesitate"},
           "todo": "What to do next", "step": "One step. Start a new conversation with Claude and say this:", "print": "Print or save as PDF",
           "foot": "AI Momentum Studio, from AI Momentum Labs. This page is a file on your own computer. Nothing on it was published or sent, and nothing on it promises results."},
    "es": {"lang": "es", "title": "{name} en una página", "eyebrow": "AI Momentum Studio · Tu negocio en una página", "h1": "{name},<br><em>con tus propias palabras.</em>",
           "cover": "Los recuadros son lo que dijiste o confirmaste, con tus palabras. Todo lo que se escribió para ti está marcado como borrador.", "asof": " Al {date}.",
           "head": {"1.what_i_do": "Lo que hago", "1.who_i_serve": "Para quién es", "1.core_result": "Lo que obtienen"},
           "count": {1: "Una forma", 2: "Dos formas", 3: "Tres formas"}, "ways": "{count} de decir a qué te dedicas",
           "drafts": "Escritas solo a partir de lo que me dijiste. Son borradores: cambia todo lo que no suene a ti.",
           "nobio": " Una biografía corta vendrá después, cuando hayas contado algo de tu experiencia.",
           "tag": "Redactado para ti", "copy": "Copiar", "copied": "Copiado", "mine": " (mis palabras; dijiste que está bien)", "none": "Ninguna",
           "titles": {"Your offer": "Lo que vendes", "Your client": "A quién le vendes", "You and your business": "Tú y tu negocio"},
           "comes": "Lo que sigue", "told": "Hasta ahora me has contado {n} cosas sobre tu negocio. Es suficiente para empezar. ",
           "next_works": "La próxima sesión define {what}.", "later": "Las siguientes sesiones completan el resto, una parte a la vez.", "and": " y ",
           "you": {"2.profile": "quién es tu mejor cliente", "2.pains": "lo que les cuesta", "2.dream": "lo que quieren", "2.objections": "por qué dudan"},
           "todo": "Qué hacer ahora", "step": "Un paso. Empieza una conversación nueva con Claude y di esto:", "print": "Imprimir o guardar como PDF",
           "foot": "AI Momentum Studio, de AI Momentum Labs. Esta página es un archivo en tu propia computadora. Nada de lo que contiene se publicó ni se envió, y nada promete resultados."},
}
LABELS_ES = {"sentence": ("En una frase", "Para cuando alguien te pregunta a qué te dedicas."),
             "paragraph": ("En un párrafo", "Para un folleto, una tarjeta o una nota a un cliente nuevo."),
             "bio": ("Una biografía corta", "Para un perfil o donde alguien pregunte por ti.")}
PLAIN_ES = {"3.deliverables": "Lo que recibe un cliente", "2.pains": "Lo que les cuesta", "2.profile": "Mi mejor cliente", "2.dream": "Lo que quieren",
            "2.trigger": "Lo que los hace actuar", "2.objections": "Por qué dudan", "2.negative": "A quién no atiendo", "3.structure": "Cómo funciona el trabajo",
            "1.price": "Precio", "1.booking": "Cómo se agenda o se compra", "x.credentials": "Mi experiencia", "x.story": "Por qué empecé", "1.lead_sources": "Cómo me encuentran",
            "3.promise": "Mi promesa", "4.alternative": "Qué harían sin mí", "3.typical_result": "Un resultado típico", "3.offer_name": "Mi oferta", "1.tools": "Herramientas",
            "3.guarantee": "Garantía"}
# The ledger's labels are written for the session. These are written for the builder.
PLAIN = {"3.deliverables": "What a client receives", "2.pains": "What they struggle with", "2.profile": "My best client", "2.dream": "What they want",
         "2.trigger": "What makes them act", "2.objections": "Why they hesitate", "2.negative": "Who I turn away", "3.structure": "How the work runs",
         "1.price": "Price", "1.booking": "How someone books", "x.credentials": "My background", "x.story": "Why I started", "1.lead_sources": "How people find me",
         "3.promise": "My promise", "4.alternative": "What they would do without me", "3.typical_result": "A typical result", "3.offer_name": "My offer", "1.tools": "Tools"}


def label(key, lang="en"):
    if lang == "es" and key in PLAIN_ES:
        return PLAIN_ES[key]
    return PLAIN.get(key, dz.FIELD[key][2])


def own(d, key):
    return [f for f in dz.by_field(d).get(key, []) if dz.kind(f) in dz.OWN and not f.get("stale")]


def said(d):
    """Everything the builder has said, as one text, for checking that a draft adds no number of its own."""
    return " ".join(str(f.get("value", "")) + " " + str(f.get("quote", "")) for fs in dz.by_field(d).values() for f in fs if dz.kind(f) in dz.OWN and not f.get("stale"))


COMMON = set("""about after again against also always been before being between both could does doing down during each every from have here into just more most much
only other over same should some such than that their them then there these they this those through under until very were what when where which while will with
would your yours mine myself work works working help helps helping make makes made give gives take takes come comes goes going know knows knowing need needs
like want wants people person someone anyone everyone thing things time times month months week weeks year years today each call called business""".split())


def unfamiliar(d, words, lang="en"):
    """Words in a draft that appear in nothing the builder said. Not a refusal: a list for the session to justify, one by one."""
    stem = lambda w: re.sub(r"(ings?|ed|es|s|e|ly)$", "", w) if len(w) > 5 else w  # noqa: E731
    theirs = {stem(w) for w in re.findall(r"[a-z]{5,}", (said(d) + " " + str(d.get("subject", "")) + " " + str(d.get("owner", ""))).lower())}
    out = {}
    for k, v in (words or {}).items():
        common = COMMON | (COMMON_ES if lang == "es" else set())
        new = sorted({w for w in re.findall(r"[a-z]{5,}", str(v).lower()) if w not in common and stem(w) not in theirs})
        if new:
            out[k] = new
    return out


def word_problems(d, words, retired=(), lang="en"):
    out = []
    if not isinstance(words, dict):
        return ['the words file must be an object: {"sentence": ..., "paragraph": ..., "bio": ...}']
    known = {re.sub(r"[\s,]", "", m).lower().rstrip(".") for m in FIGURE.findall(said(d))}
    for k, v in words.items():
        if k not in LIMITS:
            out.append(f"{k}: not one of sentence, paragraph, bio")
            continue
        v = str(v).strip()
        if not v:
            out.append(f"{k}: empty. Leave it out instead")
            continue
        if len(v) > LIMITS[k]:
            out.append(f"{k}: {len(v)} characters; keep it under {LIMITS[k]}")
        new = sorted({m for m in FIGURE.findall(v) if re.sub(r"[\s,]", "", m).lower().rstrip(".") not in known})
        if new:
            out.append(f"{k}: carries a number the builder did not give ({', '.join(new)})")
        theirs = said(d).lower()
        nw = sorted({m.group(0).lower() for m in NUMBER_WORD.finditer(v) if m.group(0).lower() not in theirs})
        if nw:
            out.append(f"{k}: carries a number or amount the builder did not give ({', '.join(nw)})")
        cw = sorted({m.group(0).lower() for m in CLAIM_WORD.finditer(v) if m.group(0).lower() not in theirs})
        if cw:
            out.append(f"{k}: makes a claim the builder did not make ({', '.join(cw)}). Use their words, or leave it out")
        if lang == "es":
            nw = sorted({m.group(0).lower() for m in NUMBER_WORD_ES.finditer(v) if m.group(0).lower() not in theirs})
            if nw:
                out.append(f"{k}: carries a number or amount the builder did not give ({', '.join(nw)})")
            cw = sorted({m.group(0).lower() for m in CLAIM_WORD_ES.finditer(v) if m.group(0).lower() not in theirs})
            if cw:
                out.append(f"{k}: makes a claim the builder did not make ({', '.join(cw)}). Use their words, or leave it out")
        if PROMISE.search(v) or (lang == "es" and PROMISE_ES.search(v)):
            out.append(f"{k}: reads as a guarantee or a promise of an outcome. That is the builder's to write")
        if re.search(r"[\"“][^\"”]{12,}[\"”]", v):
            out.append(f"{k}: no quotation marks. Nobody's words are quoted here")
        if "[" in v or "{{" in v:
            out.append(f"{k}: still carries a blank to fill. Write it without, or leave it out")
        for line in retired:
            if dz.norm(line) and dz.norm(line) in dz.norm(v):
                out.append(f"{k}: carries a retired line (“{line}”)")
    # Something read on their site that they never confirmed is not theirs, however true it looks.
    stem = lambda w: re.sub(r"(ings?|ed|es|s|e|ly)$", "", w) if len(w) > 5 else w  # noqa: E731
    mine = {stem(w) for w in re.findall(r"[a-z]{5,}", (said(d) + " " + str(d.get("subject", "")) + " " + str(d.get("owner", ""))).lower())}
    for f in d["findings"]:
        if not (isinstance(f, dict) and dz.kind(f) in ("web", "file")) or f.get("retired"):
            continue
        marks = {stem(w) for w in re.findall(r"[a-z]{5,}", str(f.get("value", "")).lower()) if w not in COMMON} - mine
        for k, v in words.items():
            hit = sorted(marks & {stem(w) for w in re.findall(r"[a-z]{5,}", str(v).lower())})
            if k in LIMITS and len(hit) >= 2:
                out.append(f"{k}: uses something read on their site or in a file that they did not confirm ({', '.join(hit)}). Ask them, or leave it out")
    if "bio" in words and not (own(d, "x.credentials") or own(d, "x.story")):
        out.append("bio: the builder has not given their background or their story, so there is nothing to write a bio from")
    if words and not all(own(d, k) for k in HEAD):
        out.append("words: what they do, who they serve and the result must all be the builder's own word first")
    return out


CSS = """
:root{--navy:#0b1020;--ink:#0f1424;--ink2:#2b3247;--mute:#667089;--line:#e2e6ef;--panel:#f5f6fa;--gold1:#ffe7a3;--gold2:#ffb547;--orange:#f97316;--cyan:#4fe3ff;--amber:#92400e;--amberbg:#fff1d6;
--sans:"Inter","SF Pro Text",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;--display:"Inter Tight","SF Pro Display",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;--serif:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--panel);color:var(--ink);font:18px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
.wrap{max-width:980px;margin:0 auto;padding:0 24px}
:focus-visible{outline:3px solid var(--cyan);outline-offset:2px}
.cover{position:relative;overflow:hidden;background:var(--navy);color:#fff;padding:60px 0 52px}
.cover:before{content:"";position:absolute;inset:0;background:radial-gradient(900px 520px at 88% -8%,rgba(249,115,22,.36),transparent 62%),radial-gradient(760px 520px at -6% 108%,rgba(79,227,255,.16),transparent 60%)}
.cover>*{position:relative}
.eyebrow{font:700 13px/1 var(--sans);letter-spacing:.2em;text-transform:uppercase;color:var(--gold2)}
h1{font:800 clamp(36px,6vw,66px)/1.03 var(--display);letter-spacing:-.03em;margin:16px 0 14px}
h1 em{font-style:normal;background:linear-gradient(180deg,var(--gold1),var(--gold2) 50%,var(--orange));-webkit-background-clip:text;background-clip:text;color:transparent}
.cover p{font-size:clamp(18px,2.1vw,21px);color:#cdd4ea;max-width:680px;margin:0}
.edge{height:6px;background:linear-gradient(90deg,var(--orange),var(--gold2),var(--gold1))}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:-34px;position:relative}
.big{background:#fff;border:1px solid var(--line);border-radius:18px;padding:22px 24px;box-shadow:0 14px 34px rgba(11,16,32,.10)}
.big .k,.k{font:700 12.5px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.big p{font:500 21px/1.4 var(--serif);margin:12px 0 0;color:var(--ink)}
section{padding:44px 0 0}
h2{font:800 clamp(26px,3.6vw,36px)/1.1 var(--display);letter-spacing:-.02em;margin:0 0 6px}
.sub{color:var(--mute);margin:0 0 20px;font-size:17px;max-width:700px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px}
.card p{margin:10px 0 0}.card ul{margin:10px 0 0;padding-left:20px}.card li{margin:4px 0}
.say3{display:grid;gap:16px}
.way{background:#fff;border:1px solid var(--line);border-left:6px solid var(--gold2);border-radius:16px;padding:20px 24px}
.way .t{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.way h3{font:800 20px/1.2 var(--display);margin:0}
.tag{font:700 11.5px/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;padding:5px 8px;border-radius:999px;color:var(--amber);background:var(--amberbg)}
.way .for{color:var(--mute);font-size:15.5px;margin:4px 0 0}
.way p.w{font:500 20px/1.5 var(--serif);margin:12px 0 0}
.copy,.btn{appearance:none;cursor:pointer;border:1px solid #d8deee;background:linear-gradient(180deg,#f8f9fd,#eef1f9);border-radius:10px;padding:9px 14px;font:600 15px/1 var(--sans);color:var(--navy);margin-top:14px;min-height:40px}
.open{background:#fff;border:1px dashed #c9d0e2;border-radius:16px;padding:20px 22px;color:var(--ink2)}
.next{background:var(--navy);color:#fff;border-radius:18px;padding:26px 28px}
.next h2{color:#fff}.next p{color:#cdd4ea;margin:6px 0 0}
.phrase{display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-top:16px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:12px 16px;font:600 19px/1.3 var(--sans)}
.phrase .copy{margin:0}
.meter{height:10px;border-radius:999px;background:#e2e6ef;overflow:hidden;margin:12px 0 8px}.meter i{display:block;height:100%;background:linear-gradient(90deg,var(--orange),var(--gold2))}
footer{color:var(--mute);font-size:15px;padding:40px 0 56px}
@media(max-width:760px){.trio,.grid{grid-template-columns:1fr}.trio{margin-top:-22px}body{font-size:17px}}
@media print{body{background:#fff;font-size:11pt}.cover{-webkit-print-color-adjust:exact;print-color-adjust:exact}.noprint,.copy{display:none}.card,.way,.big{break-inside:avoid;box-shadow:none}section{padding-top:22px}}
"""
JS = """
document.querySelectorAll("[data-copy]").forEach(function(b){b.addEventListener("click",function(){var t=document.getElementById(b.getAttribute("data-copy")).textContent;
navigator.clipboard.writeText(t).then(function(){var o=b.textContent;b.textContent="Copied";setTimeout(function(){b.textContent=o},1500)})})});
var p=document.getElementById("print");if(p)p.addEventListener("click",function(){window.print()});
"""


def build(d, words=None, next_phrase="", why="", lang="en"):
    t = PAGE["es" if lang == "es" else "en"]
    labels = LABELS_ES if lang == "es" else LABELS
    name = str(d.get("subject") or ("Tu negocio" if lang == "es" else "Your business"))
    o = [f'<!doctype html><html lang="{t["lang"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(t["title"].format(name=name))}</title><style>{CSS}</style></head><body>']
    o.append(f'<header class="cover"><div class="wrap"><div class="eyebrow">{E(t["eyebrow"])}</div><h1>{t["h1"].format(name=E(name))}</h1>'
             f'<p>{E(t["cover"])}{E(t["asof"].format(date=str(d["date"]))) if d.get("date") else ""}</p></div></header><div class="edge"></div><main class="wrap">')
    head = [(t["head"][k], dz.best(own(d, k))["value"]) for k in HEAD if own(d, k)]
    if head:
        o.append('<div class="trio">' + "".join(f'<div class="big"><div class="k">{E(l)}</div><p>{E(str(v))}</p></div>' for l, v in head) + '</div>')
    if words:
        n = sum(1 for k in ("sentence", "paragraph", "bio") if words.get(k))
        count = t["count"].get(n, "Formas" if lang == "es" else "Ways")
        o.append(f'<section><h2>{E(t["ways"].format(count=count))}</h2><p class="sub">{E(t["drafts"])}'
                 + ("" if words.get("bio") else E(t["nobio"])) + '</p><div class="say3">')
        for k in ("sentence", "paragraph", "bio"):
            if words.get(k):
                o.append(f'<div class="way"><div class="t"><h3>{E(labels[k][0])}</h3><span class="tag">{E(t["tag"])}</span></div><p class="for">{E(labels[k][1])}</p>'
                         f'<p class="w" id="w-{k}">{E(str(words[k]).strip())}</p><button class="copy" type="button" data-copy="w-{k}">{E(t["copy"])}</button></div>')
        o.append('</div></section>')
    shown = set(HEAD)
    for title, keys in dz.INTERVIEW:
        cards = []
        for key in keys:
            if key in HEAD:
                continue
            fs = own(d, key)
            if not fs:
                continue
            shown.add(key)
            mine = lambda f: t["mine"] if f.get("guess_ok") else ""  # noqa: E731
            vals = list(dict.fromkeys((t["none"] if f.get("absent") else str(f["value"])) + mine(f) for f in (fs if dz.FIELD[key][4] else [dz.best(fs)])))
            body = f"<p>{E(vals[0])}</p>" if len(vals) == 1 else "<ul>" + "".join(f"<li>{E(v)}</li>" for v in vals) + "</ul>"
            cards.append(f'<div class="card"><div class="k">{E(label(key, lang))}</div>{body}</div>')
        if cards:
            o.append(f'<section><h2>{E(t["titles"].get(title, title))}</h2><div class="grid">{"".join(cards)}</div></section>')
    # Not a list of homework and not a grade: the few things the next build works out, leaving out anything they chose to skip.
    skipped = set(d.get("skipped") or [])
    coming = [t["you"][k] for k in t["you"] if k not in shown and k not in skipped]
    answered = len(shown)
    o.append(f'<section><h2>{E(t["comes"])}</h2><div class="open">' + E(t["told"].format(n=answered))
             + (E(t["next_works"].format(what=", ".join(coming[:-1]) + t["and"] + coming[-1])) if len(coming) >= 2 else E(t["later"])) + '</div></section>')
    if next_phrase:
        o.append(f'<section><div class="next"><h2>{E(t["todo"])}</h2><p>{E(t["step"])}</p><div class="phrase"><span id="nx">{E(next_phrase)}</span>'
                 f'<button class="copy noprint" type="button" data-copy="nx">{E(t["copy"])}</button></div>' + (f'<p style="margin-top:14px">{E(why)}</p>' if why else "") + '</div></section>')
    o.append(f'<section class="noprint"><button class="btn" id="print" type="button">{E(t["print"])}</button></section>')
    o.append(f'</main><footer class="wrap">{E(t["foot"])}</footer><script>{JS.replace("Copied", t["copied"])}</script></body></html>')
    return "".join(o)


def main():
    a = sys.argv[1:]
    opt = {}
    for flag in ("--words", "--business-file", "--next", "--why", "--lang"):
        if flag in a:
            k = a.index(flag)
            if k + 1 >= len(a):
                sys.exit(__doc__)
            opt[flag] = a[k + 1]
            del a[k:k + 2]
    if len(a) < 2 or a[0] not in ("check", "build") or (a[0] == "build" and len(a) != 3):
        sys.exit(__doc__)
    lang = opt.get("--lang", "en")
    if lang not in ("en", "es"):
        sys.exit("--lang is en or es")
    d = dz.load(a[1])
    retired = dz.retired_lines(opt["--business-file"]) if opt.get("--business-file") else []
    # A line the builder retired in this very session is in the ledger before any Studio File exists.
    retired += [str(f.get("quote") or f.get("value")) for f in d["findings"] if isinstance(f, dict) and f.get("retired") and (f.get("quote") or f.get("value"))]
    probs = [f"ledger: {p}" for p in dz.problems(d, retired)]
    words = None
    if opt.get("--words"):
        try:
            words = json.loads(Path(opt["--words"]).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            sys.exit(f"Cannot read the words file: {e}")
        probs += word_problems(d, words, retired, lang)
    if not any(own(d, k) for k in HEAD):
        probs.append("nothing here is the builder's own word yet. Ask the first questions before building a page")
    if a[0] == "check" or probs:
        for p in probs:
            print("FIX  " + p)
        for k, new in (unfamiliar(d, words, lang).items() if words else ()):
            print(f"LOOK  {k}: these words are in nothing the builder said: {', '.join(new)}. Keep each only if it adds no fact, credential or claim of its own")
        if a[0] == "check":
            print(f"{len(probs)} to fix." + (" A clean check is not proof: it reads for numbers, claims and promises, not for meaning." if not probs else ""))
        sys.exit(1 if probs else 0)
    out = Path(a[2])
    if out.suffix.lower() != ".html":
        sys.exit("The output file must end in .html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(d, words, opt.get("--next", ""), opt.get("--why", ""), lang), encoding="utf-8")
    print(f"Wrote {out}. Tell the builder to open it by double-clicking the file; it opens in their web browser.")


if __name__ == "__main__":
    main()
