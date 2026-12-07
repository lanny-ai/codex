# Conversations: replies to DMs and comments

Posts are the fuel; conversations are the engine. When someone comments or sends a message, the member pastes it and the skill drafts the next reply in the member's voice. The member edits it and sends it by hand. The skill never messages anyone.

Platform facts carry their source type and date (`platform-principles.md` explains the tags). Last checked December 2026. Everything untagged is Build Room practice.

## 1. The shape of every reply

1. **Answer what they said first,** in their words. "Good question" is fine; a reply that ignores their words is not.
2. **One question at a time.** At most one question in a reply. A price, how-it-works or send-me-info reply ends on that one question, so it is the last thing they read.
3. **The next step only when it is earned:** a call, a visit or the opt-in comes after two real exchanges, or when they ask for it. A price question gets the price.
4. **Short, warm, specific.** It sounds like the member talking to one person. No pressure ("only today", "last chance", "spots left"), and never a promise of a result.
5. **A client story only with permission:** a story the Proof Engine records with `social` scope, or none.
6. **Labeled "draft, edit before sending".** The member sends it by hand, from their own phone or computer.

## 2. Reply within 24 hours, and check Message Requests

- **Every message gets a reply within 24 hours,** oldest first. About 73% of consumers expect a reply on social within a day (evidence below). `social_log.py due` lists who is waiting, and marks anyone past 20 hours as "reply now".
- **Check Message Requests every day.** Messages from people who do not follow the member land there, not in the main inbox, and a comment-keyword DM to a non-follower lands there too (evidence below).
- **Comments:** answer comments within the hour after posting when the member can; a real question in a comment can move to a DM with the person's yes ("Happy to say more in a message, shall I?").
- **Facebook:** messages come through the Page inbox and Messenger (evidence below). Check them every day as well.

## 3. The seven situations

Each situation below has what it usually means, the reply's shape, and an example from a made-up career coach. Adapt each to the member's offer and voice in Phase 4 (the reply sheet).

### Price ("price?", "how much?")
They are interested enough to ask. Say the price plainly when the Business File has it (§3), never dodge it, then ask one question about them.
> Good question, and thanks for asking straight out. The six-session résumé package is $450, paid once. What made you start looking for help now?

If §3 has no confirmed price yet, say so honestly and ask what they need, so the member can answer properly.

### How it works ("how does it work?")
Two or three plain sentences on what happens, in order, then one question.
> Thanks for asking. We meet on Zoom once a week for six weeks and rewrite your résumé and LinkedIn together, line by line. What part of the job search feels hardest right now?

### Send me info ("send me info", "details?")
Ask one question first so the right thing goes out. The link may go in this reply when they asked for it, but a question usually starts a better conversation.
> Happy to. So I send the right thing, are you changing careers or looking for the same kind of role?

### Not right now ("not right now", "maybe later")
Thank them and leave it there: no link, no price, no call ask. Their timing is theirs.
> That makes sense, the holidays are full enough. Thanks for telling me, and enjoy the time with your family.

### Praise ("loved this", "so true")
Thank them, then one light question about them. No pitch.
> Thank you, that means a lot. Which part rang truest for you?

### A final no ("no thanks", "not for me", "please stop")
A no is final. The only reply is one of three fixed closing lines, with their first name if the member likes, and nothing else: no question, no offer, no link, no "if you change your mind", no "I'll message you later". Print them with `social_log.py dm close-lines`:
1. "Thanks for letting me know. All the best."
2. "Understood, thank you. Take care."
3. "Thank you for the reply. Wishing you a good week."

Words like "please stop" or "not interested" are a no whatever the situation looked like, and the checker reads them that way. Log the no (`social_log.py dm stage ID no`, or `dm add`/`dm said` with `--situation no`), then the closing line (`dm reply`); the log then refuses any further message to that person, for good, on Instagram and Facebook and in any spelling of their name or handle ("Pat Lee", "pat_lee", "@Pat.Lee" are one person). The only way back is them: see "When they write first again" below.
> Thanks for letting me know, Pat. All the best.

### Ready ("how do I book?", "I'd like to talk")
Make the next step easy: the booking link or the opt-in from §6 or §7, in one or two sentences.
> Wonderful, thank you. Here is my calendar link: calendly.com/example-coach/20min. Pick any time that suits you.

