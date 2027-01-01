# Lesson card format

For builders. This file is not copied into any tool.

A lesson card is one idea a mentor teaches, written in our own words, with where it came from and how sure we are of the wording. The cards live in `shared/mentors/cards/`, one file for each mentor. `sync_mentors.py` copies them into the tools, and `mentor_cards.py check` enforces this format.

## A card

The example below uses a made-up mentor and a made-up program, so that nothing here is mistaken for a real teaching.

```
## Card: ex-how-to-ask (v1)
Title: Five rules for asking
Mentor: Ada Example
Source: Ada Example, The Example Program, Module 5 workbook, how to ask
Kind: worksheet paraphrase, not a quotation
Quality: solid
Quality note: The five rules are printed in the program workbook.
Teaching: Ada Example teaches that an ask works best when it is plain and direct. Ask as if you expect a yes. Ask a person who is able to give what you want. Be clear and specific about the thing and the date. Ask more than once over time, because circumstances change. Treat the first answer as information about today, and keep the request small enough that the other person can answer on the spot.
Left out: The workbook's story about a record sale and its figures.
Boundary: The five rules are her teaching. Writing each ask with a person, a day and a smaller ask is this tool's own structure.
```

## The lines

| Line | What it holds |
|---|---|
| `## Card: id (v1)` | The id (lower-case letters, digits and hyphens) and the version. Raise the version when the teaching changes. |
| `Title` | A short name for the idea. |
| `Mentor` | The mentor's name as it is printed for credit. |
| `Source` | The credit line, printed word for word on every page taught from this card: the mentor's name first, then the program or book by its full name, then the part. |
| `Kind` | One of: worksheet paraphrase; scripted audio paraphrase; talk transcript paraphrase; course transcript paraphrase; book paraphrase. Each is followed by ", not a quotation". |
| `Quality` | Exactly one of the three marks below. |
| `Quality note` | Why the card has that mark. |
| `Teaching` | The paraphrase, in our own words. 40 to 200 words; aim for 60 to 160. No run of more than twelve words from a source. Written about what the mentor teaches, and not in the mentor's voice. |
| `Left out` | Optional. A claim the source makes that we do not repeat, named plainly. |
| `Boundary` | What is the mentor's teaching, and what is this tool's own structure. |

## The three quality marks

- `solid`: printed in a program worksheet or workbook, or scripted in a published audio program, or said the same way in several separate recordings, and rated high confidence in the research notes.
- `transcript-only`: found only in an automatic transcript of unscripted speech or of course video, or rated medium confidence. The idea is clear; the wording was not checked against print or audio.
- `first-edition wording`: the wording follows the first edition of a book, and later editions may differ.

One more line is for builders only: `Internal:`. It holds the edition-check status of a card and anything else the owner must follow up. It lives only in `shared/mentors/cards/`. `mentor_cards.py` leaves it out of the card's text, so `sync_mentors.py` never copies it into a tool, and no page, card, release row or spoken line shows it.

## How a step cites a card

A line in `SKILL.md` or a reference file that starts `Cards:` and gives the ids in backticks, like this, with real ids in place of the example:

```
Cards: `ex-how-to-ask`
```

Every part that teaches has one such line. The checker refuses a step that cites a card the tool does not hold.

Write the line in that form. The checker also reads a Cards line written another way (small letters, bold, "Card:", "Lesson cards:", ids with no backticks) and the Cards column of a question table, so a card it names and the tool does not hold is still found. It refuses a Cards line that names no card (`cite`), a numbered question with no Cards line of its own (`cite`), a heading that reads like a card heading and is not in the form above (`heading`), the same card twice in one file (`twice`), and a check that finds no card at all (`empty`).

A question that teaches from no card, because the step is the tool's own structure, says so on purpose: `Cards: none`.

The checker reads for patterns and has known gaps. It refuses a long quotation in the forms it knows (quotation marks, backticks, a block quote, "as she puts it"). A paraphrase is still yours to write and to read again.

## What the checker refuses

`missing`, `source`, `kind`, `quality`, `boundary`, `teaching`, `quote`, `claim`, `promise`, `dash`, `copy`, `private`, `voice`, `heading`, `cite` and `empty` are FIX lines. `unused` and `studio` are LOOK lines. Run `python3 shared/mentors/mentor_cards.py check` to see them.
