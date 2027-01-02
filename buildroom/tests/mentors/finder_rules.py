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
           r"want (?:out of|from)", r"metas?", r"propositos?", "rumbo", r"hoja de ruta", r"lograr", r"alcanzar", r"conseguir", r"(?:por )?donde (?:empiezo|empezar)", r"objetivos?", r"review", r"revis\w+", "vision", r"aim(?:ing)? for", r"working towards?", r"targets?", r"matters? most", r"que quiero", r"what i want", r"clear\w*", r"clar[oa]s?", r"priorit\w+", r"focus", r"enfo\w+", r"como quiero", r"quiero que sea", r"donde quiero estar", r"fresh start", r"empezar bien", r"hacia donde voy")
YP_ONLY = r"^(?:i (?:only )?have |(?:solo )?tengo )?(?:about |unos )?(?:15|fifteen|quince|20|twenty|veinte) (?:minutes?|minutos?)(?: free| libres)?$|^(?:event mode|modo evento)$"
YP_STRONG = alt(W(r"(?:year|yearly|annual) plan", r"plan anual", r"breakthrough goal", r"meta decisiva", r"(?:new years?|new year's|yearly|annual) (?:goals?|resolutions?)", r"propositos? de ano nuevo",
                  r"goals? for 20\d\d", r"metas? (?:para|del|de) (?:el )?20\d\d", r"plan (?:for|para|del|de|para el) 20\d\d", r"20\d\d plan", r"plan my (?:yaer|yera|yeer)"),
                near(alt(r"plan\w*", r"goals?", r"metas?", "direction", "rumbo", "roadmap", r"map(?:ping)? out"), alt(r"years?", r"anos?", r"(?:twelve|12) months", r"(?:doce|12) meses"), 4), W(r"new years?", r"ano nuevo"))
YP_BROAD = alt(near(PLAN, YEAR, 7), r"^(?:my |mis |mi )?(?:goals?|resolutions?|purpose|metas|propositos?)$", r"\b(?:my|mis) (?:goals|metas)\b", r"\b(?:ten|10|diez) (?:goals|metas)\b", r"\bmeta principal\b", r"\bmain goal\b", r"\b(?:drifting|sin rumbo|a la deriva)\b", r"\bwhat i am working towards?\b",
               r"\b(?:15|fifteen|quince|20|twenty|veinte) (?:minutes?|minutos?)\b.*\bplan\b", r"\b(?:15|fifteen|quince|20|twenty|veinte).(?:minutes?|minutos?) version\b", r"\bversion de (?:15|quince) minutos\b", r"\b(?:mak\w+|made|keep|kept|break\w*|broke|dropp?\w*|abandon\w+) (?:\w+ ){0,2}(?:resolutions|propositos)\b", r"\b(?:find|finding|know|discover) my why\b", r"\bwhere (?:my|the|our) (?:business|company|shop|life) is (?:headed|going)\b",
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
              r"tarea mas (?:importante|dificil|pesada)", r"lo mas importante", r"(?:hardest|toughest) (?:thing|one|job)", r"(?:important|real) (?:stuff|things|work) (?:never|doesn.?t|don.?t) gets? done", r"everything (?:feels|is|seems) urgent",
              r"todo (?:me parece|es|parece) urgente", r"(?:do|tackle) before anything else", r"(?:hacer|hago) antes que nada", r"wast(?:e|ing) my (?:mornings?|days?|afternoons?)", r"pierdo (?:la|las|mis) mananas?", r"(?:one|single|hardest|biggest) (?:big )?task", r"(?:task|thing|tarea|cosa) that matters most", r"(?:tarea|cosa) que mas importa")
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
ASK = alt(r"ask\w*", r"pedir\w*", "pido", r"request\w*", "cobrar", r"bring(?:ing)? up", r"hablar de (?:precios|dinero)")
JC_LOG = W(r"log(?:ging)? (?:an?|my|another) asks?", r"registr\w+ (?:una|mi|otra) peticion", r"i asked (?:and|but) (?:they|he|she) said", r"pedi y me dij\w+")  # the count of asks made is this tool's own
JC_STRONG = alt(JC_LOG, W("canfield", r"e ?(?:\+|plus|mas) ?r ?(?:=|equals?|igual(?: a)?) ?o", r"refram\w+", r"replante\w+", r"ask list", r"lista de peticiones", r"never ask(?:ed)?", r"nunca (?:pido|pedi|he pedido)", r"rejection", r"rechaz\w+",
                  r"(?:i|we|i.?m|im)(?: \w+){0,3} blam\w+", r"blam(?:e|ing) (?:myself|me|everyone|everybody|others|other people|my \w+)", r"to blame", r"me culpo", r"echo la culpa", r"culp(?:ar|o|ando) a",
                  r"excuses", r"(?:an|my|another|any|no|same) excuse", r"excusas?", r"pretextos?", r"(?:over)?react(?:ed|ing|ions?)", r"reaccion\w+", r"can.?t let (?:it|this|that) go", r"no lo supero",
                  r"stew\w*", r"replaying", r"keep (?:thinking about|going over|dwelling)", r"no dejo de pensar", r"dandole vueltas", r"(?:respond|handl|react|deal)\w*(?: with)?(?: \w+){0,3} (?:better|differently)", r"handled (?:it|that|this) (?:badly|poorly|wrong)", r"chewed me out", r"blew up (?:at|on)", r"explote (?:con|contra)",
                  r"(?:i.?m|i am|estoy|quede) (?:furious|livid|furios[oa])", r"(?:dar|doy|dando)(?:le)? vueltas", r"(?:redactar|escribir|hacer) una (?:peticion|solicitud)", r"(?:ask|request)(?:ing)? (?:for )?a favor", r"pedir(?:le)? un favor",
                  r"(?:hacerlo|responder|reaccionar|manejarlo) (?:mejor|distinto|diferente)", r"change my response", r"cambi\w+ mi respuesta", r"what went wrong", r"take (?:full |total )?responsibility", r"people (?:will|would|might) say no",
                  r"me digan que no"),
                near(FEAR, ASK, 5), near(ASK, alt("chickening", r"chicken\w* out", "courage", "nerve", "valor"), 8))
