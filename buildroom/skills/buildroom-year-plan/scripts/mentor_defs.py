"""My Year Plan: its questions in order, which of them the short pass asks, and the credit line of each lesson card. Data only.

mentor_run.py start copies these rows into the run file. references/year-plan.md asks for each row in one or more questions
(a row with parts is asked one part at a time), references/event-pass.md asks for the rows marked "event", and the suite holds
the three against each other. A row with no cards is this tool's own structure. "shown": False marks an answer that feeds the
purpose sentence and is not printed on the page by itself. "later" names what the short pass leaves open inside a row it asks. "es" is a row's label in Spanish: every row has one, and the To finish later list of a Spanish page prints it.
"ask" and "ask_event" are the keys of the questions in the order the two tables ask them, so that the NEXT line after a save names the true
next question. A key that ends in "?" is asked only when it applies.
"later_page" is the short list the short pass's page prints in one line that starts "Still to add:". "mine" holds a goal that is
the person's to decide in their own time: it is asked for by no question, recorded by the guide, and never planned.
Each credit row ends with the programs, talks or book its card comes from: a page credits each mentor in one line that names them.
"""
SKILL = "year-plan"
TOOLS = [
    {"id": "year-plan", "title": "My Year Plan", "result": "One page for the year: my purpose, my lead goal, the plan for it and a small daily practice",
     "page": "My Year Plan {year}.html", "file": "plan-{year}.json",
     "ask": ["wins", "lessons", "qualities", "expression", "ideal", "purpose", "areas", "breakthrough", "ten_goals", "lead_goal", "active_goals", "obstacle", "skills", "people", "steps", "top_steps",
             "next_action.do", "next_action.by", "next_action.done_when", "if_then", "jars_income.amount", "jars_income.gross", "jars_income.tax_pct?", "best_hours", "five_actions", "rest_days", "review_slot"],
     "ask_event": ["wins", "qualities", "expression", "breakthrough", "obstacle", "next_action.do", "next_action.by", "next_action.done_when", "if_then", "best_hours", "review_slot"], "later": ["Two more things that went right last year"], "later_es": ["Dos cosas más que salieron bien el año pasado"],
     "later_page": ["my ten goals", "the full plan for my lead goal", "my money jars", "five daily actions"],
     "later_page_es": ["mis diez metas", "el plan completo de mi meta principal", "mis frascos de dinero", "cinco acciones diarias"],
     "fields": [
         {"key": "wins", "label": "What went right last year", "es": "Lo que salió bien el año pasado", "needed": True, "event": True, "cards": ["jc-positive-past"]},
         {"key": "lessons", "label": "Three things I would do differently", "es": "Tres cosas que haría distinto", "needed": True, "event": False, "cards": ["bt-review-questions"]},
         {"key": "qualities", "label": "My two qualities", "es": "Mis dos cualidades", "needed": True, "event": True, "cards": ["jc-life-purpose"], "shown": False},
         {"key": "expression", "label": "How I use them with other people", "es": "Cómo las uso con otras personas", "needed": True, "event": True, "cards": ["jc-life-purpose"], "shown": False},
         {"key": "ideal", "label": "The world as I would have it, the third purpose question", "es": "El mundo como yo lo quisiera, la tercera pregunta del propósito", "needed": True, "event": False, "cards": ["jc-life-purpose"], "shown": False},
         {"key": "purpose", "label": "My purpose in one sentence", "es": "Mi propósito en una frase", "needed": True, "event": True, "cards": ["jc-life-purpose"]},
         {"key": "areas", "label": "What I want in each of the seven areas of life", "es": "Lo que quiero en cada una de las siete áreas de la vida", "needed": True, "event": False, "cards": ["jc-seven-areas", "jc-101-goals"]},
         {"key": "breakthrough", "label": "My breakthrough goal", "es": "Mi meta decisiva", "needed": True, "event": True, "cards": ["jc-breakthrough-goal", "jc-how-much-by-when"]},
         {"key": "mine", "label": "Mine to decide, in my own time", "es": "Esto lo decido yo, a mi tiempo", "needed": False, "event": True, "cards": [], "parts": ["words", "talk_to"]},
         {"key": "ten_goals", "label": "My ten written goals", "es": "Mis diez metas escritas", "needed": True, "event": False, "cards": ["bt-ten-goals"]},
         {"key": "lead_goal", "label": "The one goal of the ten that changes the most", "es": "La meta de las diez que más cambia", "needed": True, "event": False, "cards": ["bt-one-major-goal"]},
         {"key": "active_goals", "label": "The goals that are active now, three at most", "es": "Las metas activas ahora, tres como máximo", "needed": True, "event": False, "cards": []},
         {"key": "obstacle", "label": "What stands in the way", "es": "Lo que se interpone", "needed": True, "event": True, "cards": ["bt-goal-plan-sheet"]},
         {"key": "skills", "label": "What I will need to learn", "es": "Lo que voy a necesitar aprender", "needed": True, "event": False, "cards": ["bt-goal-plan-sheet"]},
         {"key": "people", "label": "Whose help I will need", "es": "De quién voy a necesitar ayuda", "needed": True, "event": False, "cards": ["bt-goal-plan-sheet"]},
         {"key": "steps", "label": "Every step, in order", "es": "Todos los pasos, en orden", "needed": True, "event": False, "cards": ["bt-goal-plan-sheet"]},
         {"key": "top_steps", "label": "The three steps that matter most", "es": "Los tres pasos que más importan", "needed": True, "event": False, "cards": ["bt-law-of-three"]},
         {"key": "next_action", "label": "My first step, its day and how I will know it is done", "es": "Mi primer paso, su día y cómo sabré que está hecho", "needed": True, "event": True, "cards": ["bt-standing-closer"]},
         {"key": "jars_income", "label": "The money jars from my own income figure (optional)", "es": "Los frascos de dinero con mi propia cifra de ingresos (opcional)", "needed": False, "event": False,
          "cards": ["harv-jars-1", "harv-jars-2", "harv-jars-3"], "parts": ["amount", "gross"]},
         {"key": "best_hours", "label": "My clearest hours", "es": "Mis horas más despejadas", "needed": True, "event": True, "cards": ["bt-frog-first", "bt-plan-in-advance"]},
         {"key": "five_actions", "label": "Five small actions toward the lead goal", "es": "Cinco acciones pequeñas hacia la meta principal", "needed": True, "event": False, "cards": ["jc-rule-of-5"]},
         {"key": "rest_days", "label": "My days off from the daily practice", "es": "Mis días libres de la práctica diaria", "needed": True, "event": False, "cards": []},
         {"key": "review_slot", "label": "My weekly review, its day and time", "es": "Mi repaso semanal, su día y su hora", "needed": True, "event": True, "cards": ["jc-weekly-review"]},
     ],
     "next": "Frog of the Day for the day's hardest important task; the Ask List when the plan needs other people; Harv Eker Methods, Set up my Six Jars, when the jars were left out",
     "deeper": "Your Extraordinary Life Program, the One-Day MBA audio program and the Wealth Builder jars series"},
]
# card id: (version, the card's Source line, printed word for word as the credit, the programs that line names)
CREDITS = {
    "jc-positive-past": (1, "Jack Canfield, 10-Day Transformation, Worksheet 2, Acknowledge Your Positive Past", ("10-Day Transformation",)),
    "bt-review-questions": (1, "Brian Tracy, live talks (2024 to 2025), the two review questions", ("live talks (2024 to 2025)",)),
    "jc-life-purpose": (1, "Jack Canfield, Your Extraordinary Life Program, Module 1 workbook, What's your life purpose?", ("Your Extraordinary Life Program",)),
    "jc-seven-areas": (1, "Jack Canfield, 10-Day Transformation, Worksheet 4, The Vision Exercise", ("10-Day Transformation",)),
    "jc-101-goals": (1, "Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, 101 goals", ("Your Extraordinary Life Program",)),
    "jc-how-much-by-when": (1, "Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, and 10-Day Transformation, Worksheet 5, Decide What You Want", ("Your Extraordinary Life Program", "10-Day Transformation")),
    "jc-breakthrough-goal": (1, "Jack Canfield, Your Extraordinary Life Program, Module 2 workbook, the breakthrough goal", ("Your Extraordinary Life Program",)),
    "bt-ten-goals": (1, "Brian Tracy, business seminar recording and live talks (2024 to 2025), the ten-goal exercise", ("business seminar recording", "live talks (2024 to 2025)")),
    "bt-one-major-goal": (1, "Brian Tracy, business seminar recording and live talks (2024 to 2025), the major definite purpose", ("business seminar recording", "live talks (2024 to 2025)")),
    "bt-goal-plan-sheet": (1, "Brian Tracy, business seminar recording, planning sheet for the major goal", ("business seminar recording",)),
    "bt-law-of-three": (1, "Brian Tracy, One-Day MBA audio program and business seminar recording, the Law of Three", ("One-Day MBA audio program", "business seminar recording")),
    "bt-standing-closer": (1, "Brian Tracy, business seminar recording and One-Day MBA audio program", ("business seminar recording", "One-Day MBA audio program")),
    "harv-jars-1": (1, "T. Harv Eker, Wealth Builder course, Intro to the Jars (Video 1)", ("Wealth Builder course",)),
    "harv-jars-2": (1, "T. Harv Eker, Wealth Builder course, Financial Freedom Account (FFA) Jar", ("Wealth Builder course",)),
    "harv-jars-3": (1, "T. Harv Eker, Wealth Builder course, Give Jar", ("Wealth Builder course",)),
    "bt-frog-first": (1, "Brian Tracy, live talks (2024 to 2025); also the idea of his book Eat That Frog!", ("live talks (2024 to 2025)", "his book Eat That Frog!")),
    "bt-plan-in-advance": (1, "Brian Tracy, live talks (2024 to 2025), plan every day in advance", ("live talks (2024 to 2025)",)),
    "jc-rule-of-5": (1, "Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, the Rule of Five", ("Your Extraordinary Life Program",)),
    "jc-weekly-review": (1, "Jack Canfield, Your Extraordinary Life Program, Module 5 and Module 6 workbooks, Weekly Planning Power Hour", ("Your Extraordinary Life Program",)),
}
