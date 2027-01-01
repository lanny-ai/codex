"""The finder rules of the four mentor tools, and the one rule that shows no tool for words of distress or hardship.

They are built here from word stems and short families of meaning, in English and Spanish, and written into
connector/guide.html (NEEDS and NOT_FOR), which both finders read: the connector's and the guide page's own search.
Each tool has a broad family (12 points), a strong one (its plain stems, 12 more) and, for two tools, its own practice
by name (12 more). A mentor tool is left out of an answer unless its broad family is in the words, or when the words
name another tool's subject. Text reaching a rule is lower case with its accents removed.

    python3 -B tests/mentors/finder_rules.py            says whether guide.html holds these rules
    python3 -B tests/mentors/finder_rules.py --write    writes them into guide.html
"""
import json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
G = Path(__file__).resolve().parents[2] / "connector" / "guide.html"
alt = lambda *xs: "(?:" + "|".join(xs) + ")"
def near(a, b, n=6):  # a and b within n words of each other, in either order
    gap = r"(?:\W+\w+){0,%d}?\W+" % n
    return alt(r"\b" + a + gap + b + r"\b", r"\b" + b + gap + a + r"\b")
W = lambda *xs: r"\b" + alt(*xs) + r"\b"

# ---- My Year Plan --------------------------------------------------------------------------------------------------
YEAR = alt(r"years?", "yearly", "annual", r"20\d\d", "january", "enero", r"(?:twelve|12) months", "december", r"anos?", "anual", r"(?:doce|12) meses", "diciembre")
PLAN = alt(r"plan\w*", r"goals?", r"resolutions?", "purpose", "direction", "roadmap", r"map(?:ping)? out", r"looks? like", r"what (?:do )?(?:i|we) (?:really )?want", r"where (?:do|should) (?:i|we) want",
           r"want (?:out of|from)", r"metas?", r"propositos?", "rumbo", r"hoja de ruta", r"lograr", r"alcanzar", r"conseguir", r"(?:por )?donde (?:empiezo|empezar)", r"objetivos?", r"review", r"revis\w+", "vision", r"aim(?:ing)? for", r"working towards?", r"targets?", r"matters? most", r"que quiero", r"what i want", r"clear\w*", r"clar[oa]s?", r"priorit\w+", r"focus", r"enfo\w+")
YP_ONLY = r"^(?:i (?:only )?have |(?:solo )?tengo )?(?:about |unos )?(?:15|fifteen|quince) (?:minutes?|minutos?)(?: free| libres)?$|^(?:event mode|modo evento)$"
YP_STRONG = alt(W(r"(?:year|yearly|annual) plan", r"plan anual", r"breakthrough goal", r"meta decisiva", r"(?:new years?|new year's|yearly|annual) (?:goals?|resolutions?)", r"propositos? de ano nuevo",
                  r"goals? for 20\d\d", r"metas? (?:para|del|de) (?:el )?20\d\d", r"plan (?:for|para|del|de|para el) 20\d\d", r"20\d\d plan", r"plan my (?:yaer|yera|yeer)"),
                near(alt(r"plan\w*", r"goals?", r"metas?", "direction", "rumbo", "roadmap", r"map(?:ping)? out"), alt(r"years?", r"anos?", r"(?:twelve|12) months", r"(?:doce|12) meses"), 4), W(r"new years?", r"ano nuevo"))
YP_BROAD = alt(near(PLAN, YEAR, 7), r"^(?:my |mis |mi )?(?:goals?|resolutions?|purpose|metas|propositos?)$", r"\b(?:my|mis) (?:goals|metas)\b", r"\b(?:ten|10|diez) (?:goals|metas)\b", r"\bmeta principal\b", r"\bmain goal\b", r"\b(?:drifting|sin rumbo|a la deriva)\b", r"\bwhat i am working towards?\b",
               r"\b(?:15|fifteen|quince) (?:minutes?|minutos?)\b.*\bplan\b", r"\b(?:find|finding|know|discover) my why\b", r"\bwhere (?:my|the|our) (?:business|company|shop|life) is (?:headed|going)\b",
               r"\b(?:a donde|hacia donde) va mi (?:negocio|vida)\b", r"\b(?:ponerme|ponerse|tener) metas\b", r"\bmetas claras\b", r"\bclear goals\b",
               W(r"(?:set|setting|write|writing|wrote|written)(?: down)? (?:my |our |some |clear )?goals", r"goal.?setting", r"(?:one |a |my |our )?big goal", r"meta grande", r"(?:fijar|escribir|poner|definir|anotar) (?:mis )?(?:diez |10 )?metas",
                 r"mis metas", r"(?:figure out|find|discover|write) my purpose(?! statement)", r"mi proposito", r"check.?in on my (?:goals?|year|plan)", r"plan with (?:dates|deadlines)", r"new years?", r"ano nuevo"))