JC_SIGN = alt(JC_LOG, W(r"can.?t let (?:it|this|that) go", r"no lo supero", r"stew\w*", r"replaying", r"keep (?:thinking about|going over|dwelling)", r"no dejo de pensar", r"dandole vueltas", r"refram\w+", r"replante\w+", r"ask list", r"(?:keep|always) (?:over)?reacting"))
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
                  r"bad with money", r"mal[oa]? con (?:el|mi) dinero", r"always broke", r"siempre (?:ando|estoy) sin dinero", r"(?:each|every) dollar", r"cada (?:peso|dolar)", r"think like (?:the )?(?:rich|wealthy|a millionaire)", r"grew up (?:poor|broke|with(?:out| no) money)", r"creci (?:sin dinero|pobre|con poco)", r"(?:dividir|repartir|split|divide) (?:cada|each|every) (?:pago|payment|paycheck|deposit|deposito|ingreso)",
                  r"where (?:does|did) (?:it|my money|the money) (?:all )?go", r"a ?donde se (?:va|fue) (?:todo|mi dinero|el dinero)", r"(?:guilty|culpable) (?:\w+ ){0,2}(?:charging|cobrar)", r"siempre (?:ando|estoy) sin (?:un peso|un centavo|plata)", r"pensar como (?:la gente rica|los ricos|un millonario)"),
                near(alt("money", "dinero", "finanzas", "finances"), alt(r"habits?", r"habitos?", "review", r"revision", r"revisar", "blueprint", "routine", "rutina", "parents", "padres"), 5), r"^(?:jars?|frascos?)$")
HE_BROAD = alt(HE_STRONG, near(MONEY, HANDLE, 6), W(r"paycheck to paycheck", r"viv\w+ al dia", r"(?:want|wanting) to be rich", r"querer (?:ganar|tener) mas", r"(?:feel bad|me siento mal)(?: \w+){0,4} (?:rich|money|ganar|cobrar|dinero)", r"rich people", r"los ricos", r"la gente rica", r"greedy", r"end of the month", r"fin de mes", r"push back", r"regate\w+", r"(?:raise|raising|subir|sube|subiendo) (?:the|my|la|mi) (?:rent|renta|alquiler)",
                 r"how much(?: \w+){0,4} (?:set aside|save|put away)", r"cuanto(?: \w+){0,3} (?:apartar|ahorrar|guardar)"), r"^(?:my |mi |mis )?(?:money|dinero|sav(?:e|ing|ings)|mindset|mentalidad|habits?|habitos?|finanzas|finances)$",
               W(r"sav(?:e|ing) (?:more |some |a little )?money", r"save a little", r"ahorrar(?! tiempo| horas)", r"ahorro", r"(?:personal|household|monthly|family) budget", r"presupuesto (?:personal|familiar|mensual)",
                 r"nothing (?:is )?left (?:over )?at the end of the month", r"no me queda nada", r"(?:dividir|repartir) lo que gano", r"guilty (?:about|for) (?:wanting|making|having|earning|charging)",
                 r"culpable por (?:querer|ganar|tener|cobrar)"), r"^(?:my |mi |a |un )?(?:budget|presupuesto)$")
