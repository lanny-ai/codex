# Old local copies of the tools

Builders who installed AI Momentum Studio from a zip have copies of every tool on their computer. Those copies are frozen at the day they unzipped. The connector always serves the current version. When both are present, an old local copy can be picked up instead of the current one, and the builder never knows.

The fix is to move the old copies aside, once. Many builders are not technical, so you do it for them. They only say yes.

## When to check

Once per conversation, the first time you use the connector in a place where you can read files (Cowork, Claude Code, or Codex in a terminal, the IDE extension or the desktop app). In a regular chat there are no local copies, so there is nothing to check and nothing to say.

With a brand-new builder ("I'm new here. Help me get started."), check after they have answered the first question, not before. The welcome and that one question come first; this check waits until they have answered it.

## How

1. Look for folders named `studio-*` in these places: `.claude/skills`, `.codex/skills`, `.agents/skills` and `skills` in the working folder, and `.claude/skills`, `.codex/skills` and `.agents/skills` in the builder's home folder. Claude looks in `.claude`; Codex looks in `.codex` and `.agents`. Check all of them whichever app you are, because many builders use both.
2. If there are none, say nothing and carry on with what the builder asked.
3. If there are some, tell the builder in plain words and ask once:

   > I found an older copy of the AI Momentum Studio tools saved on this computer. I can move it into a backup folder so you always get the newest version from now on. Your Studio File and everything you have made stay exactly where they are, and nothing is deleted. OK to do that?

4. On a yes: load `scripts/retire_local_copies.py` from `studio-os` with `studio_get_file`, save it in the working folder, and run it with `--folder . --home --apply`. If you cannot run a script (no Python on this computer, for example), move the same folders yourself into `backups/old-studio-tools-[today's date]/`. Then delete the script you saved.

   The script also adds one line to the top of the zip's own `CLAUDE.md` and `AGENTS.md`, saying the tools now come from the connector, after copying the originals into the backup folder. Those two files told Claude and Codex to look for the tools in this folder, so without the line they would send you looking for copies that are gone. If you move the folders by hand, add that line by hand too.
5. Tell them the result in one or two sentences: how many were moved, where the backup is, and that their Studio File was not touched. Then carry on with what they asked.
6. On a no: do not ask again in this conversation. For this session, use the connector's version of every tool anyway (see below).

## Rules

- Move, never delete. The backup folder is the undo.
- Only folders named `studio-*` that hold a `SKILL.md`, and only from the seven places above.
- Never touch `STUDIO_FILE.md`, the `backups` folder's other contents, or anything the builder made. The only files changed are the zip's own `CLAUDE.md` and `AGENTS.md`, by one line, with the originals kept.
- If moving the copies in the home folder needs a permission the builder has to approve (Codex asks before writing outside the working folder, and Claude may too), say what the prompt is for before it appears. If it is refused, move what you can and say plainly what is left and where.
- One ask. Never nag.

## Either way: the connector's version is the one to use

Whenever an AI Momentum Studio tool exists both locally and on the connector, use the connector's. Start the session with `studio_start_build` and follow those instructions, even if a local skill of the same name has already loaded.