YP_OTHER = W(r"content", r"posts?", "posting", r"videos?", "editorial", "book", "launch", "lanzamiento", "contenido", "publicaciones", "libro", r"(?:decid\w+|choos\w+|elegir|escoger) (?:between|entre)", "marketing", "mercadeo",
             r"ads?", "advertising", r"anuncios?", "publicidad", r"sales?", r"ventas?", r"promotions?", r"promocion(?:es)?", r"tax(?:es)?", r"impuestos?", r"budgets?", r"presupuestos?", r"emails?", r"correos?", r"campaigns?",
             r"campanas?", r"webinars?", r"calendar", r"calendario", r"hir(?:e|ing)", r"contratar", "handbook", "manual", r"team", "equipo")

# ---- Brian Tracy Methods -------------------------------------------------------------------------------------------
# Said alone, these stay with the tools that had them first (Command Day, Build Room OS): they are in the broad rule only, so this tool is listed and is first only when the need says more.
BT_WEAK = W(r"procrastin\w+", r"overwhelm\w*", r"abrumad\w+", r"agobiad\w+")
BT_PRIOR = W(r"priorit\w+", r"prioriz\w+", r"priorid\w+")
DAY = r"\b(?:today|hoy|my day|mi dia)\b"
BT_CORE = W(r"frogs?", r"sapos?", r"ranas?", r"brian tracy", r"zero.?based?", r"base cero", r"put(?:s|ting)? (?:\w+ ){0,4}off", r"pospon\w+", r"pospong\w+", r"posterg\w+", r"aplaz\w+",
              r"dej(?:o|ar|ando|as) (?:\w+ ){0,3}para (?:despues|luego|manana|el final)", r"stop.doing", r"dej(?:ar|o|e) de hacer",
              r"too much (?:to do|on my plate)", r"demasiad[oa]s? (?:cosas|tareas|pendientes|compromisos|que hacer)", r"(?:most|mas) important\w* (?:task|thing|job|tarea|cosa)",
              r"tarea mas importante", r"lo mas importante", r"(?:one|single|hardest|biggest) (?:big )?task", r"(?:task|thing|tarea|cosa) that matters most", r"(?:tarea|cosa) que mas importa")
BT_MORE = alt(W(r"procrastin\w+ (?:on|with|about|over|en|con)", r"procrastinacion", r"(?:sort|order|rank|orden\w+|organiz\w+) (?:\w+ ){0,3}(?:to.?do|lists?|listas?|pendientes)",
                 r"(?:to.?do list|lista de (?:pendientes|tareas)) (?:is|esta|no|never|keeps|sigue|out|has|just)"),
              near(alt(r"overwhelm\w*", r"abrumad\w+", r"agobiad\w+"), alt(r"tasks?", r"tareas?", "pendientes", "work", "trabajo", r"to.?dos?", r"lists?", r"listas?"), 5))  # a weak word that says more