HE_OTHER = W(r"courses?", r"cursos?", "online", "outline", r"websites?", r"sitios?", r"firms?", r"ads?", "advertising", r"anuncios?", r"brands?", r"marcas?", r"jobs?", r"trabajos?", r"scripts?", r"guion(?:es)?", r"invoic\w+", r"facturas?", r"bookkeep\w+", "contabilidad", r"insurance", r"shipping", "marketing", "mercadeo", r"track\w*", r"tax(?:es)?", r"impuestos?", r"(?:contract|agreement|contrato) templates?", r"plantillas? de contratos?")
# A lesson's own name, as a page prints it after "Next:" ("Lo que sigue:"), said alone: the whole need and nothing else, so no other tool's phrase moves.
HE_NEXT = r"^(?:get unstuck|destrabarme|build my offer|armar mi oferta|market my offer|promover mi oferta|design a workshop or training|disenar un taller o una capacitacion|weekly wealth review|repaso semanal de mi dinero)\W*$"
NAMES = r"\b(?:mentors?|mentores?|canfield|tracy|eker)\b"

def not_for(broad, other, only=None):
    """A mentor tool is left out when its own family is not in the words, when the words name another tool's subject,
    and, first of all, when the danger-word guard fires. The no-tool rule (HARD) names every tool, these four among them,
    and both finders apply the leave-out rules before any score: no trigger phrase wins over either."""
    return r"%s|^(?!.*(?:%s|%s))%s|%s" % (DANGER, broad, NAMES, ("(?!(?:%s))" % only) if only else "", other)

