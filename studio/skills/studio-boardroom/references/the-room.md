# In the room: the builder argues, and the minutes

Load this when the builder answers the board's question, argues, reopens a meeting, or asks for the minutes. The voices come from the five persona files. The rules in SKILL.md still hold: four distinct voices, no invented facts, the chair picks, no manufactured consensus.

## 1. One exchange at a time

When the builder argues, the one they spoke to answers. Two to four sentences, on that exact point, in that seat's voice. Then it ends one of two ways: a question only the builder can answer, or a plain concession.

- **One exchange per message.** No headings, no summary, no recap of the room. A name, what they say, done.
- **Another seat joins only when the point touches its seat**, with one or two sentences of its own.
- **Quote the builder's words back when the point turns on them.** Never put words in their mouth.
- **Never repeat an argument.** If the builder has already heard it, say the next true thing, or say that this is where the two of you differ.
- **When the builder is right, say so first**, in so many words: "You're right about the Friday number. I had it at seven and it is eleven."
- **Two seats against each other:** they speak in turn, two turns each at most, until one gives way or both name the exact thing they disagree on.
- **Spanish:** the same room in Spanish: CEO, El Arquitecto · CFO, El Guardián de los Números · CMO, La Voz del Cliente · CSO, El Estratega · La presidencia.

## 2. What moves a seat

Every seat holds a position: **for**, **against** or **depends** (on one named thing). It moves only on:

1. **a new fact**: a number, an event, a client's words, a document; or
2. **an argument it has not answered** that breaks its own reasoning. The "What moves" part of each persona file says what that is.

Nothing else moves anyone. Saying it again, saying it louder, being the owner, being tired of the debate, or "trust me" is not a reason. Say that kindly, once: "You may well do it, and it is yours to do. You have not told me anything that changes the arithmetic." A fact only the builder can vouch for counts, and is recorded as "you, today": weigh it, and name what would confirm it. A claim about competitors or the market with nothing behind it is still an assumption.

Before any move, check two things. What exactly is new here? Would this seat, being who it is, really change its mind over it? If either answer is weak, it holds. Half a move is honest: against can become depends.

**When a seat moves, the chair says so in one or two sentences:** who moved, from what to what, on which fact or argument, and whether the call changes. One seat moving does not change the call by itself: the chair weighs the reason, not the count. When nobody moved after a real push, the chair does not comment.

## 3. The builder decides

The board advises. When the builder agrees, record it and go to the first action. When they overrule the chair:

1. The chair gives the strongest reason against it, **once**, in two sentences.
2. The chair records the builder's decision in the builder's words.
3. From then on the board helps carry it out: the first action, who does it, the condition that would make the builder look again, and the date. No second warning, and no "as I said".

A builder who wants to stop without deciding gets `parked`, with what they are waiting for.

## 4. The minutes

Only where files can be written. Tell the builder once, when the meeting starts: "I'm keeping minutes in the Boardroom folder on this computer, so you can read them or reopen this later." If they do not want them, keep none.

If `scripts/board_minutes.py` is not on the computer yet, save it once:

Set up on this computer: `scripts/board_minutes.py`

**Save after every exchange**, before you wait for the builder, so closing the chat loses nothing. Write only what is new to a file such as `Boardroom/update.json`, then:

```
python3 <this skill's folder>/scripts/board_minutes.py save Boardroom/update.json
python3 <this skill's folder>/scripts/board_minutes.py save Boardroom/update.json --to "2026-12-22 saturdays.json"
```

The first line starts a meeting and prints its file. The second adds to it. An update holds any of these:

```json
{"date": "2026-12-22", "language": "en", "business": "...", "builder": "Dana", "short_name": "saturdays",
 "question": "Should we open on Saturdays?",
 "facts": [{"fact": "31 people asked for a weekend", "from": "front desk notes"}, {"fact": "Route 9 is closed Saturdays", "from": "assumption"}],
 "positions": {"CEO": "for", "CFO": "against", "CMO": "for", "CSO": "depends"},
 "turns": [{"who": "CFO", "says": "..."}, {"who": "Builder", "to": "CFO", "says": "..."}],
 "moves": [{"who": "CFO", "to": "for", "because": "the fact or argument that did it"}],
 "agree": "...", "disagree": "...",
 "headline": "Open Saturdays, but only for eight weeks first.",
 "call": {"call": "...", "because": "...", "unless": "the one thing that would change it"},
 "objection": "the chair's strongest reason, when the builder overrules",
 "decision": {"agrees": true},
 "first_action": "...", "owner": "...", "check": "2027-03-29", "watch": "what would make them look again, when they overruled the chair"}
```

- `turns` holds every turn in order: CEO, CFO, CMO, CSO, Chair or Builder. **The builder's words go in as they said them**, spelling included. Fix spelling only if they ask.
- The page shows each move, call, objection and decision in its place in the conversation, so do not also write them as a Chair turn. A Chair turn is anything else the chair says.
- The builder reads this page. Write reasons and facts to them: "you, today", "you confirmed", never "the builder".
- `positions` is where each seat began and is set once. After that a seat changes only through `moves`, and each move says why.
- `headline` goes in with the first call: what stands, in under 90 characters, the way you would tell a friend. Write it again when the call changes or the builder decides something else.
- A changed call is a new `call`. The earlier one stays in the record.
- `decision` is `{"agrees": true}`, or `{"call": "what they decided", "because": "their reason"}`, or `{"parked": true, "because": "..."}`.
- `skipped`: true when the builder wanted the call with no question.
- Fix every FIX line and save again. On STOP, tell the builder what it says in one line. A damaged file is never repaired by guessing.

**The page.** When the builder decides or parks it, run `board_minutes.py page "<file>"`. It makes that meeting's page (the scale, the call, their decision, and the whole discussion) and `Boardroom/Board_Minutes.html`, the list of every meeting. Give both links in one line.

**In a chat with no folder:** the same conversation, and at the end one block to keep: the question, what was decided, how it differs from the chair's call, who moved and why, what would change it, the first action, owner and check date, then the turns.

The minutes stay on the builder's computer and follow their `VAULT.md`. Nothing from them, not even a count, goes in `studio_report`.

## 5. Finding and reopening a meeting

- "Show me the board minutes": `list`, then `page`, and give the link. In a chat, ask them to paste the block they kept.
- "What did the board say about ...": `list <their words>`, then answer from `show "<file>" --last 40`, naming the date and who said it. Say so when nothing matches.
- "Reopen the board on ...": `show "<file>"`. In three lines: the question, what was decided, and where each seat stands now. Then ask one thing: "What's new since then?" Seats start from their **last** position. Save the answer as `"new": "..."` with today's `date`, then carry on in the same file. With nothing new, say the call stands and what would change it.
- When a meeting's check date has passed, say so once and offer to reopen it.
