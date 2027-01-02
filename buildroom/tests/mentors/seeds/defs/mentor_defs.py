"""A made-up tool for the suite: one ask, taught from one made-up card. Each real tool carries its own table in this shape."""
SKILL = "seed"
TOOLS = [
    {"id": "ask", "title": "One Ask", "result": "One ask, written out", "page": "One Ask.html",
     "fields": [
         {"key": "want", "label": "What you want", "needed": True, "event": True, "cards": ["ex-how-to-ask"]},
         {"key": "who", "label": "Who can say yes", "needed": True, "event": True, "cards": ["ex-how-to-ask"]},
         {"key": "smaller", "label": "The smaller ask", "needed": False, "event": False, "cards": []},
     ],
     "next": "the same tool, for the next ask", "deeper": "The Example Program"},
]
# card id: (version, the card's Source line, printed word for word as the credit)
CREDITS = {"ex-how-to-ask": (1, "Ada Example, The Example Program, Module 5 workbook, how to ask")}