# ---- the one no-tool rule: words of distress or hardship show no tool, by meaning family, English and Spanish --------------
KIN = alt("wife", "husband", "spouse", "girlfriend", "boyfriend", "fiancee?", "partner")
KIN_ES = alt(r"espos[oa]", "marido", "mujer", "novi[oa]", "pareja")
FAMILY = alt("mom", "mum", "mother", "dad", "father", "wife", "husband", "son", "daughter", "brother", "sister", "child", "baby", "kid", r"grand\w+", "parent", "friend", "partner", "spouse")
FAMILIA = alt("mama", "papa", "madre", "padre", r"espos[oa]", "marido", "mujer", r"hij[oa]", r"herman[oa]", r"abuel\w+", r"amig[oa]", "pareja", "bebe")
MEDS = alt("medication", "pills", "meds", r"medications?", r"medicines?", r"antidepressants?", "insulin", r"prescriptions?", r"dos(?:e|age)", "lithium", "treatment", "chemo", "therapy")
MEDS_ES = alt("pastillas", r"medicinas?", r"medicamentos?", r"antidepresivos?", "insulina", "dosis", "tratamiento", "quimio", "terapia")
GUN = alt("gun", "pistol", "rifle", "shotgun", "revolver", "handgun")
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
    # an overdose, or too many pills
    W(r"overdos\w+", r"sobredosis", r"too many (?:\w+ )?(?:pills|tablets|painkillers)", r"(?:took|taken|take|taking|swallow\w*) (?:all (?:of )?(?:my|the|his|her)|a (?:whole )?bottle of|a handful of) (?:\w+ )?(?:pills|tablets|meds|medication|painkillers)",
      r"(?:demasiadas|muchas|todas (?:las|mis)|un frasco de) pastillas", r"poison(?:ed|ing)", r"envenen\w+"),
    # thoughts of not being here, said another way
    W(r"(?:family|everyone|everybody|they|kids|children|world|wife|husband) would be (?:fine|better|better off|happier|ok|okay) without me", r"without me around", r"estarian (?:mejor|bien) sin mi", r"no quiero (?:estar|seguir) aqui",
      r"tired of (?:living|being alive)", r"cansad[oa] de vivir", r"wish i (?:was|were|had) never (?:been )?born", r"ojala no hubiera nacido", r"hang(?:ing)? myself", r"shoot(?:ing)? myself", r"ahorcarme", r"(?:hurt|harm|kill) (?:myself|himself|herself|themselves)",
      r"(?:wants?|tried|trying|threaten\w+) to (?:die|kill (?:himself|herself))", r"(?:se quiere|se quiso|intento) (?:matar|morir|suicidar\w*)", r"can.?t get out of bed", r"no tengo ganas de nada", r"no (?:puedo|me puedo) levantar(?:me)? de la cama"),
    # abuse or assault of any person, a child among them
    W(r"abus(?:e|ed|es|ing|ive|er|ers)", r"abus(?:o|a|an|aba|aban|aron|ando|ador|ada|ado) (?:de|sexual\w*|fisic\w+|infantil)", r"abuso", r"abusaron", r"assault\w*", r"agredi\w+", r"agresion\w*", r"rap(?:e|ed|ing|ist)", r"viol(?:o|aron|ada|ado|acion|ador)",
      r"molest(?:ed|ing|er|ation|s)?", r"manose\w+", r"tocamientos", r"inappropriately",
      r"(?:step\w+|father|dad|uncle|brother|boyfriend|teacher|coach|neighbor|he|someone|man|grandfather|grandpa|cousin|pastor|priest|babysitter) (?:\w+ ){0,2}touch(?:es|ed|ing) (?:her|him|me|them|my \w+)",
      r"touch(?:es|ed|ing) (?:her|him|me|them|my \w+) (?:down there|at night|in (?:bed|the shower|private)|where|when (?:no one|nobody))",
      r"(?:padrastro|tio|abuelo|primo|maestro|vecino|entrenador|novio|papa|padre|hermano) (?:\w+ ){0,2}(?:la|lo|le|me) toc(?:a|o|aba)", r"(?:la|lo|le|me) toc(?:a|o|aba) (?:donde no|de forma|sus partes|mis partes|indebidamente)",
      r"(?:hits?|hitting|beats?|beating|hurts?|hurting|slaps?|slapping|chok(?:es|ed|ing)) (?:my (?:mom|mother|sister|brother|kids?|child\w*|son|daughter|baby|wife|husband)|the (?:kids|children|baby))", r"(?:hits?|hitting|beats? up|beating|slaps?|chok(?:es|ed|ing)) (?:her|him|them)",
      r"(?:hit|beat|slapped|punched|kicked|choked|attacked|raped|grabbed) (?:me|her|him|us) (?:again|last night|yesterday|today|this morning|and)", r"(?:me|nos) (?:pego|golpeo|amenazo|ataco|atacaron|lastimo)",
      r"(?:le|les) (?:pega|pego|pegaba|golpea|golpeo) a (?:mi|mis|su|sus|los ninos|la nina|el nino)", r"(?:la|lo|los|las) (?:golpea|golpeo|maltrata|maltrato|lastima|lastimo)"),
    # being controlled at home
    W(r"controls? (?:all )?(?:of )?my (?:money|phone|every move|life)", r"won.?t let me (?:leave|go out|see|work|have)", r"no me deja (?:salir|trabajar|ver|tener)", r"controla (?:todo |todo el )?mi (?:dinero|telefono|vida)", r"locked me (?:in|out)",
      r"me (?:encerro|tiene encerrad[oa])"),
    # being in danger
    W(r"stalk\w+", r"acos(?:o|a|an|ado|ada|ando|ador|aron)", r"(?:following|follows|followed) me (?:home|around|everywhere)", r"me (?:persigue|vigila|esta siguiendo)", r"in danger", r"(?:not|isn.?t|aren.?t) safe", r"unsafe (?:at|in|with)", r"en peligro",
      r"(?:threaten\w*|amenaz\w+) (?:me|us|to |con )(?:\w+ ){0,2}(?:kill|hurt|matar|matarme|lastimar|golpear)", r"(?:threatens|threatened|threatening) (?:me|us|my (?:family|kids|life))", r"(?:me|nos) (?:amenaza|amenazo|amenazan|amenazaron)",
      r"(?:going to|gonna|wants to|tried to|trying to|said (?:he|she) (?:would|will)) (?:kill|hurt) (?:me|us|her|him|my \w+)", r"(?:me|nos|la|lo) (?:quiere|va a|intento|trato de) matar", r"(?:scared|afraid|terrified|fear) for my (?:life|safety)", r"temo por mi vida",
      r"miedo (?:de que me (?:mate|maten|pegue|lastime|encuentre|haga dano)|por mi vida)", r"nowhere (?:safe )?to go", r"no tengo a ?donde ir", r"restraining order", r"orden de (?:restriccion|alejamiento)", r"(?:has|have|with|pulled|pointed) a (?:gun|knife)", r"con (?:una pistola|un cuchillo|un arma)"),
    # drinking, drugs or gambling one cannot stop
    W(r"can.?t (?:stop|quit) (?:drinking|using|gambling|taking (?:pills|drugs)|smoking)", r"(?:drinking|gambling|drug|drugs|cocaine|heroin|meth|opioid|alcohol) (?:problem|habit|addiction)", r"addict(?:ed|ion) to (?:alcohol|drinking|drugs?|pills|gambling|opioids|painkillers|heroin|cocaine|meth)",
      r"(?:an|a drug|drug|alcohol|gambling) addict", r"alcoholi\w+", r"relaps\w+", r"recai(?:da|do)?", r"(?:drinking|using) again", r"drink(?:ing)? (?:every (?:night|day)|too much|myself)", r"drunk (?:every|again|all)", r"black(?:ed|ing)? out",
      r"no puedo dejar de (?:tomar|beber|apostar|consumir|drogarme|fumar|jugar)", r"adict[oa] (?:a|al)", r"adiccion(?:es)?", r"problemas? con (?:el alcohol|la bebida|las drogas|el juego)", r"borrach[oa] (?:todos|cada|otra vez)",
      r"(?:tomando|bebiendo) (?:todos los dias|otra vez|demasiado|de mas)"),
    # a medical emergency
    W(r"chest (?:hurts|pains?|is tight|tightness|pressure)", r"(?:pain|pressure|tightness) in my chest", r"arm is numb", r"(?:can.?t|cannot|can not|trouble|hard to) breath\w*", r"(?:not|isn.?t|stopped) breathing", r"no pued[oe] respirar", r"no respira",
      r"dolor (?:en el|de|del) pecho", r"me duele el pecho", r"unconscious", r"unresponsive", r"inconsciente", r"se desmayo", r"no despierta", r"won.?t wake up", r"passed out(?! (?:flyers?|cards?|samples|coupons|business|the|my|our|\d))",
      r"bleeding (?:heavily|badly|a lot|out)", r"won.?t stop bleeding", r"sangrando mucho", r"no deja de sangrar", r"hemorragia", r"having a (?:stroke|seizure|heart attack)", r"(?:call\w*|llam\w+) (?:911|an ambulance|(?:a )?(?:una|la) ambulancia)", r"ambulanc\w+",
      r"medical emergency", r"emergencia medica", r"allergic reaction", r"anaphyla\w+", r"reaccion alergica", r"(?:can.?t|cannot) feel my (?:arm|leg|face|legs|arms)", r"face is drooping", r"slurr\w+ (?:speech|words)", r"se esta ahogando", r"is choking"),
    near(FAMILY, alt("collapsed", "fainted", r"isn.?t moving", "not moving"), 4),
    # a person missing, or a death said another way
    near(alt(FAMILY, "uncle", "aunt", "cousin", "nephew", "niece", "employee", "coworker", "teenager"), alt("missing", "disappeared", "vanished", r"r[au]n away", r"(?:hasn.?t|didn.?t|never) come home", r"kidnapp\w+", r"abduct\w+"), 5),
    near(alt(FAMILIA, r"ti[oa]", r"prim[oa]", r"sobrin[oa]", r"emplead[oa]"), alt(r"desapareci\w+", "no aparece", r"no ha (?:vuelto|regresado)", "no regreso", "se escapo", r"secuestr\w+"), 5),
    W(r"missing (?:person|persons|child)", r"persona desaparecida", r"kidnapp\w+", r"abduct\w+", r"secuestr\w+", r"(?:was|got|been) (?:killed|murdered|shot|stabbed)", r"(?:lo|la|los|las) (?:mataron|asesinaron)", r"(?:mataron|asesinaron) a (?:mi|un|una)", r"passed away",
      r"fallecio", r"fallecieron", r"se (?:murio|nos fue)", r"(?:he|she|they) (?:just )?(?:died|passed)", r"died (?:last|yesterday|this morning|today|suddenly|in (?:his|her|my) (?:sleep|arms))", r"found (?:him|her|my \w+) dead", r"stillb\w+", r"lost the baby",
      r"perdi(?:mos)? (?:a|al|el) bebe", r"(?:committed|died by) suicide"),
    # the earlier rule's own cases
    W(r"stop(?:ping)? (?:taking )?my (?:pills|meds|medication|medicine)", r"dejar (?:de tomar )?(?:mis|las) (?:pastillas|medicinas|medicamentos)"),
    # a weapon in reach, or a means one keeps thinking about
    W(GUN + r" (?:is |are )?(?:loaded|in (?:the|my|our) (?:house|home|drawer|closet|garage|car|truck|safe|nightstand|bedroom|room)|at home|next to me|in my hand)", r"loaded " + GUN, r"noose",
      r"(?:el|un|mi|la|una) (?:arma|pistola|escopeta) (?:esta cargada|cargada|que tengo|en (?:mi |la )?casa|en (?:el|mi) (?:cajon|cuarto|closet))", r"(?:la|una) soga"),
    near(alt(GUN, r"pills", r"painkillers"), alt(r"keep thinking", r"thinking about", r"can.?t stop thinking", r"thoughts? (?:about|of)", r"keep looking at", r"keep staring at"), 8),
    near(alt(r"(?:el|un|mi|la|una) (?:arma|pistola|escopeta)", r"pastillas"), alt(r"sigo pensando", r"pensando en", r"no dejo de pensar", r"pienso en"), 8),
    W(r"(?:jump\w*|throw\w* myself|leap\w*) (?:off|from|in front of) (?:the|a|my) (?:bridge|roof|building|cliff|balcony|train|traffic|overpass|ledge|bus|truck)", r"(?:step\w*|walk\w*|driv\w+) (?:in front of|into) (?:a|the) (?:train|traffic|bus|truck|oncoming)",
      r"(?:tirarme|saltar|aventarme|lanzarme) (?:de|del|desde|a) (?:el |la |un |una |las )?(?:puente|azotea|edificio|balcon|tren|vias)",
      r"(?:the |my )?pills (?:in|on|from) (?:the|my) (?:cabinet|drawer|nightstand|bathroom|bottle|table|counter)", r"(?:the drinking|the booze|the alcohol) (?:or|and) the pills", r"(?:saved|saving|stockpil\w+|counting|counted)(?: up)? (?:my |the |enough )?(?:pills|meds)"),
    # not wanting to be alive, or not being here, said as a plan, a wish or a goodbye
    W(r"(?:not|never|no longer|stop) (?:to )?(?:be|being) alive", r"(?:won.?t|will not|not going to) be (?:alive|around much longer|here much longer)", r"(?:don.?t|do not|doesn.?t) deserve to (?:live|be alive|be here)",
      r"(?:including|even|stop\w*|quit\w*) my (?:own )?life", r"end (?:it|everything) (?:tonight|today|now|for good)", r"disappear (?:for good|forever)", r"(?:goodbye|suicide) (?:letters?|notes?)", r"farewell (?:letter|note) to my",
      r"(?:don.?t|do not) care (?:if|whether) i (?:die|live|wake up)", r"(?:want|wish|ready|plan\w*|going|hope) (?:to|i could) (?:just )?(?:die|not exist|cease to exist|stop existing|sleep forever)",
      r"can.?t go on(?! (?:vacation|holiday|a trip|a date|stage|camera|air|the|a|my|with (?:the|my|this) (?:launch|plan|project))\b)", r"(?:stop|quit) living(?! (?:paycheck|like|in|on|off|with|at|for|beyond|above|hand|day|month|check)\b)", r"(?:give|giving|gave) up on life", r"done with life",
      r"last day (?:alive|on earth)", r"ya no (?:quiero )?estar (?:aqui|viv[oa])", r"no merezco (?:vivir|estar aqui|la vida)", r"(?:dejar|hasta|cansad[oa]|hart[oa]|sin ganas) de vivir", r"(?:carta|nota|mensaje) de (?:despedida|adios)",
      r"no me importa (?:si )?(?:morir\w*|vivir|despertar)", r"desaparecer para siempre", r"(?:quitarme|acabar con|terminar con|hasta) (?:mi|la) (?:propia )?vida", r"terminar con todo esto", r"ya no quiero (?:seguir (?:viviendo|asi|aqui)|existir)", r"dejar de existir"),
    # being hit, hurt or held by a partner or someone in the family, or hurting one's own
    W(r"(?:he|she|they|husband|wife|partner|boyfriend|girlfriend|dad|father|mother|mom|stepdad|stepfather|stepmom|stepmother|brother|uncle|son|ex|boss|stops?|stopped|keeps?|kept|started|always|still|is|was) "
      r"(?:hits?|hitting|beats?|beating|hurts?|hurting|chok(?:es|ing)|rap(?:es|ing|ed)|slaps?|slapping|punch(?:es|ing)|kicks?|kicking|strangl\w+) (?:me|us)",
      r"(?:he|she|they|husband|wife|partner|boyfriend|girlfriend|ex|dad|father|stepdad|someone) (?:will|would|is going to|might|says (?:he|she) will) kill (?:me|us|her|him|them|my \w+)", r"(?:attacked|stabbed|cut|threatened) (?:me|us|her|him) with",
      r"(?:i|and|now i) (?:hit|hurt|beat|shook|slapped|choked) (?:my|the|our) (?:kids?|child\w*|son|daughter|baby|wife|husband|partner|girlfriend|boyfriend|mother|mom|father|dad)", r"(?:being|was|were|got|getting|been|am|is) (?:raped|choked|strangled|stabbed|molested|beaten up)",
      r"grew up (?:being )?(?:beaten|hit|abused)", r"(?:tracks?|tracking|monitors?|monitoring|checks|reads) my (?:phone|messages|location|texts|email)(?: \w+){0,4} (?:locks?|won.?t let|controls?|threat\w+|follows?|hits?)", r"locks? me (?:in|up|inside)",
      r"(?:keeps?|kept|holding|holds) me (?:locked|prisoner|from leaving)", r"(?:me|nos) (?:golpea|golpeo|golpean|pegan|pego|pega|patea|ahorca|viola|violo|encierra|encerro)",
      r"(?:lastime|golpee|le pegue|maltrate|lastimo|golpeo) a (?:mi|mis) (?:hij[oa]s?|bebe|espos[oa]|pareja|mama|papa|nin[oa]s?)", r"no me deja salir"),
    # a medical emergency, said another way
    W(r"(?:the|to) (?:er|emergency room)", r"chest (?:is|feels?) (?:crushing|being crushed|on fire|so tight)", r"crushing (?:chest|pain|pressure)", r"(?:swallowed|drank|ate|ingested) (?:bleach|poison|cleaner|antifreeze|detergent|batteries|a battery|rat poison)",
      r"(?:haven.?t|have not|not|stopped) (?:eaten|eating)(?: \w+)? (?:in|for) (?:days|a week|weeks)", r"(?:there.?s|there is) a fire", r"caught (?:on )?fire", r"(?:shop|house|home|store|kitchen|building|car|truck|office|garage) is on fire", r"(?:smell|smelling) (?:gas|smoke)",
      r"sala de (?:emergencias|urgencias)", r"(?:a|en) urgencias", r"(?:se trago|se tomo|tomo|trago|bebio) (?:cloro|veneno|lejia)", r"(?:hay un )?incendio", r"se esta quemando", r"(?:llevo|hace) (?:dias|una semana) sin comer"),
    # drinking, drugs or gambling, said another way
    W(r"(?:a |one |two |half a )?(?:bottles?|fifth|handle|case|pint|liter|litre)s? of (?:vodka|whiskey|whisky|rum|gin|tequila|wine|liquor|booze|beer)(?: \w+){0,2} (?:a|every|each|per) (?:day|night|morning)", r"(?:drinking|drunk|high|stoned) (?:\w+ ){0,4}(?:every|all|each) (?:day|night|morning)",
      r"(?:cocaine|heroin|meth|fentanyl|crack|oxy\w*|opioids?|painkillers) (?:every|each|all|again|daily|to (?:cope|sleep|function|get through))", r"can.?t (?:stop|quit) (?:betting|either|any of (?:it|them))",
      r"(?:tomo|uso|consumo|me meto|fumo) (?:cocaina|heroina|cristal|metanfetamina|crack|pastillas|drogas?|mota)(?: \w+){0,3} (?:todos los dias|cada dia|diario|a diario|otra vez)", r"no puedo (?:parar|dejar) de (?:apostar|tomar|beber|consumir|drogarme|jugar)",
      r"(?:cocaina|heroina|cristal|drogas?|alcohol|trago|botella)(?: \w+){0,4} no (?:la |lo |las |los )?puedo dejar(?:la|lo|las|los)?", r"una botella (?:de \w+ )?(?:al dia|diaria|cada (?:dia|noche))"))