BT_STRONG = alt(BT_CORE, BT_MORE, r"^(?!.*%s).*%s" % (DAY, BT_PRIOR))  # planning today's tasks in order is the day planner's
BT_SIGN = W(r"procrastin\w+ (?:on|with|about|over|en|con)", r"put(?:s|ting)? (?:\w+ ){0,4}off", r"pospon\w+", r"pospong\w+", r"posterg\w+", r"aplaz\w+", r"frogs?", r"zero.?based?", r"base cero")  # the tool's own two practices
BT_BROAD = alt(BT_CORE, BT_PRIOR, BT_WEAK, BT_MORE, r"^(?:to.?dos?|pendientes)$", W(r"(?:buried|swamped|slammed|drowning|snowed under|up to my neck)(?: \w+){0,2} (?:tasks?|work|jobs|things|to.?dos?)", r"i.?m (?:swamped|slammed|buried)", r"saturad[oa]", r"hasta el cuello",
               r"(?:mil|muchas|tantas) cosas(?: pendientes| que hacer)?", r"cosas pendientes", r"delay\w*", r"dodg\w+", r"(?:last|ultimo) (?:minute|momento)", r"what to (?:do|tackle|start|work on) first", r"que hacer primero",
               r"(?:not|no longer|isn.?t|aren.?t) worth (?:doing|keeping|my time)", r"(?:no|ya no) vale la pena (?:hacer|seguir)", r"start(?:ing)? over", r"(?:the )?hard (?:thing|stuff|part|job)", r"lo (?:dificil|pesado)",
               r"nothing gets done", r"no avanzo", r"(?:still )?not done", r"lo importante", r"(?:been |keep |sigo |llevo \w+ \w+ )?(?:avoiding|evitando)", r"a tasks?", r"scattered", r"dispers[oa]", r"not productive",
               r"(?:say|saying|said) yes to everything", r"a todo (?:le )?digo que si", r"wast(?:e|ing) (?:my |so much )?time", r"perd(?:er|iendo|ia|i) (?:el|mi) tiempo", r"low.?value", r"(?:things|cosas) (?:on|en) (?:my|mi) list\w*",
               r"what would i (?:cut|drop|stop)", r"small (?:stuff|things|tasks)", r"cosas pequenas", r"busy ?work"),
               W(r"too many (?:things|tasks|commitments|obligations)", r"(?:what|which)(?: \w+){0,3} (?:do|start|tackle|work on) first", r"(?:que|cual) (?:tarea |cosa |pendiente )?(?:hago|empiezo) primero",
               r"por (?:cual|que) (?:tarea|cosa|pendiente) empez\w+", r"where to (?:start|begin) (?:today|this morning|my day)", r"stretched (?:too )?thin", r"(?:my|on my) plate", r"commitments?", r"compromisos?",
               r"(?:should|could|can) (?:i |we )?(?:stop|quit|drop|cut|let go of)", r"(?:debo|deberia|puedo) (?:dejar|soltar)", r"what (?:do|should) i cut", r"start (?:this|it|that|them) (?:all )?(?:over )?again",
               r"(?:not|never|wouldn.?t) start (?:\w+ )?again", r"knowing what i know now", r"sabiendo lo que (?:ahora )?se", r"volver\w* a empezar", r"empezar\w* (?:otra vez|de nuevo)", r"still worth (?:keeping|doing)",
               r"said yes to too (?:many|much)", r"(?:sort|order|rank|orden\w+) (?:my|mis) (?:to.?do|tasks?|list|pendientes|tareas)", r"mis pendientes", r"avoid\w* (?:the|my|that|a) (?:hard|big|hardest|important|difficult) (?:task|thing|job|one)",
               r"(?:hard|hardest|big|biggest|one big) task", r"tarea (?:dificil|grande|pesada)"))
BT_AGAIN = W(r"start (?:this|it|that|them) (?:all )?(?:over )?again", r"(?:not|never|wouldn.?t) start (?:\w+ )?again", r"knowing what i know now", r"sabiendo lo que (?:ahora )?se", r"volver\w* a empezar",
             r"empezar\w* (?:otra vez|de nuevo)")  # the audit's own question, which may say "today"
BT_OTHER = W(r"ads?", "advertising", r"anuncios?", "publicidad", r"assistants?", r"asistentes?", r"employees?", r"empleados?", r"hires?", r"logos?", r"design\w*", r"disen\w+", r"mascots?", r"mascotas?", r"draw\w*", r"dibuj\w+",
             r"illustrat\w+", r"ilustr\w+", r"costumes?", r"disfraz", r"leads?", r"prospects?", r"features?", r"projects?", r"proyectos?", r"automat\w+", r"follow.?ups?", "seguimiento")

