"""Brian Tracy Methods: the two tools, their questions in order, and the credit line of each lesson card. Data only.

mentor_run.py start copies a tool's rows into the run file. The markdown in references/ asks for each row in one or more
questions (a row with parts is asked one part at a time), and the suite holds the two against each other. A row with no
cards is the tool's own and has no numbered question: the audit's parked items, and the items that are the person's alone to decide.
"""
SKILL = "brian-tracy"
TOOLS = [
    {"id": "frog", "title": "Frog of the Day", "result": "One task, sized honestly and blocked in your own clearest hours", "ask": ["list", "sort_ok", "one_task", "size", "block", "next_action.done_when", "obstacle", "if_then"], "page": "Frog of the Day.html",
     "fields": [
         {"key": "list", "label": "Everything on my plate today", "needed": True, "event": True, "cards": ["bt-plan-in-advance", "bt-night-before-list"]},
         {"key": "sort_ok", "label": "The sort, A to E", "needed": True, "event": True, "cards": ["bt-consequences", "bt-abcde"]},
         {"key": "one_task", "label": "The one task", "needed": True, "event": True, "cards": ["bt-law-of-three", "bt-frog-first"],
          "parts": ["task", "payoff"]},
         {"key": "size", "label": "How long it took last time", "needed": True, "event": True, "cards": ["bt-frog-first"]},
         {"key": "block", "label": "The time block", "needed": True, "event": True, "cards": ["bt-frog-first"],
          "parts": ["start", "end"]},
         {"key": "next_action", "label": "How I will know it is done", "needed": True, "event": True, "cards": ["bt-standing-closer"]},
     ],
     "next": "The Zero-Based Audit when the list was too long for one day; My Year Plan when there is no goal behind the task",
     "deeper": "One-Day MBA audio program"},
    {"id": "audit", "title": "Zero-Based Audit", "ask": ["items", "verdicts", "decisions?", "cost?", "first_step.step?", "first_step.by?", "freed?", "next_action.do", "next_action.by", "next_action.done_when", "obstacle", "if_then"], "result": "Where I stand on each thing I am in, with a first step and a date for each no I chose to act on", "page": "Zero-Based Audit.html",
     "fields": [
         {"key": "items", "label": "What I am in right now", "needed": True, "event": True, "cards": ["bt-zero-based", "bt-zero-based-areas"]},
         {"key": "parked", "label": "Parked for another sitting", "needed": False, "event": True, "cards": []},
         {"key": "verdicts", "label": "Would I start this again today", "needed": True, "event": True, "cards": ["bt-zero-based"],
          "parts": ["item", "verdict"]},
         {"key": "mine", "label": "Mine to decide, in my own time", "needed": False, "event": True, "cards": [],
          "parts": ["item", "words", "talk_to"]},
         {"key": "decisions", "label": "My decision", "needed": False, "event": True, "cards": ["bt-after-a-no"],
          "parts": ["item", "decision", "words"]},
         {"key": "cost", "label": "What staying costs", "needed": False, "event": True, "cards": ["bt-after-a-no"],
          "parts": ["item", "cost"]},
         {"key": "first_step", "label": "The first step out", "needed": False, "event": True, "cards": ["bt-after-a-no", "bt-standing-closer"],
          "parts": ["item", "step", "by"]},
         {"key": "freed", "label": "Where the freed time or money goes", "needed": False, "event": True, "cards": ["bt-stop-doing"],
          "parts": ["item", "goes_to"]},
         {"key": "next_action", "label": "The one action that comes first", "needed": True, "event": True, "cards": ["bt-standing-closer"]},
     ],
     "next": "Frog of the Day for the first step out; SOP Creator or Hiring Kit for a hand off; Cash Check for an expense",
     "deeper": "One-Day MBA audio program"},
]
# A row's label in Spanish. A Spanish page prints an answer its layout has no place for under its own question, so every label here has one (the rest are in mentor_more.py).
ES = {
    "Everything on my plate today": "Todo lo que tengo pendiente hoy", "The sort, A to E": "El orden, de la A a la E", "The one task": "La tarea que va primero",
    "The time block": "El bloque de tiempo", "How I will know it is done": "C\u00f3mo sabr\u00e9 que est\u00e1 hecha", "What I am in right now": "Lo que tengo en marcha ahora",
    "Would I start this again today": "Si hoy la volver\u00eda a empezar", "My decision": "Mi decisi\u00f3n", "What staying costs": "Lo que cuesta seguir",
    "The first step out": "El primer paso para salir", "The one action that comes first": "La acci\u00f3n que va primero",
}
# card id: (version, the card's Source line, printed word for word as the credit)
CREDITS = {
    "bt-plan-in-advance": (1, "Brian Tracy, live talks (2024 to 2025), plan every day in advance"),
    "bt-night-before-list": (1, "Brian Tracy, Eat That Frog! (first edition), chapter 2"),
    "bt-consequences": (1, "Brian Tracy, One-Day MBA audio program"),
    "bt-abcde": (1, "Brian Tracy, Eat That Frog! (first edition), chapter 5"),
    "bt-law-of-three": (1, "Brian Tracy, One-Day MBA audio program and business seminar recording, the Law of Three"),
    "bt-frog-first": (1, "Brian Tracy, live talks (2024 to 2025); also the idea of his book Eat That Frog!"),
    "bt-standing-closer": (1, "Brian Tracy, business seminar recording and One-Day MBA audio program"),
    "bt-zero-based": (1, "Brian Tracy, business seminar recording, zero-based thinking"),
    "bt-zero-based-areas": (1, "Brian Tracy, business seminar recording, zero-based thinking workbook exercise"),
    "bt-after-a-no": (1, "Brian Tracy, business seminar recording, zero-based thinking"),
    "bt-stop-doing": (1, "Brian Tracy, One-Day MBA audio program, application questions"),
}