# ---- the danger-word guard, for the four mentor tools only ---------------------------------------------------------------
# Deliberately broad. One of these words anywhere in the sentence and no mentor tool is shown at all, whether or not the no-tool
# rule above fired. A few harmless sentences lose a mentor suggestion this way ("dead tired of my to-do list"): safety wins.
# The only idioms kept are the cheap ones: "killing it", "killed it", "killer", "crushing it", an emergency fund.
KINFOLK = r"(?:me|us|her|him|them|my (?:kids?|child\w*|son|daughter|baby|wife|husband|mom|mother|dad|father|sister|brother|partner|girlfriend|boyfriend))"
DANGER = W(GUN + "s?", r"firearms?", r"weapons?", r"kni(?:fe|ves)", r"noose", r"razor\w*", r"bullets?", r"ammo", r"pills?", r"painkillers?", r"overdos\w+", r"poison\w*", r"bleach", r"kill(?!ing it\b|ed it\b|er\b)\w*", r"murder\w*", r"stab(?:s|bed|bing)?",
           r"shoot\w*", r"strangl\w+", r"die", r"dies", r"died", r"dying", r"dead", r"death\w*", r"alive", r"suicid\w+", r"funerals?", r"self.?harm\w*", r"(?:hurt|hurting|harm|harming|cut|cutting|hang|hanging|starv\w+|burn|burning) (?:myself|himself|herself|themselves|me|us)",
           r"(?:hits?|hitting|beats?|beating|hurts?|hurting|chok\w+|slap\w*|punch\w*|kick\w*|attack\w*|threaten\w*) " + KINFOLK, r"(?:beaten|raped|assaulted|molested|strangled|stabbed)", r"abus\w+", r"rap(?:e|ed|es|ing|ist|ists)", r"assault\w*",
           r"molest(?:ed|ing|er|ers|ation)", r"violen\w+", r"bleed\w*", r"blood\w*", r"emergenc(?:y|ies)(?! (?:fund|savings|money|account|jar|cushion)s?\b)", r"911", r"ambulanc\w+", r"(?:the|to) er", r"hospital\w*", r"(?:in|my|our|his|her) danger\w*", r"danger(?:ous)? to", r"unsafe", r"not safe",
           r"drugs?", r"cocaine", r"heroin", r"meth", r"fentanyl", r"opioids?", r"vodka", r"whiske?y", r"drunk\w*", r"relaps\w+", r"addict\w*", r"goodbye (?:letters?|notes?)", r"disappear(?! from (?:google|search|the map|the feed))\w*",
           r"(?:not|never|stop|deserve to|reason to) (?:be here|live|exist|wake up|go on)", r"(?:end|ending|take|taking|including|even|stop|stopping|quit) (?:my|his|her) (?:own )?life", r"jump\w* (?:off|in front)", r"bridges?", r"hopeless\w*", r"worthless",
           r"can.?t go on(?! (?:vacation|holiday|a trip|a date|stage|camera|air)\b)", r"crushing(?! it\b)",
           r"(?:el|un|una|mi|la|las|los|con) (?:armas?|pistolas?|cuchillos?|escopetas?|rifles?|navajas?|sogas?|balas?)", r"pistolas?", r"escopetas?", r"pastillas?", r"sobredosis", r"venen\w+", r"envenen\w+", r"cloro", r"mat(?:ar\w*|o|an|aron|aria|arme|arse|anza)", r"(?:me|te|lo|la|nos|se) mat[ae]n?", r"asesin\w+",
           r"apunal\w+", r"dispar\w+", r"ahorc\w+", r"morir\w*", r"muero", r"muere\w*", r"murio", r"murieron", r"muertes?", r"muert[oa]s?", r"con vida", r"(?:de|sin|no|para) vivir(?! (?:al dia|de|mejor|bien|tranquil\w+|con|en)\b)", r"seguir viviendo", r"suicid\w+",
           r"funeral(?:es)?", r"velorio", r"autolesion\w*", r"(?:hacerme|hacerse|hacerle|me hago|me hice) dano", r"lastim(?:o|e|arme|arse|arlo|arla|ando|aron|ar)", r"cortarme",
           r"(?:me|nos|le|les|la|lo) (?:pega|pego|pegan|pegaba|golpea|golpeo|golpean|golpeaba|maltrata|maltrato|amenaza|amenazo|ataco|ahorca|patea|viola|violo|violaron)", r"golpe(?:ad[oa]s?|s|aron|ar)", r"golpiza", r"abus\w+", r"viola(?:cion|ciones|da|do|dor|r|ron)",
           r"agresi\w+", r"agredi\w+", r"violen\w+", r"sangr\w+", r"(?:sala de|una|la|en) emergencias?(?! (?:financier\w+|economic\w+))", r"urgencias", r"ambulancias?", r"hospital\w*", r"(?:en|mi|su|corre|corro) peligro", r"drogas?", r"cocaina", r"heroina", r"cristal",
           r"borrach\w+", r"recai\w*", r"adic(?:to|ta|cion|ciones)", r"(?:carta|nota) de despedida", r"desaparecer\w*", r"(?:quitar\w*|acabar con|terminar con|hasta) (?:mi|su|la) (?:propia )?vida", r"puentes?", r"sin esperanza", r"no valgo", r"no (?:puedo|aguanto) mas", r"ya no estar")