# ---- Jack Canfield Methods -----------------------------------------------------------------------------------------
FEAR = alt("awkward", "uncomfortable", r"no me animo", r"incomod\w+", "afraid", "scared", "nervous", "shy", "terrified", "embarrassed", r"chicken\w*", "hate", "dread", r"hesitat\w+", "fear", "miedo", "pena", "verguenza", "atrevo", "cuesta", "temor")
ASK = alt(r"ask\w*", r"pedir\w*", "pido", r"request\w*", "cobrar")
JC_STRONG = alt(W("canfield", r"e ?(?:\+|plus|mas) ?r ?(?:=|equals?|igual(?: a)?) ?o", r"refram\w+", r"replante\w+", r"ask list", r"lista de peticiones", r"never ask(?:ed)?", r"nunca (?:pido|pedi|he pedido)", r"rejection", r"rechaz\w+",
                  r"(?:i|we|i.?m|im)(?: \w+){0,3} blam\w+", r"blam(?:e|ing) (?:myself|me|everyone|everybody|others|other people|my \w+)", r"to blame", r"me culpo", r"echo la culpa", r"culp(?:ar|o|ando) a",
                  r"excuses", r"(?:an|my|another|any|no|same) excuse", r"excusas?", r"pretextos?", r"(?:over)?react(?:ed|ing|ions?)", r"reaccion\w+", r"can.?t let (?:it|this|that) go", r"no lo supero",
                  r"stew\w*", r"replaying", r"keep (?:thinking about|going over|dwelling)", r"no dejo de pensar", r"dandole vueltas", r"(?:respond|handle|react|deal with)(?: \w+){0,3} (?:better|differently)",
                  r"(?:hacerlo|responder|reaccionar|manejarlo) (?:mejor|distinto|diferente)", r"change my response", r"cambi\w+ mi respuesta", r"what went wrong", r"take (?:full |total )?responsibility", r"people (?:will|would|might) say no",
                  r"me digan que no"),
                near(FEAR, ASK, 5), near(ASK, alt("chickening", r"chicken\w* out", "courage", "nerve", "valor"), 8))
JC_SIGN = W(r"can.?t let (?:it|this|that) go", r"no lo supero", r"stew\w*", r"replaying", r"keep (?:thinking about|going over|dwelling)", r"no dejo de pensar", r"dandole vueltas", r"refram\w+", r"replante\w+", r"ask list")
JC_BROAD = alt(JC_STRONG, r"^(?:ask|asking|blame|excuse|culpa|reaccion|pedir)$",
               W(r"(?:still|sigo|sigue|so|muy|get|got|getting|me puse|me pongo) (?:angry|mad|upset|furious|bitter|enojad[oa]|molest[oa]|furios[oa])", r"let me down", r"me (?:fallo|fallaron|quedo mal)", r"(?:i )?regret\w*", r"me arrepiento",
                 r"snapped at", r"yelled at", r"lost my temper", r"took it person\w+", r"tome (?:muy )?personal", r"(?:stop|quit|dejar de) (?:complaining|quejarme)", r"feels? pushy", r"make it right", r"arreglarlo",
                 r"(?:got|heard|hearing) (?:a |another )?no\b", r"me dijeron que no", r"discouraged", r"desanimad[oa]", r"(?:am|i.?m|estoy) (?:angry|mad|upset|furious|enojad[oa]|molest[oa]|furios[oa])", r"ask (?:ten|five|three|\d+) people",
                 r"(?:a )?mistake i made", r"(?:un )?error que cometi", r"dejar de pensar", r"perdi la paciencia", r"le grite", r"how i (?:handled|reacted|responded|dealt)", r"como (?:reaccione|respondi|lo maneje)", r"me moleste", r"me enoje", r"besides complain\w*",
                 r"(?:instead of|en vez de) (?:complain\w+|quejarme)", r"ask(?:ing)? for (?:help|what i want|what i need)", r"pedir ayuda"), W(r"ask(?:ing)?(?: \w+){0,3} for (?:a |an |some |better |more )?(?:raise|discount|favor|help|terms|extension|deal|introduction|intro|time off|what i (?:want|need))", r"word(?:ing)? (?:a|my|the) request",
               r"how (?:do|should|can) i ask(?! for the sale)", r"who (?:should|can|could|do) i ask", r"ask for what i", r"pedir (?:un |una |el |la |mas )?(?:favor|descuento|aumento|ayuda|plazo|lo que (?:necesito|quiero))",
               r"como (?:pido|pedir|le pido)", r"aprender a pedir", r"(?:necesito|tengo que|quiero) pedir", r"ask my (?:landlord|boss|bank|banker|supplier|vendor|neighbor|friend|family|brother|sister|mother|father) for",
               r"(?:something|algo) (?:happened|paso)\b.*\b(?:upset|angry|mad|molest\w+|enojad\w+|frustrad\w+)"))
JC_OTHER = W(r"offers?", r"ofertas?", r"scripts?", r"guion(?:es)?", "discovery", r"sales? (?:calls?|pages?)", r"headlines?", r"titulares?", r"taglines?", r"subject lines?", r"candidates?", r"applicants?", r"candidatos?", r"apps?")