### When they write first again, after a no
Sometimes a person who said no comes back on their own ("Actually, how do I book?"). Only they can reopen the conversation, and only to get an answer to what they asked. Record their words in the same conversation as their initiative: `social_log.py dm said D3 --situation ready --said "Actually, how do I book?"`. The first reply answers their question and nothing more: it may name the price, the link or the call only when that is what they asked about. If they say no again, it is final again. Never start a new conversation for them with `dm add`; the log refuses it and names the conversation to use.

## 4. Checking a reply

Save the draft as `social/replies/<date>-<id>.json`:

```json
{"situation": "price", "their_words": "How much is your coaching?", "text": "...", "exchanges": 0, "dm": "D3"}
```

`exchanges` counts the back-and-forths before this reply (0 for a first reply); `dm` is the conversation id the log printed (or `"who"`, their name or handle). Then run `python3 social_check.py reply social/replies/<file>.json --log social/log.json`. With `--log`, a person the log holds a final no for, on any platform and in any spelling, gets only a closing line, once. It refuses (FIX):
- `reply-questions`: more than one question, or a price, how-it-works or send-me-info reply with no question.
- `reply-pitch`: before two real exchanges, unless they are ready or asked for it: a link or web address (any ending, "link in my bio" too), a price or discount, an invitation to call, book or message, a mention of the member's own program or service, or "I'll message you later". After "not right now", none at all. Explaining how it works honestly is fine when they asked, calls included ("We start with a 30-minute call to map your goals").
- `reply-final-no`: anything but one of the three closing lines after a final no, or anything at all once the closing line is logged.
- `reply-pressure`: "only today", "today only", "last chance", "spots left", "filling fast", "act soon", "enrollment closes Friday" and other pressure.
- `promise`, `testimonial` and `dashes`, as for posts; in a reply, a result on a clock ("most people are hired by week four") is a promise too.

It shows a LOOK (`reply-ack`) when the first sentence does not answer what they said. The checker is a backstop behind these rules, not a replacement for them.

## 5. The log

Every person who starts a conversation goes in the local log, so nobody waits and nobody hears from the member after a no:

- `social_log.py dm add --platform ig --who "Pat" --situation price --said "How much?"` when they write (it prints the conversation id, such as D3).
- `social_log.py dm reply D3 --text "..."` once the member has sent the reply.
- `social_log.py dm said D3 --said "..."` when they write again (after a no, with `--situation`: their initiative reopens it).
- `social_log.py dm stage D3 talking|resource-sent|call-booked|client|no` as things move. `no` keeps the person from every later message. Moving leads to `call-booked` is what lets the scorecard count calls booked; without it the card says "not tracked".
- `social_log.py dm close-lines` prints the three closing lines.
- `social_log.py due` each morning.

The log stores only a first name or handle, what they wrote and what the member sent, on the member's own computer. Two runs at the same moment wait for each other (a lock file), so nothing is lost; if one waits too long it says "try again".

## 6. DM leads and GoHighLevel

When the member uses GoHighLevel, every DM lead also goes into the pipeline through the **Decision Machine** follow-up, with the social tags and stages that `ghl_social.py setup` creates (`ghl-integration.md`). A member without GoHighLevel uses the local log alone.

## Evidence: messaging

- About 73% of consumers expect a reply on social within 24 hours [vendor: Sprout Social Index 2025, n.d.].
- A DM sent to a person who comments lands in the main inbox if they follow the account, otherwise in Message Requests [Meta official: Instagram Platform, Private Replies, n.d.].
- A non-follower can send one text-only message request until the member accepts it [press: Engadget, Aug 2023].
- For tools that message through Meta's API, a business may reply for 24 hours after most actions by the person, and the person must message first [Meta official: Messenger Platform policy overview, n.d.].
- 71 to 72% of consumers say they are more likely to buy from a business they can message; Meta commissioned these figures [vendor: Meta and Kantar, State of Business Messaging, Meta-commissioned, n.d.].
- On Facebook, messages to a Page come through Messenger or the Page inbox [Build Room research, Dec 2026: no Meta page on checking Facebook message requests was found, so the daily check is Build Room practice].
- We found no rigorous public study linking reply speed or DM style to booked calls for service businesses [Build Room research, Dec 2026: no source found]. The shape above is Build Room practice, tested by the member's own scorecard.