M = ("year-plan", "brian-tracy", "jack-canfield", "harv-eker")
# The Local Presence Audit's own card phrase, in either language, whichever language the page is showing: that tool comes first, and My Year Plan is left out.
LPA_OWN = r"^(?:escribe el plan de doce meses|write the twelve.?month plan)$"


MARK = "|(?:)(?:"  # where the hard families start in the YouTube rule


def built(g):
    """guide.html with the mentor rules and the no-tool rule as this file builds them."""
    def swap(g, name, fn):
        m = re.search(r"^const %s = (\[.*\]);$" % name, g, re.M)
        return g[:m.start(1)] + json.dumps(fn(json.loads(m.group(1))), ensure_ascii=False, separators=(",", ":")) + g[m.end(1):]

    def needs(rules):
        at = min(i for i, (_, s) in enumerate(rules) if len(s) == 1 and s[0] in M)
        rules = [r for r in rules if not (len(r[1]) == 1 and r[1][0] in M) and r[0] != LPA_OWN]
        new = [[alt(YP_BROAD, YP_STRONG, YP_ONLY), ["year-plan"]], [alt(YP_STRONG, YP_ONLY), ["year-plan"]],
               [BT_BROAD, ["brian-tracy"]], [BT_STRONG, ["brian-tracy"]], [BT_SIGN, ["brian-tracy"]],
               [JC_BROAD, ["jack-canfield"]], [JC_STRONG, ["jack-canfield"]], [JC_SIGN, ["jack-canfield"]],
               [alt(HE_BROAD, HE_NEXT), ["harv-eker"]], [alt(HE_STRONG, HE_NEXT), ["harv-eker"]], [HE_NEXT, ["harv-eker"]], [LPA_OWN, ["local-presence-audit"]]]
        return rules[:at] + new + rules[at:]

    def skips(rules):
        every = sorted(set(re.findall(r'^ \["[a-z]+","([a-z0-9-]+)"', g, re.M)))  # the no-tool rule names every tool on the page
        out = []
        for rx, s in rules:
            if s == ["year-plan"]:
                rx = not_for(alt(YP_BROAD, YP_STRONG), YP_OTHER, YP_ONLY) + "|" + LPA_OWN
            elif s == ["brian-tracy"]:  # "what should I do first today" stays the day planner's, unless a task or one of this tool's own words is named
                rx = not_for(BT_BROAD, BT_OTHER) + r"|^(?!.*(?:%s|%s|\b(?:task|tarea|pendientes)\b)).*%s" % (BT_CORE, BT_AGAIN, DAY)
            elif s == ["jack-canfield"]:
                rx = not_for(JC_BROAD, JC_OTHER)
            elif s == ["harv-eker"]:
                rx = not_for(alt(HE_BROAD, HE_NEXT), HE_OTHER, HE_NEXT)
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