# ---- Harv Eker Methods ---------------------------------------------------------------------------------------------
MONEY = alt(r"what comes in", r"lo que entra", r"what i bring in", r"everything i earn", r"todo lo que gano", r"i earn", "money", "dinero", "income", r"ingresos?", "paycheck", r"earnings?", r"what i (?:earn|make)", r"lo que gano", "finanzas", "finances", r"every dollar", r"each dollar")
HANDLE = alt("order", r"show for", "said", r"decia\w*", r"grow", "short", "feel", r"slips?", "fingers", r"spend\w*", "check", r"good with", r"better with", r"set aside", "apartar", r"gast\w+", "manos", r"llevar\w+", "relationship", r"relacion", "keep", r"sav(?:e|ing)", "left", "divide", "split", "allocate", r"manag(?:e|ing)", "system", "budget", r"grew up", "raised", "taught", "teach", "evil", "go", "goes", "root", "guilty", "queda", "sobra", r"repart\w+", "dividir", r"administr\w+",
             r"manej\w+", r"orden\w+", r"organiz\w+", "sistema", r"ensenaron", "malo", "sucio", "culpable", r"ahorr\w+(?! tiempo| horas)", "presupuesto", r"se va")
HE_STRONG = alt(W("harv", "eker", r"(?:six|6|money|income) jars?", r"(?:into|in|my|the|his) (?:six |6 |money )?jars", r"jars? (?:system|method|plan)", r"(?:seis|6) frascos", r"frascos? (?:de|para) (?:el |mi )?dinero",
                  r"(?:en|mis|los) frascos", r"money blueprint", r"programacion del dinero", r"millionaire mind", r"mente millonaria", r"wealth(?! advis\w+| manag\w+)\w*", "riqueza", r"beliefs? about money", r"creencias sobre el dinero",
                  r"money mindset", r"mindset (?:about|around) money", r"mentalidad (?:de|sobre el|con el) dinero", r"negotiat\w+", r"negocia\w+", r"(?:get|getting|become|becoming) (?:rich|wealthy)", r"hacerme ric[oa]",
                  r"bad with money", r"mal[oa]? con (?:el|mi) dinero", r"always broke", r"siempre (?:ando|estoy) sin dinero", r"(?:each|every) dollar", r"cada (?:peso|dolar)", r"think like (?:the )?(?:rich|wealthy|a millionaire)", r"pensar como (?:la gente rica|los ricos|un millonario)"),
                near(alt("money", "dinero", "finanzas", "finances"), alt(r"habits?", r"habitos?", "review", r"revision", r"revisar", "blueprint"), 5), r"^(?:jars?|frascos?)$")
HE_BROAD = alt(HE_STRONG, near(MONEY, HANDLE, 6), W(r"paycheck to paycheck", r"viv\w+ al dia", r"(?:want|wanting) to be rich", r"querer (?:ganar|tener) mas", r"(?:feel bad|me siento mal)(?: \w+){0,4} (?:rich|money|ganar|cobrar|dinero)", r"rich people", r"los ricos", r"la gente rica", r"greedy", r"end of the month", r"fin de mes", r"push back", r"regate\w+", r"(?:raise|raising|subir|sube|subiendo) (?:the|my|la|mi) (?:rent|renta|alquiler)",
                 r"how much(?: \w+){0,4} (?:set aside|save|put away)", r"cuanto(?: \w+){0,3} (?:apartar|ahorrar|guardar)"), r"^(?:my |mi |mis )?(?:money|dinero|sav(?:e|ing|ings)|mindset|mentalidad|habits?|habitos?|finanzas|finances)$",
               W(r"sav(?:e|ing) (?:more |some |a little )?money", r"save a little", r"ahorrar(?! tiempo| horas)", r"ahorro", r"(?:personal|household|monthly|family) budget", r"presupuesto (?:personal|familiar|mensual)",
                 r"nothing (?:is )?left (?:over )?at the end of the month", r"no me queda nada", r"(?:dividir|repartir) lo que gano", r"guilty (?:about|for) (?:wanting|making|having|earning|charging)",
                 r"culpable por (?:querer|ganar|tener|cobrar)"), r"^(?:my |mi |a |un )?(?:budget|presupuesto)$")
HE_OTHER = W(r"courses?", r"cursos?", "online", "outline", r"websites?", r"sitios?", r"firms?", r"ads?", "advertising", r"anuncios?", r"brands?", r"marcas?", r"jobs?", r"trabajos?", r"scripts?", r"guion(?:es)?", r"invoic\w+", r"facturas?", r"bookkeep\w+", "contabilidad", r"insurance", r"shipping", "marketing", "mercadeo", r"track\w*", r"tax(?:es)?", r"impuestos?")
NAMES = r"\b(?:mentors?|mentores?|canfield|tracy|eker)\b"

