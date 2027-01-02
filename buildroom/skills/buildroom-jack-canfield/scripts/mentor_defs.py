"""Jack Canfield Methods: the two tools, their questions in order, and the credit line of each lesson card. Data only.

mentor_run.py start copies a tool's rows into the run file. The markdown in references/ asks for each row in one or more
questions (a row with parts is asked one part at a time), and the suite holds the two against each other.
"""
SKILL = "jack-canfield"
TOOLS = [
    {"id": "reframe", "title": "E + R = O Reframe", "ask": ["event", "sort.act", "sort.cannot", "response", "outcome_got", "outcome_wanted", "other_responses", "next_action.do", "next_action.by", "next_action.done_when", "obstacle", "if_then"], "result": "One event, and the response you choose next", "page": "E + R = O Reframe.html",
     "fields": [
         {"key": "event", "label": "The event", "needed": True, "event": True, "cards": ["jc-ero-formula"]},
         {"key": "sort", "label": "What I can act on, and what I cannot change", "needed": True, "event": True, "cards": ["jc-ero-formula"],
          "parts": ["act", "cannot"]},
         {"key": "response", "label": "What I did, said and thought", "needed": True, "event": True, "cards": ["jc-three-responses", "jc-day5-exercise"]},
         {"key": "outcome_got", "label": "The outcome I got", "needed": True, "event": True, "cards": ["jc-day5-exercise"]},
         {"key": "outcome_wanted", "label": "The outcome I want", "needed": True, "event": True, "cards": ["jc-day5-exercise"]},
         {"key": "other_responses", "label": "Three other responses", "needed": True, "event": True, "cards": ["jc-excuses-into-action"],
          "parts": ["do", "say", "think"]},
         {"key": "next_action", "label": "What I will do next", "needed": True, "event": True, "cards": ["jc-excuses-into-action"]},
     ],
     "next": "The Ask List when the response you chose is a request; otherwise Frog of the Day in Brian Tracy Methods",
     "deeper": "10-Day Transformation"},
    {"id": "asks", "title": "The Ask List", "ask": ["wants", "who", "asks", "guess", "cost_of_no", "plan.how", "plan.by", "plan.smaller", "next_action.done_when", "obstacle", "if_then"], "result": "Each ask written out, with a person, a day and a smaller ask", "page": "My Ask List.html",
     "fields": [
         {"key": "wants", "label": "What I want and have not asked for", "needed": True, "event": True, "cards": ["jc-ask-exercise"]},
         {"key": "who", "label": "Who can say yes", "needed": True, "event": True, "cards": ["jc-how-to-ask"]},
         {"key": "asks", "label": "Each ask, written out", "needed": True, "event": True, "cards": ["jc-how-to-ask"]},
         {"key": "guess", "label": "My guess, out of 10", "needed": True, "event": True, "cards": ["jc-before-after"]},
         {"key": "cost_of_no", "label": "What a no costs", "needed": True, "event": True, "cards": ["jc-before-after", "jc-next"]},
         {"key": "plan", "label": "The plan for each ask", "needed": True, "event": True, "cards": ["jc-ask-exercise"],
          "parts": ["who", "ask", "how", "by", "smaller"]},
     ],
     "next": "Sales Conversations or Bring Them Back when the asks are to customers; otherwise the E + R = O Reframe",
     "deeper": "Your Extraordinary Life Program"},
]
# A row's label in Spanish. A Spanish page prints an answer its layout has no place for under its own question, so every label here has one (the rest are in mentor_more.py).
ES = {
    "What I did, said and thought": "Lo que hice, dije y pens\u00e9", "What I will do next": "Lo que voy a hacer ahora", "Who can say yes": "Qui\u00e9n puede decir que s\u00ed",
    "Each ask, written out": "Cada petici\u00f3n, por escrito", "My guess, out of 10": "Mi c\u00e1lculo, sobre 10", "The plan for each ask": "El plan de cada petici\u00f3n",
}
# card id: (version, the card's Source line, printed word for word as the credit)
CREDITS = {
    "jc-ero-formula": (1, "Jack Canfield, 10-Day Transformation, Day 5 activity page"),
    "jc-three-responses": (1, "Jack Canfield, 10-Day Transformation, Day 5 audio, and Your Extraordinary Life Program, Module 3 video"),
    "jc-day5-exercise": (1, "Jack Canfield, 10-Day Transformation, Day 5 activity page"),
    "jc-excuses-into-action": (1, "Jack Canfield, 10-Day Transformation, Worksheet 1, Transform Your Excuses into Action"),
    "jc-how-to-ask": (1, "Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, how to ask"),
    "jc-ask-exercise": (1, "Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, Get clear on your asks"),
    "jc-next": (1, "Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, rejection"),
    "jc-before-after": (1, "Jack Canfield, 10-Day Transformation, Day 5 audio, and Your Extraordinary Life Program, Module 5 video"),
    "jc-feedback-1-to-10": (1, "Jack Canfield, Your Extraordinary Life Program, Module 5 workbook, the feedback question"),
}
