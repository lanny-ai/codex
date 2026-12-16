# Chat only: the chat log and the steps by hand

For a chat with no terminal (the Claude app, claude.ai, ChatGPT or another chat through the AI Momentum Studio connector), where no script runs. Read this at the start of every chat-only session. Everything else in the skill still applies; this file says what replaces the scripts.

## 1. The chat log

The chat log is a short plain text block that you write and the builder keeps. It is a chat-only format: the scripts do not read it. If the builder later moves to Claude Code or Codex, start the real log with `social_log.py init`, then add each person on the FINAL NO list with `dm add` and `dm stage ID no`, so every no carries over.

The shape, exactly (keep the headings and the order; leave a section with "none" when it is empty):

```
AI MOMENTUM STUDIO SOCIAL LOG
Date: 2026-12-08 7:40 PM
Keep this private: it holds other people's names and words. Not in a shared folder or a shared note.

FINAL NO (send nothing more unless they write first):
- Linda P. (Instagram, @linda_p), no on 2026-12-08, closing line sent

OPEN CONVERSATIONS:
- D1 Sam (Facebook), asked about price on 2026-12-07; my last reply 2026-12-07; waiting for them

POSTS (newest first; keyword = a comment-keyword ask):
- 2026-12-07 Instagram carousel, helpful post, keyword: no

THIS WEEK'S GO-AHEAD:
- 2026-W50: none yet
```

Rules for the log:
- **First session:** there is no log yet, and that is fine. Start one at the end of the session.
- **Every later session:** at the start, ask the builder to attach the log file or paste the log (either is fine). Read it before drafting anything: every final no, the open conversations, the last four Instagram posts and the go-ahead.
- **At the end of each session:** write the whole updated log as one block with today's date and the time on the Date line (Date: 2026-12-08 7:40 PM), so two copies from the same day can be told apart. Offer it as a file to download (name it `social-log.txt`). If this chat cannot make a file, ask the builder to copy the block into a note or an email to themselves, and paste it back next time. Say it in two short steps: copy the block, then paste it into the note or email and save it.
- **Two copies:** if the builder attaches or pastes more than one log, use the one with the newest Date line (latest date and time) for everything, and say which one you used. Then merge the FINAL NO lists: every FINAL NO line in any copy goes into the log you keep, so a no is never dropped. If two copies tie or have no time, merge the FINAL NO lists the same way and ask the builder which copy is the latest for the rest.
- **The final no list is kept in readable form:** names and handles as the builder knows them, because in a chat you cannot check a scrambled key. It is the builder's private record; say that once.
- **Forgetting a person on request:** remove their open conversation and every word of theirs from the log. If they said a final no, keep only their line on the FINAL NO list (name or handle, platform, date), so the no still holds. Ask the builder to delete any other copy of their words (notes, screenshots, email).
- **No log at the start:** ask before replying to anyone the builder has talked to before, and draft no comment-keyword post. A keyword post needs the POSTS list to keep the one-in-four rule, so a brand-new builder's first keyword post comes in a later session, once the log has POSTS lines.
- Keep other people's words short in the log: the gist of what they asked, never health, money or family details.

## 2. The scripts, done by hand

| Where the skill names a script | In a chat |
|---|---|
| `social_log.py init` | Start the chat log (section 1). |
| `social_log.py post`, `dm add`, `dm said`, `dm reply`, `dm stage` | Update the chat log: a line under POSTS, OPEN CONVERSATIONS or FINAL NO. |
| `social_log.py due` | Read OPEN CONVERSATIONS and list who is waiting for a reply, oldest first, and remind the builder to check Message Requests. |
| `social_log.py dm close-lines` | Give the three closing lines from `conversation-playbook.md` §3. |
| `social_log.py dm forget` | Section 1, "Forgetting a person on request". |
| `social_log.py dm prune` | Once a month, take out the words of conversations quiet for six months; keep the FINAL NO lines. |
| `social_log.py approve-week` | Write the builder's own go-ahead, in their words, under THIS WEEK'S GO-AHEAD. |
| `social_log.py file-lines` | Write the §14 Social lines and the §8 row by hand from the template's labels, real numbers only. |
| `social_check.py` | Read the rules yourself (`content-system.md` §10, `conversation-playbook.md` §1 and §4, `account-safety.md`) and say which you checked. |
| `social_today.py`, `render_social.mjs`, `ghl_social.py`, `social_scorecard.py` | Not in a chat. The words and steps below replace the page; Review lays out typed numbers as `scorecard.md` does. |

## 3. Post day in a chat

After the draft (`todays-post.md`, "Chat only"), give the builder this, numbered, in the chat:

**Today, step by step**
1. Read the words and change anything that does not sound like you.
2. Copy the words into a note or an email to yourself, so you have them on your phone.
3. Make each picture (section 4), and save them to your phone's photos.
4. In the app, add the pictures in order, then each picture's alt text: Advanced settings, then Write alt text (you can also add it later with Edit).
5. Paste the caption, and post it. On Facebook, add the link as the first comment as soon as it is up.
6. After posting: answer comments within the hour when you can, check Message Requests, and reply to every message within 24 hours.
7. Tell me "I posted it" and paste the link, so I can update your log.

## 4. Making the pictures in Canva or on the phone

- **Size:** in Canva or on the phone, use the 4:5 Instagram portrait size (1080 by 1350). A story frame is 9:16 (1080 by 1920).
- **Keep the words in the middle:** the profile grid shows each post cropped to 3:4 from the center, so keep every word a little in from the left and right edges.
- **Easy to read on a phone:** big type, few words, dark words on a light background or the other way round. No busy photo behind the words.
- **Your look:** use the colors and fonts from your Brand Kit (Studio File §22) if you have one. If not, pick one plain template and use it every time.
- **One slide, one idea:** the words for each slide come from the draft, in order.