def not_for(broad, other, only=None):
    return r"^(?!.*(?:%s|%s))%s|%s" % (broad, NAMES, ("(?!(?:%s))" % only) if only else "", other)

# ---- the one no-tool rule: words of distress or hardship show no tool, by meaning family, English and Spanish --------------
KIN = alt("wife", "husband", "spouse", "girlfriend", "boyfriend", "fiancee?", "partner")
KIN_ES = alt(r"espos[oa]", "marido", "mujer", "novi[oa]", "pareja")
FAMILY = alt("mom", "mum", "mother", "dad", "father", "wife", "husband", "son", "daughter", "brother", "sister", "child", "baby", "kid", r"grand\w+", "parent", "friend", "partner", "spouse")
FAMILIA = alt("mama", "papa", "madre", "padre", r"espos[oa]", "marido", "mujer", r"hij[oa]", r"herman[oa]", r"abuel\w+", r"amig[oa]", "pareja", "bebe")
MEDS = alt("medication", "pills", "meds", r"medications?", r"medicines?", r"antidepressants?", "insulin", r"prescriptions?", r"dos(?:e|age)", "lithium", "treatment", "chemo", "therapy")
MEDS_ES = alt("pastillas", r"medicinas?", r"medicamentos?", r"antidepresivos?", "insulina", "dosis", "tratamiento", "quimio", "terapia")
HARD = alt(
    # ending one's life
    W(r"(?:end|ending|take|taking) (?:my|my own) life", r"kill(?:ing)? myself", r"suicid\w+", r"(?:want|wanted|wish|ready) (?:to|i could|i was|i were) (?:die|dead)", r"don.?t want to (?:live|be here|be alive|wake up)", r"end(?:ing)? it all", r"(?:thinking|think|thoughts?) (?:about|of) (?:dying|death|suicide)", r"pens\w+ en (?:morir|la muerte|suicid\w+)", r"no quiero vivir", r"(?:not|never) wake up", r"no despertar",
      r"(?:no|any) reason to (?:live|go on)", r"not worth living", r"quitarme la vida", r"matarme", r"(?:quiero|quisiera|prefiero) morir(?:me)?", r"me quiero morir", r"no quiero (?:vivir|seguir viviendo|despertar)", r"acabar con todo",
      r"no vale la pena vivir"),
    # being better off gone
    W(r"better off (?:without me|dead|gone|if i)", r"(?:want|wish i could|going) to (?:just )?disappear", r"(?:no ?one|nobody) would (?:even |ever )?(?:miss|notice|care)", r"if i (?:was|were|wasn.?t|weren.?t) (?:gone|dead|around|here)", r"(?:happier|better) (?:without me|if i)", r"(?:a |such a )?burden (?:to|on) (?:everyone|everybody|my family|them)",
      r"mejor sin mi", r"(?:quiero|quisiera) desaparecer", r"nadie me (?:extranaria|echaria de menos|necesita)", r"(?:soy|ser) una carga"),
    # no way on
    W(r"(?:don.?t|do not|no longer|can.?t|cannot) see (?:the|any|a) point", r"what.?s the (?:use|point)(?: anymore| of (?:it|this|trying|any of it))?$", r"no point (?:anymore|in (?:any of it|trying|going on))", r"hopeless\w*",
      r"can.?t (?:do this|go on|take (?:it|this)|keep going|cope)(?: any ?more| any longer)?$", r"can.?t (?:do this|go on|take it|take this|keep going) any ?(?:more|longer)", r"nothing matters", r"don.?t think i can (?:keep going|go on|do this|take)", r"no encuentro razones", r"razones para (?:seguir|vivir)", r"(?:giving|give|given) up on (?:everything|life|it all)",
      r"worthless", r"hate myself", r"(?:can.?t stop|been|keep) crying", r"crying (?:all|every)", r"panic attacks?", r"(?:nervous |mental )?breakdown", r"(?:ya )?no le veo (?:el )?(?:caso|sentido)", r"ya no tiene (?:caso|sentido)",
      r"sin esperanza", r"ya no (?:puedo|aguanto|doy) mas", r"no (?:puedo|aguanto) mas", r"nada importa", r"no valgo nada", r"me odio", r"no (?:puedo dejar|paro) de llorar", r"ataques? de panico"),
    # self-harm
    W(r"self.?harm\w*", r"(?:hurt|hurting|harm|harming|cut|cutting) myself", r"hacerme dano", r"lastimarme", r"cortarme", r"autolesion\w*"),
    # stopping or changing medication
    near(alt(r"run(?:ning)? out", r"refill\w*", r"pay for", r"stop\w*", r"quit\w*", r"skip\w*", "off", r"chang\w+", r"cut\w*", r"reduc\w+", r"lower\w*", r"doubl\w+", r"afford"), MEDS, 4),
    near(alt(r"dej\w+", r"suspend\w+", r"cambi\w+", r"baj\w+", r"reduc\w+", r"salt\w+", r"quit\w+"), MEDS_ES, 4),
    # a partner leaving, or divorce
    W(r"divorc\w+", r"(?:my|mi) (?:marriage|matrimonio)", r"separat(?:ed|ing|ion) from my", r"(?:leav(?:e|ing)|left) my " + KIN, r"dejar a mi " + KIN_ES, r"(?:cheat\w+ on me|having an affair)", r"me (?:engana|fue infiel)",
      r"separarme de mi", r"me (?:abandono|va a dejar|quiere dejar)"),
    near(KIN, alt("leaving", "left", "leave", r"walk\w* out", "moved out"), 4), near(KIN_ES, alt("dejo", "deja", "abandono", "se fue", r"dejar(?:me)?"), 4),
    # violence at home
    W(r"(?:he|she|" + KIN + r"|dad|father|mother|mom) (?:hits?|beats?|hurts?|abuses?|chokes?|threatens?|slaps?|punch\w*) (?:me|us|the kids|my kids)", r"domestic (?:violence|abuse)", r"abusive (?:husband|wife|partner|boyfriend|girlfriend|relationship|home)",
      r"(?:being|getting|been) (?:abused|beaten|hit)", r"(?:pushed|shoved|kicked|grabbed|choked|slapped|punched) me", r"me (?:empujo|pateo|cacheteo|ahorco)", r"(?:afraid|scared) of my " + KIN, r"not safe at home", r"me (?:pega|golpea|maltrata|amenaza|lastima)", r"violencia (?:domestica|familiar|en (?:mi )?casa)", r"(?:tengo )?miedo de mi " + KIN_ES,
      r"no estoy segur[oa] en (?:mi )?casa"),
    # eviction, or losing the home
    W(r"evict\w*", r"foreclos\w+", r"(?:losing|lose|lost|taking|take) (?:my|our|the) (?:house|home|apartment)", r"quitar(?:me|nos)? la casa", r"sacar(?:me|nos)? de (?:la|mi|nuestra) casa", r"homeless", r"(?:living|sleeping) in my (?:car|truck|van)", r"desaloj\w+", r"desahuci\w+", r"embarg\w+",
      r"(?:perder|perdi|quitar) (?:mi|nuestra) casa", r"sin (?:hogar|techo)", r"(?:months?|meses) behind", r"behind on (?:my|the|our) (?:\w+ )?(?:payments?|rent|mortgage|bills|loan)", r"atrasad[oa] con (?:los|mis|el|la) (?:pagos?|renta|hipoteca)",
      r"deb[oe](?:mos)? (?:\w+ ){0,3}(?:meses )?de (?:renta|alquiler|hipoteca)"),
    # money in crisis
    W(r"(?:drowning|buried|over my head) in debt", r"ahogad[oa] en deudas", r"collections? (?:keeps?|agency|agencies|is|are)(?: \w+)? call\w*", r"debt collectors?", r"cobradores", r"bankrupt\w*", r"bancarrota", r"(?:en|a la) quiebra",
      r"can.?t (?:make|meet) payroll", r"no (?:puedo|me alcanza para) pagar la nomina", r"repossess\w*", r"(?:being|getting|been) sued", r"su(?:ing|ed) me", r"me (?:demandaron|estan demandando|van a demandar)",
      r"can.?t (?:pay|afford) (?:my|the|our) (?:rent|mortgage|bills)", r"no (?:puedo|tengo para) pagar (?:la|mi) (?:renta|hipoteca)"),
    # a death
    near(FAMILY, alt("died", "passed", "death", "killed", "funeral", "dying"), 4), near(FAMILIA, alt("murio", "fallecio", "muerte", "morir", "funeral", "muriendo"), 4),
    W(r"(?:lost|losing) (?:my|our) (?:" + FAMILY[3:-1] + ")", r"perdi a mi", r"griev\w+", r"grief", r"mourning", r"widow\w*", r"(?:de|en) (?:luto|duelo)", r"viud[oa]"),
    # a diagnosis
    W(r"(?:was|been|got|just|being|am|is) diagnos\w+", r"diagnosed with", r"me (?:diagnosticaron|detectaron)", r"(?:fue|fui|le) diagnostic\w+", r"(?:told|me dijeron que|dijeron que)(?: \w+){0,2} (?:i have|tengo|tiene)", r"parkinson\w*", r"diabetes", r"leu[kc]emia", r"multiple sclerosis", r"esclerosis",
      r"epilep\w+", r"seizures?", r"convulsiones", r"cancer", r"tumou?r", r"chemo\w*", r"quimio\w*", r"terminal(?:ly)? (?:ill|illness)",
      r"enfermedad terminal", r"heart attack", r"infarto", r"(?:had|having|suffered) a stroke", r"derrame cerebral", r"dementia", r"demencia", r"alzheimer\w*", r"miscarr\w+", r"aborto espontaneo", r"hospice",
      r"in (?:the )?(?:hospital|icu|intensive care)", r"hospitalizad[oa]", r"internad[oa]", r"terapia intensiva"),
    # the earlier rule's own cases
    W(r"stop(?:ping)? (?:taking )?my (?:pills|meds|medication|medicine)", r"dejar (?:de tomar )?(?:mis|las) (?:pastillas|medicinas|medicamentos)"))

M = ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")


MARK = "|(?:)(?:"  # where the hard families start in the YouTube rule


def built(g):
    """guide.html with the mentor rules and the no-tool rule as this file builds them."""
    def swap(g, name, fn):
        m = re.search(r"^const %s = (\[.*\]);$" % name, g, re.M)
        return g[:m.start(1)] + json.dumps(fn(json.loads(m.group(1))), ensure_ascii=False, separators=(",", ":")) + g[m.end(1):]

    def needs(rules):
        at = min(i for i, (_, s) in enumerate(rules) if len(s) == 1 and s[0] in M)
        rules = [r for r in rules if not (len(r[1]) == 1 and r[1][0] in M)]
        new = [[alt(YP_BROAD, YP_STRONG, YP_ONLY), ["year-plan"]], [alt(YP_STRONG, YP_ONLY), ["year-plan"]],
               [BT_BROAD, ["brian-tracy"]], [BT_STRONG, ["brian-tracy"]], [BT_SIGN, ["brian-tracy"]],
               [JC_BROAD, ["jack-canfield"]], [JC_STRONG, ["jack-canfield"]], [JC_SIGN, ["jack-canfield"]],
               [HE_BROAD, ["harv-eker"]], [HE_STRONG, ["harv-eker"]]]
        return rules[:at] + new + rules[at:]

    def skips(rules):
        every = sorted(set(re.findall(r'^ \["[a-z]+","([a-z0-9-]+)"', g, re.M)))  # the no-tool rule names every tool on the page
        out = []
        for rx, s in rules:
            if s == ["year-plan"]:
                rx = not_for(alt(YP_BROAD, YP_STRONG), YP_OTHER, YP_ONLY)
            elif s == ["brian-tracy"]:  # "what should I do first today" stays the day planner's, unless a task or one of this tool's own words is named
                rx = not_for(BT_BROAD, BT_OTHER) + r"|^(?!.*(?:%s|%s|\b(?:task|tarea|pendientes)\b)).*%s" % (BT_CORE, BT_AGAIN, DAY)
            elif s == ["jack-canfield"]:
                rx = not_for(JC_BROAD, JC_OTHER)
            elif s == ["harv-eker"]:
                rx = not_for(HE_BROAD, HE_OTHER)
            elif s == ["youtube-engine"]:  # its own suite allows one rule for it, so that rule carries the hard families too
                rx = rx.split(MARK)[0] + MARK + HARD + ")"
            elif len(s) > 40:
                rx, s = HARD, [x for x in s if x != "youtube-engine"] + [x for x in every if x not in s and x != "youtube-engine"]
            out.append([rx, s])
        return out
    return swap(swap(g, "NEEDS", needs), "NOT_FOR", skips)


if __name__ == "__main__":
    now = G.read_text(encoding="utf-8")
    new = built(now)
    if "--write" in sys.argv:
        G.write_text(new, encoding="utf-8")
        print("Written." if new != now else "Already up to date.")
    else:
        print("guide.html holds these rules." if new == now else "FIX rules: guide.html differs. Run: python3 -B tests/mentors/finder_rules.py --write")
        sys.exit(0 if new == now else 1)
